"""Data onboarding: a plant administrator sends the plant's raw data files (any shape) to PlantPulse, which prepares
them as import templates. The files are ordinary attachments (entity_type "onboarding") of the request."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, PlantScoped, Timestamped, fk, uuid_pk

# draft: files are being added · sent: PlantPulse was told · in_preparation / ready / imported: set while PlantPulse
# prepares the templates (phase B) · cancelled
ONBOARDING_STATUSES = ("draft", "sent", "in_preparation", "ready", "imported", "cancelled")


class OnboardingRequest(Base, PlantScoped, Timestamped):
    __tablename__ = "onboarding_requests"
    __table_args__ = (
        UniqueConstraint("plant_id", "number"),
        CheckConstraint("status IN ('draft','sent','in_preparation','ready','imported','cancelled')", name="status"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    number: Mapped[str] = mapped_column(String(20))  # DO-0001
    kinds: Mapped[list] = mapped_column(JSONB, default=list)  # what the files hold: assets, pm_plans, ... other
    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    created_by_id: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, index=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # cancelled or imported
    files_purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # files deleted after retention
    ready_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # PlantPulse said the import files are ready
    # Prepared import files already imported: {attachment id: {"kind", "at", "by", "created"}}
    imported: Mapped[dict] = mapped_column(JSONB, default=dict, server_default="{}")
