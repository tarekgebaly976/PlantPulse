import uuid
from collections import Counter
from collections.abc import Sequence
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import DomainError
from app.models.assets import Asset
from app.models.enums import LubeTaskStatus, Priority, WOStatus, WOType
from app.models.inventory import Part, Warehouse
from app.models.lubrication import LubeRoute, LubeTask, Lubricant, LubricantAlternative, LubricationPoint
from app.models.tenancy import Plant
from app.models.workorders import WorkOrder
from app.services.common import audit, plant_today, utcnow
from app.services.notifications import notify, notify_permission


def route_title(code: str, name: str | None) -> str:
    """The title of a route's work order. A route name that already holds the code (an imported route is named
    "Lubrication route LUB-MON") is not repeated after it."""
    name = (name or "").strip()
    if not name:
        return f"Lubrication route {code}"
    if code.lower() in name.lower():
        return name if name.lower().startswith("lubrication") else f"Lubrication route {name}"
    return f"Lubrication route {code} {name}"


LUBE_DEFAULT_DAYS = [7, 1, 2, 3, 4]  # Sunday to Thursday (ISO weekday numbers: 1 = Monday ... 7 = Sunday)


def lube_days(plant: Plant, configured_only: bool = False) -> list[int] | None:
    """The weekdays lubrication work may fall on (ISO numbers). Set by the plant (Lubrication > Schedule days); until
    then the plant's working days apply for a new distribution, and nothing is moved when a task is recorded."""
    raw = (plant.settings or {}).get("lube_days")
    days = sorted({int(d) for d in raw or [] if isinstance(d, int) and 1 <= d <= 7})
    if days:
        return days
    if configured_only:
        return None
    wd = sorted({int(d) for d in (plant.working_days or []) if isinstance(d, int) and 1 <= d <= 7})
    return wd or list(LUBE_DEFAULT_DAYS)


def snap_to_lube_day(d: date, days: list[int]) -> date:
    """The first allowed lubrication day on or after `d`."""
    for i in range(7):
        c = d + timedelta(days=i)
        if c.isoweekday() in days:
            return c
    return d


def balanced_snap(db: Session, plant: Plant, d: date, days: list[int], today: date | None = None) -> date:
    """`d` if it is a lubrication day; else the least loaded lubrication day within three days of it (earlier on a
    tie, never before today), so the points of the days off do not all pile up on the next working day."""
    if d.isoweekday() in days:
        return d
    today = today or plant_today(plant)
    lo = max(today, d - timedelta(days=3))
    cands = [lo + timedelta(days=i) for i in range((d + timedelta(days=3) - lo).days + 1) if (lo + timedelta(days=i)).isoweekday() in days]
    if not cands:
        return snap_to_lube_day(d, days)
    counts = dict(
        db.execute(
            select(LubricationPoint.next_due_date, func.count())
            .where(
                LubricationPoint.plant_id == plant.id,
                LubricationPoint.is_active.is_(True),
                LubricationPoint.next_due_date.between(cands[0], cands[-1]),
            )
            .group_by(LubricationPoint.next_due_date)
        ).all()
    )
    return min(cands, key=lambda c: (counts.get(c, 0), abs((c - d).days), c))


def save_lube_days(db: Session, plant: Plant, days: list[int], user_id: uuid.UUID | None) -> list[int]:
    clean = sorted({int(d) for d in days})
    if not clean or any(d < 1 or d > 7 for d in clean):
        raise DomainError("Choose at least one weekday (1 = Monday ... 7 = Sunday)", "invalid_days", 422)
    plant.settings = {**(plant.settings or {}), "lube_days": clean}
    audit(db, "lube.days_set", user_id=user_id, plant_id=plant.id, entity_type="plant", entity_id=plant.id, data={"days": clean})
    return clean


def _project(load: Counter, first: date, cycle: int, days: list[int], horizon: date) -> None:
    """Add a point's expected visits (every `cycle` days, moved to the next allowed day) to the load per date."""
    d = first
    for _ in range(400):
        if d > horizon:
            break
        load[snap_to_lube_day(d, days)] += 1
        d += timedelta(days=max(1, cycle))


