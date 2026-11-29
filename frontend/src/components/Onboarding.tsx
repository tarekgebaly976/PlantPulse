"use client";

import { Alert, Anchor, Badge, Button, CloseButton, Code, FileButton, FileInput, Group, MultiSelect, Paper, Stack, Text, Textarea, Title } from "@mantine/core";
import { IconCheck, IconDatabaseImport, IconEye, IconSend, IconUpload, IconUserShield } from "@tabler/icons-react";
import Link from "next/link";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Modal } from "@/components/Modal";
import { ErrorText, Loading } from "@/components/ui";
import { api, del, download, downloadPost, patch, post } from "@/lib/api";
import { fmtDate, useMut, useQ } from "@/lib/hooks";
import { useSession } from "@/lib/session";

interface OnbFile { id: string; filename: string; size_bytes: number; created_at: string }
interface OnbTemplate extends OnbFile {
  kind: string; importable: boolean; own_page: string | null; waits_for: string[];
  imported: { at: string; created: unknown } | null;
}
interface OnbRequest {
  id: string; number: string; kinds: string[]; note: string | null; status: string; created_at: string; sent_at: string | null;
  ready_at: string | null; closed_at: string | null; files_purged_at: string | null; files_deleted_on: string | null; files: OnbFile[];
  total_bytes: number; templates: OnbTemplate[];
}
interface Support { email: string | null; active: boolean; until: string | null; days: number; temp_password?: string | null }
interface OnbList { items: OnbRequest[]; kinds: string[]; max_files: number; max_total_mb: number; retention_days: number; support: Support }
interface Preview { total: number; valid: number; invalid: number; errors: { row: number; code?: string | null; errors: string[] }[]; warnings?: { row: number; warnings: string[] }[] }

