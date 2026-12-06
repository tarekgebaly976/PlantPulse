"use client";

import { ActionIcon, AppShell, Avatar, Badge, Box, useComputedColorScheme, useMantineColorScheme, Burger, Button, Group, Indicator, Menu, NavLink, PasswordInput, ScrollArea, Select, Stack, Text, Tooltip, UnstyledButton } from "@mantine/core";
import { Modal } from "@/components/Modal";
import { useDisclosure, useLocalStorage, useMediaQuery, useNetwork } from "@mantine/hooks";
import {
  IconAlertTriangle, IconBell, IconBox, IconBuildingFactory2, IconChartLine, IconNotebook, IconCalendarTime, IconCalendarWeek, IconChartBar, IconClipboardList, IconDashboard, IconDroplet, IconFishBone, IconHeartRateMonitor,
  IconAdjustments, IconBulb, IconDatabaseImport, IconChevronDown, IconMenu2, IconScissors, IconRuler2, IconFirstAidKit, IconGauge, IconKey, IconLanguage, IconLogout, IconMoon, IconPlus, IconSun, IconQrcode, IconSettings, IconSitemap, IconTool, IconToolsKitchen, IconUserCheck, IconWifi, IconWifiOff, IconRoute,
} from "@tabler/icons-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { loadCatalog, pendingCount } from "@/lib/offline";
import { post } from "@/lib/api";
import { useMut, useQ } from "@/lib/hooks";
import { LANGS } from "@/lib/i18n";
import { useSession } from "@/lib/session";
import { InstanceBanner } from "./InstanceBanner";
import { GlobalSearch } from "./Search";
import { Loading } from "./ui";

/** feature: hidden when the plant's production setup switches the feature off; label: the plant may rename the entry. */
type NavItem = { href: string; key: string; icon: typeof IconDashboard; perm?: string; notPerm?: string; feature?: string; label?: string };
const NAV_GROUPS: { key: string | null; items: NavItem[] }[] = [
  { key: null, items: [{ href: "/", key: "nav.home", icon: IconDashboard }] },
  { key: "navGroup.daily", items: [
    { href: "/my-work", key: "nav.myWork", icon: IconUserCheck, perm: "wo.view" },
    { href: "/scan", key: "nav.scan", icon: IconQrcode, perm: "asset.view" },
    { href: "/field", key: "nav.field", icon: IconRoute, perm: "request.create" },
    { href: "/requests", key: "nav.requests", icon: IconAlertTriangle, perm: "request.create" },
    { href: "/work-orders", key: "nav.workOrders", icon: IconClipboardList, perm: "wo.view" },
  ] },
  { key: "navGroup.operations", items: [
    { href: "/operations/dashboard", key: "nav.opsDashboard", icon: IconChartLine, perm: "op.view", feature: "dashboard" },
    { href: "/operations", key: "nav.operations", icon: IconBuildingFactory2, perm: "op.view", feature: "reports", label: "reports" },
    { href: "/operations/logs", key: "nav.opsLogs", icon: IconNotebook, perm: "op.view", feature: "logs", label: "logs" },
    { href: "/operations/kpis", key: "nav.opsKpis", icon: IconGauge, perm: "op.view", feature: "kpis" },
    { href: "/operations/insights", key: "nav.opsInsights", icon: IconBulb, perm: "op.view", feature: "insights" },
    { href: "/operations/trim-loss", key: "nav.trimLoss", icon: IconScissors, perm: "op.view", feature: "reports" },
    { href: "/operations/cutting", key: "nav.cutPlan", icon: IconRuler2, perm: "op.view", feature: "reports" },
    { href: "/operations/incidents", key: "nav.opsIncidents", icon: IconFirstAidKit, perm: "op.view", feature: "incidents" },
    { href: "/operations/setup", key: "nav.opsSetup", icon: IconAdjustments, perm: "op.manage" },
  ] },
  { key: "navGroup.maintenance", items: [
    { href: "/schedule", key: "nav.schedule", icon: IconCalendarWeek, perm: "wo.view" },
    { href: "/pm", key: "nav.pm", icon: IconCalendarTime, perm: "pm.view" },
    { href: "/lubrication", key: "nav.lubrication", icon: IconDroplet, perm: "lube.view" },
    { href: "/pdm", key: "nav.pdm", icon: IconHeartRateMonitor, perm: "pdm.view" },
    { href: "/shutdowns", key: "nav.shutdowns", icon: IconTool, perm: "shutdown.view" },
    { href: "/rca", key: "nav.rca", icon: IconFishBone, perm: "rca.view" },
  ] },
  { key: "navGroup.resources", items: [
    { href: "/assets", key: "nav.assets", icon: IconSitemap, perm: "asset.view" },
    { href: "/inventory", key: "nav.inventory", icon: IconBox, perm: "inventory.view" },
    { href: "/shifts", key: "nav.shifts", icon: IconToolsKitchen, perm: "shift.view" },
  ] },
  { key: "navGroup.insight", items: [
    { href: "/kpis", key: "nav.kpis", icon: IconChartBar, perm: "kpi.view" },
    { href: "/admin", key: "nav.admin", icon: IconSettings, perm: "plant.admin" },
    // PlantPulse support (let in for data onboarding); administrators open it under Administration.
    { href: "/onboarding", key: "nav.onboarding", icon: IconDatabaseImport, perm: "onboarding.support", notPerm: "plant.admin" },
  ] },
];