def _pick_day(load: Counter, wk: Counter, today: date, cycle: int, days: list[int], horizon: date) -> date:
    """The least loaded allowed day inside the point's first cycle. On a tie the weekday with the fewest points so far
    wins (so the extra points rotate over the weekdays), then the earliest date."""
    n = max(1, min(cycle, 366))
    cands = [today + timedelta(days=i) for i in range(n) if (today + timedelta(days=i)).isoweekday() in days]
    first = min(cands, key=lambda d: (load[d], wk[d.isoweekday()], d)) if cands else snap_to_lube_day(today, days)
    wk[first.isoweekday()] += 1
    _project(load, first, cycle, days, horizon)
    return first


def point_is_due(db: Session, p: LubricationPoint, on: date) -> date | None:
    """Return the due date if the point is due on/before `on` (calendar or operating-hours trigger)."""
    if p.frequency_days and p.next_due_date and p.next_due_date <= on:
        return p.next_due_date
    if p.frequency_days and p.next_due_date is None:
        return on
    if p.hours_interval:
        asset = db.get(Asset, p.asset_id)
        hours = Decimal(str(asset.operating_hours if asset else 0))
        base = Decimal(str(p.last_done_hours or 0))
        if hours - base >= Decimal(str(p.hours_interval)):
            return on
    return None


def generate_route(
    db: Session, plant: Plant, route: LubeRoute, today: date | None = None, user_id: uuid.UUID | None = None
) -> WorkOrder | None:
    """Create one lubrication WO for all points on the route that are due within the route lead time.
    Idempotent: lube_tasks are unique per (point, due_date), and points already holding a pending task are skipped."""
    from app.services.workorders import create_work_order

    today = today or plant_today(plant)
    horizon = today + timedelta(days=route.lead_days)
    points = (
        db.execute(
            select(LubricationPoint)
            .where(LubricationPoint.route_id == route.id, LubricationPoint.is_active.is_(True))
            .order_by(LubricationPoint.route_seq, LubricationPoint.code)
            .with_for_update(key_share=True)
        )
        .scalars()
        .all()
    )
    due: list[tuple[LubricationPoint, date]] = []
    for p in points:
        pending = db.execute(
            select(LubeTask.id).where(LubeTask.point_id == p.id, LubeTask.status == LubeTaskStatus.PENDING).limit(1)
        ).first()
        if pending:
            continue
        dd = point_is_due(db, p, horizon)
        if dd is not None:
            exists = db.execute(select(LubeTask.id).where(LubeTask.point_id == p.id, LubeTask.due_date == dd)).first()
            if not exists:
                due.append((p, dd))
    if not due:
        return None
    first_asset = db.get(Asset, due[0][0].asset_id)
    assert first_asset is not None
    wo = create_work_order(
        db,
        plant,
        asset=first_asset,
        type=WOType.LUBRICATION,
        priority=Priority.P3_MEDIUM,
        user_id=user_id,
        title=route_title(route.code, route.name),
        due_date=min(d for _, d in due),
        description=f"{len(due)} lubrication point(s). Use only the specified lubricant or an approved alternative.",
    )
    wo.department_id = route.department_id
    for p, dd in due:
        db.add(LubeTask(plant_id=plant.id, point_id=p.id, route_id=route.id, work_order_id=wo.id, due_date=dd))
    db.flush()
    audit(
        db,
        "lube.route_generated",
        user_id=user_id,
        plant_id=plant.id,
        entity_type="lube_route",
        entity_id=route.id,
        data={"wo": wo.number, "points": len(due)},
    )
    return wo


def check_lubricant(db: Session, point: LubricationPoint, used_id: uuid.UUID) -> None:
    if used_id == point.lubricant_id:
        return
    alt = db.execute(
        select(LubricantAlternative).where(
            LubricantAlternative.lubricant_id == point.lubricant_id,
            LubricantAlternative.alternative_id == used_id,
            LubricantAlternative.approved_at.is_not(None),
        )
    ).scalar_one_or_none()
    if alt is None:
        raise DomainError(
            "This lubricant is not the specified product or an approved alternative. Mixing or substituting "
            "lubricants requires verified compatibility and technical approval.",
            "lubricant_not_approved",
            409,
        )