const ACCEPT = ".xlsx,.csv,.pdf,.png,.jpg,.jpeg,.webp,.docx,.txt";
const STATUS_COLOR: Record<string, string> = { draft: "gray", sent: "blue", in_preparation: "yellow", ready: "teal", imported: "green", cancelled: "red" };
const WITH_SUPPORT = ["sent", "in_preparation", "ready"];
const OPEN = ["draft", ...WITH_SUPPORT];
const mb = (n: number) => (n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`);
const count = (v: unknown) => (typeof v === "number" ? String(v) : v && typeof v === "object" ? Object.entries(v).map(([k, x]) => `${k} ${x}`).join(", ") : "");

function upload(rid: string, f: File) {
  const fd = new FormData();
  fd.append("entity_type", "onboarding");
  fd.append("entity_id", rid);
  fd.append("category", "document");
  fd.append("file", f);
  return api("POST", "/attachments", fd);
}

function fileForm(f: File) {
  const fd = new FormData();
  fd.append("file", f);
  return fd;
}

/** Data onboarding: the plant sends its raw data files; PlantPulse support (let in for 14 days by the plant's
 *  administrator) uploads the prepared import files; the plant checks each one with Preview and imports it, in order. */
export function Onboarding() {
  const { t } = useTranslation();
  const { can } = useSession();
  const admin = can("plant.admin");
  const q = useQ<OnbList>("/onboarding", undefined, { retry: false });
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState<string | null>(null);
  const end = useMut(() => del("/onboarding/support"), { success: t("onb.support.ended") });
  if (q.isLoading) return <Loading />;
  if (q.error) return <Alert color="gray" maw={760}><ErrorText error={q.error} /></Alert>;
  const d = q.data as OnbList;
  return (
    <Stack maw={900}>
      <Text size="sm">{admin ? t("onb.intro") : t("onb.supportIntro")}</Text>
      {admin && <Text size="sm" c="dimmed">{t("onb.rules", { files: d.max_files, mb: d.max_total_mb, days: d.retention_days })}</Text>}
      {admin && d.support.active && d.support.until && (
        <Alert color="yellow" icon={<IconUserShield size={18} />} data-testid="support-active">
          <Group justify="space-between" gap="xs">
            <Text size="sm">{t("onb.support.activeUntil", { email: d.support.email, d: fmtDate(d.support.until, undefined, true) })}</Text>
            <Button size="xs" variant="light" color="red" loading={end.isPending} onClick={() => end.mutate(undefined)}>{t("onb.support.end")}</Button>
          </Group>
        </Alert>
      )}
      {admin && <Button w="fit-content" leftSection={<IconUpload size={16} />} onClick={() => setOpen(true)}>{t("onb.new")}</Button>}
      {d.items.length === 0 ? <Text size="sm" c="dimmed">{t("onb.none")}</Text>
        : d.items.map((r) => <RequestCard key={r.id} r={r} kinds={d.kinds} support={d.support} onPassword={setPassword} />)}
      {open && <NewRequest kinds={d.kinds} onClose={() => setOpen(false)} />}
      {password && (
        <Modal opened onClose={() => setPassword(null)} title={t("onb.support.passwordTitle")}>
          <Stack>
            <Text size="sm">{t("onb.support.passwordHint", { email: d.support.email })}</Text>
            <Code fz="lg" ta="center" p="sm" data-testid="support-password">{password}</Code>
            <Button onClick={() => setPassword(null)}>{t("onb.support.ok")}</Button>
          </Stack>
        </Modal>
      )}
    </Stack>
  );
}

function useKindOptions(kinds: string[]) {
  const { t } = useTranslation();
  return kinds.map((k) => ({ value: k, label: t(`onb.kind.${k}`) }));
}

function NewRequest({ kinds, onClose }: { kinds: string[]; onClose: () => void }) {
  const { t } = useTranslation();
  const options = useKindOptions(kinds);
  const [sel, setSel] = useState<string[]>([]);
  const [note, setNote] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [failed, setFailed] = useState<string | null>(null);
  const send = useMut(async () => {
    const r = await post<OnbRequest>("/onboarding", { kinds: sel, note });
    for (const f of files) {
      try { await upload(r.id, f); } catch (e) {
        setFailed(`${f.name}: ${(e as Error).message}`);
        throw new Error(t("onb.keptDraft", { number: r.number }));
      }
    }
    return post<OnbRequest>(`/onboarding/${r.id}/send`);
  }, { success: t("onb.sent"), onDone: onClose });
  return (
    <Modal opened onClose={onClose} title={t("onb.new")} size="lg">
      <Stack>
        <MultiSelect label={t("onb.kinds")} description={t("onb.kindsHint")} data={options} value={sel} onChange={setSel} required searchable />
        <FileInput label={t("onb.files")} description={t("onb.filesHint")} accept={ACCEPT} multiple clearable value={files} onChange={setFiles} required />
        <Textarea label={t("onb.note")} description={t("onb.noteHint")} autosize minRows={3} maxLength={4000} value={note} onChange={(e) => setNote(e.currentTarget.value)} />
        <Alert color="blue" variant="light">{t("onb.privacy")}</Alert>
        {failed && <Alert color="red">{failed}</Alert>}
        <Group justify="flex-end">
          <Button variant="default" onClick={onClose}>{t("common.cancel")}</Button>
          <Button leftSection={<IconSend size={16} />} disabled={!sel.length || !files.length} loading={send.isPending} onClick={() => send.mutate(undefined)}>{t("onb.send")}</Button>
        </Group>
      </Stack>
    </Modal>
  );
}

function RequestCard({ r, kinds, support, onPassword }: { r: OnbRequest; kinds: string[]; support: Support; onPassword: (p: string) => void }) {
  const { t } = useTranslation();
  const { can } = useSession();
  const admin = can("plant.admin");
  const options = useKindOptions(kinds);
  const draft = r.status === "draft";
  const add = useMut((f: File) => upload(r.id, f), { success: false });
  const remove = useMut((id: string) => del(`/attachments/${id}`), { success: false });
  const setKinds = useMut((k: string[]) => patch(`/onboarding/${r.id}`, { kinds: k }), { success: false });
  const send = useMut(() => post(`/onboarding/${r.id}/send`), { success: t("onb.sent") });
  const cancel = useMut(() => post(`/onboarding/${r.id}/cancel`), { success: t("onb.cancelled") });
  const letIn = useMut(() => post<Support>(`/onboarding/${r.id}/support`), {
    success: t("onb.support.granted"), onDone: (s) => { if (s.temp_password) onPassword(s.temp_password); },
  });
  return (
    <Paper withBorder p="sm" radius="md" data-testid={`onb-${r.number}`}>
      <Stack gap={6}>
        <Group justify="space-between" wrap="wrap" gap="xs">
          <Group gap="xs">
            <Text fw={700}>{r.number}</Text>
            <Badge color={STATUS_COLOR[r.status] ?? "gray"} variant="light" tt="none">{t(`onb.status.${r.status}`)}</Badge>
          </Group>
          <Text size="xs" c="dimmed">{r.sent_at ? t("onb.sentOn", { d: fmtDate(r.sent_at) }) : t("onb.startedOn", { d: fmtDate(r.created_at) })}</Text>
        </Group>
        <Text size="sm" c="dimmed">{t(`onb.statusHint.${r.status}`)}</Text>
        {draft && admin
          ? <MultiSelect size="xs" label={t("onb.kinds")} data={options} value={r.kinds} onChange={(k) => setKinds.mutate(k)} />
          : <Group gap={4}>{r.kinds.map((k) => <Badge key={k} variant="outline" tt="none" size="sm">{t(`onb.kind.${k}`)}</Badge>)}</Group>}
        {r.note && <Text size="sm" style={{ whiteSpace: "pre-wrap" }}>{r.note}</Text>}
        {r.files.length > 0 && <Text size="xs" fw={700} c="dimmed" mt={4}>{t("onb.rawFiles")}</Text>}
        {r.files.map((f) => (
          <Group key={f.id} justify="space-between" gap="xs" wrap="nowrap">
            <Anchor size="sm" onClick={() => void download(`/attachments/${f.id}/download`, undefined, f.filename)} style={{ wordBreak: "break-all" }}>{f.filename}</Anchor>
            <Group gap={4} wrap="nowrap">
              <Text size="xs" c="dimmed">{mb(f.size_bytes)}</Text>
              {draft && admin && <CloseButton size="sm" aria-label={t("common.delete")} onClick={() => remove.mutate(f.id)} />}
            </Group>
          </Group>
        ))}
        {r.files_purged_at && <Text size="xs" c="dimmed">{t("onb.purged", { d: fmtDate(r.files_purged_at) })}</Text>}
        {!r.files_purged_at && r.files_deleted_on && (r.files.length > 0 || r.templates.length > 0) && <Text size="xs" c="dimmed">{t("onb.deletedOn", { d: fmtDate(r.files_deleted_on) })}</Text>}
        {(WITH_SUPPORT.includes(r.status) || r.templates.length > 0) && <Templates r={r} />}
        <Group gap="xs" mt={4}>
          {draft && admin && (
            <FileButton onChange={(f) => f && add.mutate(f)} accept={ACCEPT}>
              {(props) => <Button size="xs" variant="light" leftSection={<IconUpload size={14} />} loading={add.isPending} {...props}>{t("onb.addFile")}</Button>}
            </FileButton>
          )}
          {draft && admin && <Button size="xs" leftSection={<IconSend size={14} />} disabled={!r.files.length || !r.kinds.length} loading={send.isPending} onClick={() => send.mutate(undefined)}>{t("onb.send")}</Button>}
          {admin && WITH_SUPPORT.includes(r.status) && support.email && (
            <Button size="xs" variant="light" color="yellow" leftSection={<IconUserShield size={14} />} loading={letIn.isPending}
              onClick={() => { if (window.confirm(t("onb.support.confirm", { email: support.email, days: support.days }))) letIn.mutate(undefined); }}>
              {support.active ? t("onb.support.extend", { days: support.days }) : t("onb.support.grant", { days: support.days })}
            </Button>
          )}
          {admin && OPEN.includes(r.status) && <Button size="xs" variant="subtle" color="red" loading={cancel.isPending} onClick={() => { if (window.confirm(t("onb.cancelConfirm"))) cancel.mutate(undefined); }}>{t("onb.cancel")}</Button>}
        </Group>
      </Stack>
    </Paper>
  );
}

/** The prepared import files of a request, in import order: Preview, then Import (the plant), or upload / remove (support). */
function Templates({ r }: { r: OnbRequest }) {
  const { t } = useTranslation();
  const { can } = useSession();
  const admin = can("plant.admin");
  const prepares = can("onboarding.support") && !admin; // PlantPulse support (administrators see the result)
  const working = WITH_SUPPORT.includes(r.status);
  const [previews, setPreviews] = useState<Record<string, Preview>>({});
  const addT = useMut((f: File) => api("POST", `/onboarding/${r.id}/templates`, fileForm(f)), { success: t("onb.tpl.added") });
  const ready = useMut(() => post(`/onboarding/${r.id}/ready`), { success: t("onb.tpl.markedReady") });
  const preview = useMut((id: string) => post<Preview>(`/onboarding/${r.id}/templates/${id}/preview`), { success: false });
  const runPreview = (id: string) => preview.mutate(id, { onSuccess: (p) => setPreviews((x) => ({ ...x, [id]: p })) });
  // An import changes what the other files can find (e.g. the equipment of a PM file): earlier previews are stale.
  const imp = useMut((id: string) => post(`/onboarding/${r.id}/templates/${id}/import`), { success: t("onb.tpl.imported"), onDone: () => setPreviews({}) });
  const removeT = useMut((id: string) => del(`/onboarding/${r.id}/templates/${id}`), { success: false });
  const all = useMut(async () => {
    for (const x of r.templates.filter((y) => y.importable && !y.imported)) await post(`/onboarding/${r.id}/templates/${x.id}/import`);
  }, { success: t("onb.tpl.imported"), onDone: () => setPreviews({}) });
  const left = r.templates.filter((x) => x.importable && !x.imported);
  return (
    <Stack gap={6} mt={6} p="xs" style={{ borderTop: "1px solid var(--mantine-color-default-border)" }} data-testid="onb-templates">
      <Group justify="space-between" gap="xs">
        <Title order={6}>{t("onb.tpl.title")}</Title>
        {admin && r.status === "ready" && left.length > 1 && (
          <Button size="xs" leftSection={<IconDatabaseImport size={14} />} loading={all.isPending} onClick={() => all.mutate(undefined)}>{t("onb.tpl.importAll")}</Button>
        )}
      </Group>
      {r.templates.length === 0 && <Text size="sm" c="dimmed">{prepares ? t("onb.tpl.noneSupport") : t("onb.tpl.none")}</Text>}
      {r.templates.map((x, i) => {
        const p = previews[x.id];
        return (
          <Paper key={x.id} withBorder p="xs" radius="sm">
            <Stack gap={4}>
              <Group justify="space-between" gap="xs" wrap="wrap">
                <Group gap={6}>
                  <Text size="sm" fw={600}>{i + 1}. {t(`onb.kind.${x.kind}`, { defaultValue: x.kind })}</Text>
                  {x.imported ? <Badge color="green" variant="light" tt="none">{t("onb.tpl.done", { n: count(x.imported.created), d: fmtDate(x.imported.at) })}</Badge>
                    : x.own_page ? <Badge color="gray" variant="light" tt="none">{t("onb.tpl.ownPage")}</Badge>
                    : x.waits_for.length ? <Badge color="orange" variant="light" tt="none">{t("onb.tpl.waits", { kinds: x.waits_for.map((k) => t(`onb.kind.${k}`)).join(", ") })}</Badge>
                    : null}
                </Group>
                <Anchor size="xs" onClick={() => void download(`/attachments/${x.id}/download`, undefined, x.filename)} style={{ wordBreak: "break-all" }}>{x.filename}</Anchor>
              </Group>
              {p && (
                <Alert color={p.invalid ? "red" : "teal"} p="xs">
                  <Text size="sm">{t("onb.tpl.previewLine", { total: p.total, valid: p.valid, invalid: p.invalid })}</Text>
                  {p.invalid > 0 && x.waits_for.length > 0 && <Text size="xs" fw={600}>{t("onb.tpl.waitsHint", { kinds: x.waits_for.map((k) => t(`onb.kind.${k}`)).join(", ") })}</Text>}
                  {p.errors.slice(0, 20).map((e) => <Text key={e.row} size="xs">{t("onb.tpl.row", { row: e.row })}: {e.errors.join("; ")}</Text>)}
                  {p.invalid > 0 && <Button mt={4} size="compact-xs" variant="subtle" color="red" onClick={() => void downloadPost(`/onboarding/${r.id}/templates/${x.id}/errors.csv`, new FormData(), `${x.kind}_import_errors.csv`)}>errors.csv</Button>}
                </Alert>
              )}
              <Group gap="xs">
                {x.own_page && !x.imported && <Button size="compact-xs" variant="light" component={Link} href={x.own_page}>{t("onb.tpl.openPage")}</Button>}
                {x.importable && !x.imported && <Button size="compact-xs" variant="light" leftSection={<IconEye size={12} />} loading={preview.isPending && preview.variables === x.id} onClick={() => runPreview(x.id)}>{t("onb.tpl.preview")}</Button>}
                {admin && r.status === "ready" && x.importable && !x.imported && (
                  <Button size="compact-xs" color="teal" leftSection={<IconCheck size={12} />} disabled={x.waits_for.length > 0 || (p ? p.invalid > 0 : false)}
                    loading={imp.isPending && imp.variables === x.id} onClick={() => imp.mutate(x.id)}>{t("onb.tpl.import")}</Button>
                )}
                {working && !x.imported && (prepares || admin) && <Button size="compact-xs" variant="subtle" color="red" onClick={() => removeT.mutate(x.id)}>{t("common.delete")}</Button>}
              </Group>
            </Stack>
          </Paper>
        );
      })}
      {prepares && working && (
        <Group gap="xs">
          <FileButton onChange={(f) => f && addT.mutate(f)} accept=".xlsx,.csv">
            {(props) => <Button size="xs" variant="light" leftSection={<IconUpload size={14} />} loading={addT.isPending} {...props}>{t("onb.tpl.upload")}</Button>}
          </FileButton>
          {r.status !== "ready" && <Button size="xs" leftSection={<IconCheck size={14} />} disabled={!r.templates.length} loading={ready.isPending} onClick={() => ready.mutate(undefined)}>{t("onb.tpl.ready")}</Button>}
        </Group>
      )}
      {prepares && working && <Text size="xs" c="dimmed">{t("onb.tpl.nameHint")}</Text>}
    </Stack>
  );
}