/** Counts shown next to a menu entry (from the dashboard summary, shared with the dashboard page). */
interface NavCounts {
  my_open_work?: number; open_emergencies?: number; new_requests?: number; pm_pending_approvals?: number; lube_overdue?: number;
  open_alerts?: { critical: number; warning: number }; awaiting_approval?: number; awaiting_review?: number;
}

/** What a user mostly does, from the permissions (so custom roles follow too): it picks the second slot of the bottom
 * bar and the menu group that is open at first on a phone. */
type Focus = "production" | "orders" | "stores" | "work";
function focusOf(can: (p: string) => boolean, production: boolean): Focus {
  if (production && can("op.enter") && !can("wo.plan")) return "production"; // operators, shift leaders, production manager
  if (can("wo.approve") || can("wo.plan")) return "orders"; // supervisors, planners, engineers, managers
  if (can("inventory.transact") && !can("request.create")) return "stores"; // storekeeper
  return "work"; // technicians and everyone else
}
const FOCUS_GROUP: Record<Focus, string> = { production: "navGroup.operations", orders: "navGroup.maintenance", stores: "navGroup.resources", work: "navGroup.maintenance" };
function navCount(href: string, s: NavCounts | undefined): { n: number; color: string } | null {
  if (!s) return null;
  const v: Record<string, [number | undefined, string]> = {
    "/my-work": [s.my_open_work, "brand.4"], "/work-orders": [s.open_emergencies, "red"], "/requests": [s.new_requests, "accent"],
    "/pm": [s.pm_pending_approvals, "accent"], "/lubrication": [s.lube_overdue, "orange"], "/pdm": [s.open_alerts?.critical, "red"],
  };
  const e = v[href];
  return e && e[0] ? { n: e[0], color: e[1] } : null;
}

const humanRole = (code: string) => {
  if (code === "plantpulse_support") return "PlantPulse support";
  const s = code.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
};
const initials = (name: string) => name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