def record_task(
    db: Session,
    plant: Plant,
    task: LubeTask,
    user_id: uuid.UUID,
    quantity: float,
    lubricant_used_id: uuid.UUID | None,
    note: str | None,
    done_date: date | None = None,
    warehouse_id: uuid.UUID | None = None,
) -> dict:
    if task.status != LubeTaskStatus.PENDING:
        raise DomainError("Task already recorded", "invalid_state", 409)
    if quantity <= 0:
        raise DomainError("Quantity must be positive", "invalid_qty", 422)
    point = db.get(LubricationPoint, task.point_id)
    assert point is not None
    used = lubricant_used_id or point.lubricant_id
    check_lubricant(db, point, used)
    done = done_date or plant_today(plant)
    task.status = LubeTaskStatus.DONE
    task.done_at = utcnow()
    task.done_date = done
    task.done_by_id = user_id
    task.quantity_actual = quantity
    task.lubricant_used_id = used
    task.condition_note = note
    point.last_done_date = done
    asset = db.get(Asset, point.asset_id)
    point.last_done_hours = asset.operating_hours if asset else None
    point.next_due_date = done + timedelta(days=point.frequency_days) if point.frequency_days else None
    days = lube_days(plant, configured_only=True)
    if point.next_due_date and days:
        point.next_due_date = balanced_snap(db, plant, point.next_due_date, days, done)  # the plant's lubrication days
    warnings: list[str] = []
    q, req = Decimal(str(quantity)), Decimal(str(point.quantity))
    if req and abs(q - req) / req > Decimal("0.2"):
        warnings.append(f"Quantity {quantity}{point.unit} differs by more than 20% from specified {point.quantity}{point.unit}")
    lub = db.get(Lubricant, used)
    if warehouse_id and lub and lub.part_id:
        from app.services.inventory import issue

        part, wh = db.get(Part, lub.part_id), db.get(Warehouse, warehouse_id)
        if part and wh:
            wo = db.get(WorkOrder, task.work_order_id) if task.work_order_id else None
            issue(db, plant, part, wh, quantity / _uom_factor(point.unit, part.uom), user_id, wo=wo, reference=f"lube {point.code}")
    return {"next_due_date": point.next_due_date, "warnings": warnings}


def _uom_factor(point_unit: str, stock_uom: str) -> float:
    """Convert point units to stock units for simple metric cases (g->kg, ml->L)."""
    pu, su = point_unit.lower(), stock_uom.lower()
    if (pu, su) in {("g", "kg"), ("ml", "l")}:
        return 1000.0
    return 1.0


def skip_task(db: Session, task: LubeTask, user_id: uuid.UUID, reason: str) -> None:
    if task.status != LubeTaskStatus.PENDING:
        raise DomainError("Task already recorded", "invalid_state", 409)
    if not reason:
        raise DomainError("Reason required", "reason_required", 422)
    task.status = LubeTaskStatus.SKIPPED
    task.done_by_id = user_id
    task.condition_note = reason
    task.done_at = utcnow()


def finish_pending_tasks(db: Session, plant: Plant, wo: WorkOrder, user_id: uuid.UUID, done: bool, note: str) -> int:
    """Bulk close / cancel of a lubrication work order: close = its pending points count as done today (the next due
    date moves on, no stock is issued); cancel = they are skipped (counted as not done) and move to their next cycle,
    so the point is not stuck on a due date that already has a task."""
    n = 0
    today = plant_today(plant)
    for task in db.execute(select(LubeTask).where(LubeTask.work_order_id == wo.id, LubeTask.status == LubeTaskStatus.PENDING)).scalars():
        point = db.get(LubricationPoint, task.point_id)
        assert point is not None
        if not done:
            skip_task(db, task, user_id, note)
            if point.frequency_days:
                point.next_due_date = task.due_date + timedelta(days=point.frequency_days)
                days = lube_days(plant, configured_only=True)
                if days:
                    point.next_due_date = balanced_snap(db, plant, point.next_due_date, days, today)
        else:
            task.status, task.done_at, task.done_date, task.done_by_id = LubeTaskStatus.DONE, utcnow(), today, user_id
            task.lubricant_used_id, task.condition_note = point.lubricant_id, note
            point.last_done_date = today
            asset = db.get(Asset, point.asset_id)
            point.last_done_hours = asset.operating_hours if asset else None
            point.next_due_date = today + timedelta(days=point.frequency_days) if point.frequency_days else None
            days = lube_days(plant, configured_only=True)
            if point.next_due_date and days:
                point.next_due_date = balanced_snap(db, plant, point.next_due_date, days, today)
        n += 1
    return n