export function AppFrame({ children }: { children: ReactNode }) {
  const { me, loading, offline, plant, setPlant, can, logout, setLocale } = useSession();
  const { t, i18n } = useTranslation();
  const [opened, { toggle, close }] = useDisclosure();
  const [pwOpen, pw] = useDisclosure();
  const pathname = usePathname();
  const router = useRouter();
  const net = useNetwork();
  const notif = useQ<{ unread: number }>("/notifications", { limit: 1, unread: true }, { refetchInterval: 60_000 });
  // The closest menu entry is highlighted (e.g. /operations/logs highlights Daily logs, not Production reports).
  const activeHref = pathname === "/" ? "/" : NAV_GROUPS.flatMap((g) => g.items.map((x) => x.href))
    .filter((h) => h !== "/" && (pathname === h || pathname.startsWith(`${h}/`))).sort((a, b) => b.length - a.length)[0];
  const counts = useQ<NavCounts>("/dashboard/summary", undefined, { refetchInterval: 60_000 });
  const opCfg = useQ<{ features: Record<string, boolean>; labels: Record<string, string> }>(can("op.view") ? "/operations/config" : null, undefined, { staleTime: 300_000 });
  const navShown = (n: NavItem) => (!n.perm || can(n.perm)) && (!n.notPerm || !can(n.notPerm)) && (!n.feature || opCfg.data?.features?.[n.feature] !== false);
  const navLabel = (n: NavItem) => (n.label && opCfg.data?.labels?.[n.label]) || t(n.key);
  const wide = useMediaQuery("(min-width: 62em)", true);
  const production = !!opCfg.data && opCfg.data.features.reports !== false;
  const focus = focusOf(can, production);
  // Until the user opens or closes a group, the group of their daily work is open.
  const [navStored, setNavOpen] = useLocalStorage<string[] | null>({ key: "pp-nav-open", defaultValue: null });
  const navOpen = navStored ?? [FOCUS_GROUP[focus]];
  const { setColorScheme } = useMantineColorScheme();
  const dark = useComputedColorScheme("light", { getInitialValueInEffect: true }) === "dark";
  // Inside the installed app only (it serves every company): back to the website's company-code page. The company
  // stays saved there until another code is entered, so "Back" returns here, still signed in.
  const [switchUrl, setSwitchUrl] = useState<string | null>(null);
  useEffect(() => {
    const installed = window.matchMedia("(display-mode: standalone)").matches || document.referrer.startsWith("android-app://");
    if (!installed) return;
    fetch("/api/v1/meta").then((r) => (r.ok ? r.json() : null))
      .then((m: { company_switch_url?: string | null } | null) => setSwitchUrl(m?.company_switch_url ?? null)).catch(() => undefined);
  }, []);

  useEffect(() => { if (!loading && !me && !offline) router.replace("/login"); }, [loading, me, offline, router]);
  useEffect(() => close(), [pathname, close]);
  // Phones: tabs are one row that scrolls sideways; a page opened on a later tab (e.g. /pm?tab=approvals) shows it.
  useEffect(() => {
    const id = window.setTimeout(() => {
      for (const tab of document.querySelectorAll<HTMLElement>(".pp-main .mantine-Tabs-list > .mantine-Tabs-tab[data-active]")) {
        const list = tab.parentElement;
        if (!list || list.scrollWidth <= list.clientWidth) continue;
        const r = tab.getBoundingClientRect(), l = list.getBoundingClientRect();
        if (r.left < l.left || r.right > l.right) list.scrollBy({ left: r.left + r.width / 2 - (l.left + l.width / 2) });
      }
    }, 700);
    return () => window.clearTimeout(id);
  }, [pathname]);
  // Without internet the app's pages cannot load their data: moving to any page (Back included) leads to the
  // offline dashboard. Only on navigation: a connection lost while typing on a page does not throw the user out.
  useEffect(() => { if (!navigator.onLine && pathname !== "/") window.location.replace("/"); }, [pathname]);
  if ((!loading && !me && offline) || (!net.online && pathname === "/")) return <OfflineHome />;
  if (loading || !me) return <Loading />;
  if (!plant) return <Text p="xl">{t("app.noPlants")}</Text>;

  return (
    <AppShell header={{ height: 60 }} navbar={{ width: 260, breakpoint: "md", collapsed: { mobile: !opened } }} padding="md">
      <AppShell.Header className="pp-header">
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap" className="pp-hdr-left">
            <Burger opened={opened} onClick={toggle} hiddenFrom="md" size="sm" aria-label="menu" />
            <Link href="/" style={{ textDecoration: "none", color: "inherit" }}><Group gap={10} wrap="nowrap">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/icons/icon.svg" alt="" width={32} height={32} style={{ display: "block" }} />
              <Stack gap={0} visibleFrom="xs">
                <Text fw={800} size="lg" lh={1.1} c="var(--pp-strong)">{t("app.name")}</Text>
                <Text size="xs" c="dimmed" lh={1.2} truncate maw={260}>{plant.plant_name}</Text>
              </Stack>
            </Group></Link>
            <InstanceBanner inline />
          </Group>
          <Group gap={6} wrap="nowrap" style={{ minWidth: 0 }} className="pp-hdr-right">
            <Tooltip label={net.online ? t("app.online") : t("field.offlineHint")}>
              {net.online ? (
                <Badge data-testid="net-status" color="teal" variant="light" leftSection={<IconWifi size={14} />}>
                  <Text span size="xs" visibleFrom="sm">{t("app.online")}</Text>
                </Badge>
              ) : ( /* offline: one tap to the field round, which works without internet */
                <Badge data-testid="net-status" color="red" variant="light" leftSection={<IconWifiOff size={14} />} component={Link} href="/field" style={{ cursor: "pointer" }}>
                  <Text span size="xs" visibleFrom="sm">{t("app.offline")}</Text>
                </Badge>
              )}
            </Tooltip>
            {me.plants.length > 1 ? (
              <Select size="xs" w={{ base: 84, sm: 150 }} aria-label={t("app.plant")} value={plant.plant_id} onChange={(v) => v && setPlant(v)} allowDeselect={false}
                data={me.plants.map((p) => ({ value: p.plant_id, label: p.plant_code }))} />
            ) : <Badge variant="outline" visibleFrom="sm">{plant.plant_code}</Badge>}
            <GlobalSearch />
            <Indicator disabled={!notif.data?.unread} label={notif.data?.unread} size={16} color="red">
              <ActionIcon variant="subtle" component={Link} href="/notifications" aria-label={t("nav.notifications")}><IconBell size={20} /></ActionIcon>
            </Indicator>
            <Tooltip label={dark ? t("app.lightMode") : t("app.darkMode")}>
              <ActionIcon visibleFrom="sm" variant="subtle" aria-label={dark ? t("app.lightMode") : t("app.darkMode")} data-testid="color-scheme"
                onClick={() => setColorScheme(dark ? "light" : "dark")}>{dark ? <IconSun size={20} /> : <IconMoon size={20} />}</ActionIcon>
            </Tooltip>
            <Menu>
              <Menu.Target><ActionIcon visibleFrom="sm" variant="subtle" aria-label={t("app.language")}><IconLanguage size={20} /></ActionIcon></Menu.Target>
              <Menu.Dropdown>
                {LANGS.map((l) => <Menu.Item key={l.code} onClick={() => void setLocale(l.code)} fw={i18n.language === l.code ? 700 : 400}>{l.label}</Menu.Item>)}
              </Menu.Dropdown>
            </Menu>
            <Menu>
              <Menu.Target><ActionIcon variant="subtle" aria-label="account" data-testid="account-menu"><IconUserCheck size={20} /></ActionIcon></Menu.Target>
              <Menu.Dropdown>
                <Menu.Label>{me.full_name}<br />{plant.plant_name} · {plant.role}</Menu.Label>
                {/* Phones: the header has no room for these two, so they live here */}
                <Menu.Item hiddenFrom="sm" leftSection={dark ? <IconSun size={16} /> : <IconMoon size={16} />} onClick={() => setColorScheme(dark ? "light" : "dark")}>
                  {dark ? t("app.lightMode") : t("app.darkMode")}</Menu.Item>
                {LANGS.map((l) => <Menu.Item hiddenFrom="sm" key={`m-${l.code}`} leftSection={<IconLanguage size={16} />} fw={i18n.language === l.code ? 700 : 400}
                  onClick={() => void setLocale(l.code)}>{l.label}</Menu.Item>)}
                <Menu.Divider hiddenFrom="sm" />
                <Menu.Item leftSection={<IconKey size={16} />} onClick={pw.open}>{t("auth.changePassword")}</Menu.Item>
                {switchUrl && <Menu.Item leftSection={<IconBuildingFactory2 size={16} />} component="a" href={switchUrl} data-testid="menu-change-company">
                  {t("app.changeCompany")}</Menu.Item>}
                <Menu.Item leftSection={<IconLogout size={16} />} onClick={() => void logout()}>{t("app.logout")}</Menu.Item>
              </Menu.Dropdown>
            </Menu>
          </Group>
        </Group>
      </AppShell.Header>
      <AppShell.Navbar p="xs" className="pp-nav">
        <AppShell.Section grow component={ScrollArea} scrollbarSize={8} type="auto" offsetScrollbars className="pp-nav-scroll">
          {NAV_GROUPS.map((g) => {
            const items = g.items.filter(navShown);
            if (items.length === 0) return null;
            // Phones: the daily-work group is always open; the others fold so the menu fits without long scrolling.
            // The group of the open page opens by itself. Computers keep every group open.
            const foldable = !wide && g.key !== null && g.key !== "navGroup.daily";
            const hasActive = items.some((n) => n.href === activeHref);
            const open = !foldable || hasActive || navOpen.includes(g.key ?? "");
            // A folded group still shows how many things wait inside it.
            const waiting = open ? 0 : items.reduce((sum, n) => sum + (navCount(n.href, counts.data)?.n ?? 0), 0);
            return (
              <div key={g.key ?? "top"}>
                {g.key && (foldable ? (
                  <UnstyledButton className="pp-nav-group pp-nav-fold" aria-expanded={open} data-testid={`nav-group-${g.key}`}
                    onClick={() => !hasActive && setNavOpen(navOpen.includes(g.key ?? "") ? navOpen.filter((k) => k !== g.key) : [...navOpen, g.key ?? ""])}>
                    <span>{t(g.key)}</span>
                    <Group gap={6} wrap="nowrap">
                      {waiting > 0 && <Badge size="sm" circle={waiting < 10} color="accent" variant="filled" aria-hidden>{waiting}</Badge>}
                      <IconChevronDown size={16} style={{ transform: open ? undefined : "rotate(var(--pp-fold-rot, -90deg))", transition: "transform 150ms" }} />
                    </Group>
                  </UnstyledButton>
                ) : <div className="pp-nav-group">{t(g.key)}</div>)}
                {open && items.map((n) => {
                  const c = navCount(n.href, counts.data);
                  return (
                    <NavLink key={n.href} component={Link} href={n.href} label={navLabel(n)} leftSection={<n.icon size={19} stroke={1.7} />}
                      className="tap-target pp-navlink" active={n.href === activeHref}
                      rightSection={c ? <Badge size="sm" circle={c.n < 10} color={c.color} variant="filled" aria-hidden>{c.n}</Badge> : undefined}
                      aria-label={navLabel(n)} />
                  );
                })}
              </div>
            );
          })}
        </AppShell.Section>
        <AppShell.Section className="pp-user">
          <Group gap="sm" wrap="nowrap">
            <Avatar color="accent" variant="filled" radius="xl" size={36}>{initials(me.full_name)}</Avatar>
            <Stack gap={0} style={{ minWidth: 0 }}>
              <Text size="sm" fw={600} c="white" truncate>{me.full_name}</Text>
              <Text size="xs" c="var(--pp-nav-text)" truncate>{plant.plant_code} · {humanRole(plant.role)}</Text>
            </Stack>
          </Group>
        </AppShell.Section>
      </AppShell.Navbar>
      <AppShell.Main className="pp-main pp-has-bottom-nav">{children}</AppShell.Main>
      {!opened && <BottomNav pathname={pathname} counts={counts.data} focus={focus} production={production} onMore={toggle} />}
      <ChangePassword opened={pwOpen} onClose={pw.close} />
    </AppShell>
  );
}

/** Phones and tablets: Home, the user's daily list, Create, Scan and More (the full menu), always one tap away.
 * The second slot follows what the user mostly does: My work (technicians), Work orders with what waits for approval
 * or review (supervisors, planners, managers), Production reports (production users), Spare parts (storekeepers).
 * Notifications live in the bell at the top. */
function BottomNav({ pathname, counts, focus, production, onMore }: {
  pathname: string; counts: NavCounts | undefined; focus: Focus; production: boolean; onMore: () => void;
}) {
  const { t } = useTranslation();
  const { can } = useSession();
  const label = (text: string) => <span style={{ maxWidth: "100%", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{text}</span>;
  const item = (href: string, text: string, Icon: typeof IconDashboard, n = 0, testid?: string) => (
    <Link href={href} data-active={(href === "/" ? pathname === "/" : pathname === href || pathname.startsWith(`${href}/`)) || undefined} aria-label={text} data-testid={testid}>
      <Indicator disabled={!n} label={n} size={16} color="red" offset={2}><Icon size={24} stroke={1.7} /></Indicator>
      {label(text)}
    </Link>
  );
  const second =
    focus === "production" ? item("/operations", t("nav.operations"), IconBuildingFactory2, 0, "bottom-second")
    : focus === "orders" && can("wo.view") ? item("/work-orders", t("nav.workOrders"), IconClipboardList, (counts?.awaiting_approval ?? 0) + (counts?.awaiting_review ?? 0), "bottom-second")
    : focus === "stores" && can("inventory.view") ? item("/inventory", t("nav.inventory"), IconBox, 0, "bottom-second")
    : can("wo.view") ? item("/my-work", t("nav.myWork"), IconUserCheck, counts?.my_open_work ?? 0, "bottom-second") : null;
  // Create: only what this user may create. One choice opens at once, no extra tap.
  const report = production && can("op.enter") && { href: "/operations?new=1", text: t("ops.newReport"), Icon: IconBuildingFactory2, color: "var(--pp-strong)" };
  const creates = [
    focus === "production" && report,
    can("request.create") && { href: "/requests?new=1", text: t("req.new"), Icon: IconAlertTriangle, color: "var(--mantine-color-red-6)" },
    can("wo.create") && { href: "/work-orders/new", text: t("wo.new"), Icon: IconClipboardList, color: "var(--pp-strong)" },
    focus !== "production" && report,
  ].filter((c): c is { href: string; text: string; Icon: typeof IconDashboard; color: string } => !!c);
  const fab = <span className="pp-fab-circle"><IconPlus size={28} stroke={2.2} /></span>;
  return (
    <Box hiddenFrom="md" component="nav" className="pp-bottom-nav" data-testid="bottom-nav" aria-label="shortcuts">
      {item("/", t("nav.home"), IconDashboard)}
      {second}
      {creates.length === 1 && creates[0] && <Link href={creates[0].href} className="pp-fab" aria-label={creates[0].text}>{fab}</Link>}
      {creates.length > 1 && (
        <Menu position="top" offset={10} withinPortal shadow="md" width={240}>
          <Menu.Target>
            <UnstyledButton className="pp-fab" aria-label={t("nav.create")} data-testid="create-menu">{fab}</UnstyledButton>
          </Menu.Target>
          <Menu.Dropdown>
            {creates.map((c) => (
              <Menu.Item key={c.href} component={Link} href={c.href} className="tap-target" leftSection={<c.Icon size={20} color={c.color} />}>{c.text}</Menu.Item>
            ))}
          </Menu.Dropdown>
        </Menu>
      )}
      {can("asset.view") && item("/scan", t("nav.scan"), IconQrcode)}
      <UnstyledButton onClick={onMore} aria-label={t("nav.more")} data-testid="bottom-more">
        <IconMenu2 size={24} stroke={1.7} />
        {label(t("nav.more"))}
      </UnstyledButton>
    </Box>
  );
}

export function Guard({ perm, children }: { perm: string; children: ReactNode }) {
  const { can } = useSession();
  const { t } = useTranslation();
  // UX only: the backend enforces every permission independently.
  if (!can(perm)) return <Text c="dimmed" p="xl">{t("app.noAccess")}</Text>;
  return <>{children}</>;
}

function ChangePassword({ opened, onClose }: { opened: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  const empty = { current: "", next: "", repeat: "" };
  const [f, setF] = useState(empty);
  const done = () => { setF(empty); onClose(); };
  const m = useMut(() => post("/auth/change-password", { current_password: f.current, new_password: f.next }), { success: t("auth.passwordChanged"), onDone: done });
  const mismatch = f.repeat.length > 0 && f.repeat !== f.next;
  return (
    <Modal opened={opened} onClose={done} title={t("auth.changePassword")}>
      <Stack>
        <PasswordInput label={t("auth.currentPassword")} autoComplete="current-password" value={f.current} onChange={(e) => setF({ ...f, current: e.currentTarget.value })} />
        <PasswordInput label={t("auth.newPassword")} description={t("auth.passwordRule")} autoComplete="new-password" value={f.next} onChange={(e) => setF({ ...f, next: e.currentTarget.value })} />
        <PasswordInput label={t("auth.repeatPassword")} autoComplete="new-password" value={f.repeat} error={mismatch ? t("auth.passwordMismatch") : undefined}
          onChange={(e) => setF({ ...f, repeat: e.currentTarget.value })} />
        <Button onClick={() => m.mutate(undefined)} loading={m.isPending} disabled={!f.current || f.next.length < 12 || f.next !== f.repeat}>{t("common.save")}</Button>
      </Stack>
    </Modal>
  );
}

/** Offline dashboard: what works without internet (the field round), what waits on this phone, and how fresh the
 *  equipment on the phone is. Every page opened without internet leads here; the normal dashboard comes back by
 *  itself when the connection does. */
function OfflineHome() {
  const { t } = useTranslation();
  const [info, setInfo] = useState<{ waiting: number; equipment: number | null; updated: string | null } | null>(null);
  useEffect(() => {
    let alive = true;
    void (async () => {
      const [waiting, cat] = await Promise.all([pendingCount().catch(() => 0), loadCatalog().catch(() => undefined)]);
      if (alive) setInfo({ waiting, equipment: cat ? cat.assets.length : null, updated: cat ? cat.generated_at : null });
    })();
    const back = () => window.location.reload();
    window.addEventListener("online", back);
    return () => { alive = false; window.removeEventListener("online", back); };
  }, []);
  return (
    <Stack align="center" justify="center" p="xl" mih="80vh" gap="md" data-testid="offline-panel" style={{ textAlign: "center" }}>
      <IconWifiOff size={48} color="var(--mantine-color-red-6)" />
      <Text fw={800} size="xl">{t("field.offlineHomeTitle")}</Text>
      <Text c="dimmed" maw={440}>{t("field.offlinePanel")}</Text>
      {info && (
        <Stack gap={4}>
          <Text fw={600} c={info.waiting ? "orange.8" : undefined} data-testid="offline-waiting">{t("field.waitingN", { n: info.waiting })}</Text>
          <Text size="sm" c="dimmed">{info.equipment === null ? t("field.notPrepared") : t("field.ready", { n: info.equipment, date: new Date(info.updated!).toLocaleString() })}</Text>
        </Stack>
      )}
      {/* a full page load: the service worker serves the kept field round without internet */}
      <Button component="a" href="/field" size="lg" leftSection={<IconRoute size={20} />} className="tap-target">{t("nav.field")}</Button>
    </Stack>
  );
}