def pending_count(db: Session, wo_id: uuid.UUID) -> int:
    return db.execute(
        select(func.count()).select_from(LubeTask).where(LubeTask.work_order_id == wo_id, LubeTask.status == LubeTaskStatus.PENDING)
    ).scalar_one()


def on_wo_completed(db: Session, plant: Plant, wo: WorkOrder, user_id: uuid.UUID) -> None:
    """Completion guard already ensured no pending tasks; nothing else to do (next-due set per task)."""


def flag_missed(db: Session, plant: Plant, today: date | None = None) -> int:
    today = today or plant_today(plant)
    grace = int((plant.settings or {}).get("lube_grace_days", 1))
    rows = db.execute(
        select(LubeTask, LubricationPoint)
        .join(LubricationPoint, LubricationPoint.id == LubeTask.point_id)
        .where(
            LubeTask.plant_id == plant.id,
            LubeTask.status == LubeTaskStatus.PENDING,
            LubeTask.due_date < today - timedelta(days=grace),
            LubeTask.missed_notified.is_(False),
        )
    ).all()
    for task, point in rows:
        task.missed_notified = True
        targets = [point.responsible_user_id] if point.responsible_user_id else []
        if targets:
            notify(
                db,
                plant.id,
                targets,
                kind="lube_missed",
                severity="warning",
                title=f"Missed lubrication {point.code}",
                body=f"Due {task.due_date}",
                link="/lubrication",
                dedupe_key=f"lube-missed:{task.id}",
            )
        notify_permission(
            db,
            plant.id,
            "lube.manage",
            department_id=db.get(Asset, point.asset_id).department_id,  # type: ignore[union-attr]
            kind="lube_missed",
            severity="warning",
            title=f"Missed lubrication {point.code}",
            body=f"Due {task.due_date}",
            link="/lubrication",
            dedupe_key=f"lube-missed:{task.id}",
        )
    return len(rows)


def run_routes(db: Session, plant: Plant, today: date | None = None) -> list[str]:
    out = []
    from app.models.tenancy import Department

    manual = set(db.execute(select(Department.id).where(Department.plant_id == plant.id, Department.lube_auto_wo.is_(False))).scalars())
    for r in db.execute(select(LubeRoute).where(LubeRoute.plant_id == plant.id, LubeRoute.is_active.is_(True))).scalars().all():
        if r.department_id in manual:
            continue  # Manual: the team generates the route itself (Lubrication > Generate)
        wo = generate_route(db, plant, r, today)
        if wo:
            out.append(wo.number)
    return out


def assert_wo_lube_done(db: Session, wo: WorkOrder) -> str | None:
    if wo.type == WOType.LUBRICATION and wo.status != WOStatus.CANCELLED:
        n = pending_count(db, wo.id)
        if n:
            return f"{n} lubrication task(s) not recorded"
    return None


NOT_STARTED = (WOStatus.TRIAGE, WOStatus.AWAITING_APPROVAL, WOStatus.APPROVED, WOStatus.PLANNED, WOStatus.SCHEDULED)


def spread_due_dates(db: Session, plant: Plant, today: date | None = None, apply: bool = False) -> dict:
    """Spread the lubrication due dates over the plant's lubrication days (Lubrication > Schedule days; until they are
    set, the plant's working days). Every never-done calendar point that is due (or overdue) gets a first due date on
    the least loaded allowed day inside its cycle, so the work is balanced over the week and the month. Points already
    scheduled on a day that is not allowed move to the least loaded allowed day within three days of it. Pending tasks on route work orders nobody has
    started are removed (they are generated again for the new dates); work orders left empty are cancelled. Points
    with work in progress are left alone. Dry run unless `apply`."""
    from app.models.enums import FrequencyUnit  # noqa: F401
    from app.models.workorders import WOStatusHistory

    today = today or plant_today(plant)
    days = lube_days(plant) or list(LUBE_DEFAULT_DAYS)
    horizon = today + timedelta(days=400)
    rows = (
        db.execute(
            select(LubricationPoint).where(
                LubricationPoint.plant_id == plant.id, LubricationPoint.is_active.is_(True), LubricationPoint.frequency_days.is_not(None)
            )
        )
        .scalars()
        .all()
    )
    load: Counter = Counter()
    wk: Counter = Counter()  # points per weekday (first due dates), to rotate ties over the weekdays
    movable: list[LubricationPoint] = []
    to_snap: list[LubricationPoint] = []
    final: dict[uuid.UUID, date | None] = {p.id: p.next_due_date for p in rows}
    snapped_pts: list[tuple[LubricationPoint, date]] = []
    moved, skipped = 0, 0
    removed: dict[uuid.UUID, int] = {}  # work order -> tasks removed from it
    pending_of: dict[uuid.UUID, Sequence[Any]] = {}
    for p in rows:
        tasks = db.execute(
            select(LubeTask, WorkOrder.status)
            .outerjoin(WorkOrder, WorkOrder.id == LubeTask.work_order_id)
            .where(LubeTask.point_id == p.id, LubeTask.status == LubeTaskStatus.PENDING)
        ).all()
        pending_of[p.id] = tasks
        due_never_done = p.last_done_date is None and p.next_due_date is not None and p.next_due_date <= today
        if due_never_done:
            if any(st is not None and st not in NOT_STARTED for _, st in tasks):
                skipped += 1  # work in progress: left alone
                _project(load, today, p.frequency_days or 1, days, horizon)
                continue
            movable.append(p)
        elif p.next_due_date is not None:
            nd = p.next_due_date
            if not tasks and nd > today and nd.isoweekday() not in days:
                to_snap.append(p)  # on a day off: placed below, on the least loaded lubrication day around it
            else:
                wk[nd.isoweekday()] += 1
                _project(load, max(nd, today), p.frequency_days or 1, days, horizon)
    to_snap.sort(key=lambda p: (p.next_due_date or today, p.code))
    for p in to_snap:
        assert p.next_due_date is not None
        lo = max(today, p.next_due_date - timedelta(days=3))
        around = [lo + timedelta(days=i) for i in range((p.next_due_date + timedelta(days=3) - lo).days + 1)]
        cands = [c for c in around if c.isoweekday() in days]
        nd = (
            min(cands, key=lambda c: (load[c], wk[c.isoweekday()], abs((c - p.next_due_date).days), c))
            if cands
            else snap_to_lube_day(p.next_due_date, days)
        )
        snapped_pts.append((p, nd))
        final[p.id] = nd
        wk[nd.isoweekday()] += 1
        _project(load, nd, p.frequency_days or 1, days, horizon)
    movable.sort(key=lambda p: (p.frequency_days or 1, p.code))
    new_dates: list[date] = []
    for p in movable:
        nd = _pick_day(load, wk, today, p.frequency_days or 1, days, horizon)
        moved += 1
        new_dates.append(nd)
        final[p.id] = nd
        for t, _ in pending_of[p.id]:
            if t.work_order_id:
                removed[t.work_order_id] = removed.get(t.work_order_id, 0) + 1
            if apply:
                db.delete(t)
        if apply:
            p.next_due_date = nd
    if apply:
        for p, nd in snapped_pts:
            p.next_due_date = nd
    db.flush()
    cancelled = 0
    for wid, n in removed.items():
        left = db.execute(select(func.count()).select_from(LubeTask).where(LubeTask.work_order_id == wid)).scalar_one()
        if (left if apply else left - n) > 0:
            continue
        cancelled += 1
        if apply:
            wo = db.get(WorkOrder, wid)
            assert wo is not None
            db.add(
                WOStatusHistory(
                    work_order_id=wo.id,
                    from_status=wo.status.value,
                    to_status=WOStatus.CANCELLED.value,
                    changed_by_id=None,
                    changed_at=utcnow(),
                    comment="Lubrication due dates spread over the lubrication days; points rescheduled",
                )
            )
            wo.status = WOStatus.CANCELLED
    due_soon = sum(1 for d in new_dates if d <= today + timedelta(days=7))
    by_weekday = Counter(d.isoweekday() for d in final.values() if d is not None)
    if apply:
        audit(
            db,
            "lube.due_dates_spread",
            plant_id=plant.id,
            entity_type="plant",
            entity_id=plant.id,
            data={"points": moved, "skipped": skipped, "snapped": len(snapped_pts), "work_orders_cancelled": cancelled, "days": days},
        )
    return {
        "points_rescheduled": moved,
        "points_moved_to_lube_days": len(snapped_pts),
        "points_skipped_in_progress": skipped,
        "work_orders_cancelled": cancelled,
        "points_due_next_7_days": due_soon,
        "lube_days": days,
        "points_per_weekday": {str(d): by_weekday.get(d, 0) for d in range(1, 8)},
        "applied": apply,
    }
