"use client";

import { Alert, Anchor, Badge, Button, CloseButton, FileButton, FileInput, Group, MultiSelect, Paper, Stack, Text, Textarea } from "@mantine/core";
import { IconSend, IconUpload } from "@tabler/icons-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Modal } from "@/components/Modal";
import { ErrorText, Loading } from "@/components/ui";
import { api, del, download, patch, post } from "@/lib/api";
import { fmtDate, useMut, useQ } from "@/lib/hooks";

interface OnbFile { id: string; filename: string; size_bytes: number; created_at: string }
interface OnbRequest {
  id: string; number: string; kinds: string[]; note: string | null; status: string; created_at: string; sent_at: string | null;
  closed_at: string | null; files_purged_at: string | null; files_deleted_on: string | null; files: OnbFile[]; total_bytes: number;
}
interface OnbList { items: OnbRequest[]; kinds: string[]; max_files: number; max_total_mb: number; retention_days: number }

const ACCEPT = ".xlsx,.csv,.pdf,.png,.jpg,.jpeg,.webp,.docx,.txt";
const STATUS_COLOR: Record<string, string> = { draft: "gray", sent: "blue", in_preparation: "yellow", ready: "teal", imported: "green", cancelled: "red" };
const mb = (n: number) => (n < 1024 * 1024 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`);

function upload(rid: string, f: File) {
  const fd = new FormData();
  fd.append("entity_type", "onboarding");
  fd.append("entity_id", rid);
  fd.append("category", "document");
  fd.append("file", f);
  return api("POST", "/attachments", fd);
}

/** Admin → Data onboarding: send the plant's raw data files to PlantPulse, which prepares the import templates. */
export function Onboarding() {
  const { t } = useTranslation();
  const q = useQ<OnbList>("/onboarding", undefined, { retry: false });
  const [open, setOpen] = useState(false);
  if (q.isLoading) return <Loading />;
  if (q.error) return <Alert color="gray" maw={760}><ErrorText error={q.error} /></Alert>;
  const d = q.data as OnbList;
  return (
    <Stack maw={860}>
      <Text size="sm">{t("onb.intro")}</Text>
      <Text size="sm" c="dimmed">{t("onb.rules", { files: d.max_files, mb: d.max_total_mb, days: d.retention_days })}</Text>
      <Button w="fit-content" leftSection={<IconUpload size={16} />} onClick={() => setOpen(true)}>{t("onb.new")}</Button>
      {d.items.length === 0 ? <Text size="sm" c="dimmed">{t("onb.none")}</Text> : d.items.map((r) => <RequestCard key={r.id} r={r} kinds={d.kinds} />)}
      {open && <NewRequest kinds={d.kinds} onClose={() => setOpen(false)} />}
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

function RequestCard({ r, kinds }: { r: OnbRequest; kinds: string[] }) {
  const { t } = useTranslation();
  const options = useKindOptions(kinds);
  const draft = r.status === "draft";
  const add = useMut((f: File) => upload(r.id, f), { success: false });
  const remove = useMut((id: string) => del(`/attachments/${id}`), { success: false });
  const setKinds = useMut((k: string[]) => patch(`/onboarding/${r.id}`, { kinds: k }), { success: false });
  const send = useMut(() => post(`/onboarding/${r.id}/send`), { success: t("onb.sent") });
  const cancel = useMut(() => post(`/onboarding/${r.id}/cancel`), { success: t("onb.cancelled") });
  return (
    <Paper withBorder p="sm" radius="md">
      <Stack gap={6}>
        <Group justify="space-between" wrap="wrap" gap="xs">
          <Group gap="xs">
            <Text fw={700}>{r.number}</Text>
            <Badge color={STATUS_COLOR[r.status] ?? "gray"} variant="light" tt="none">{t(`onb.status.${r.status}`)}</Badge>
          </Group>
          <Text size="xs" c="dimmed">{r.sent_at ? t("onb.sentOn", { d: fmtDate(r.sent_at) }) : t("onb.startedOn", { d: fmtDate(r.created_at) })}</Text>
        </Group>
        <Text size="sm" c="dimmed">{t(`onb.statusHint.${r.status}`)}</Text>
        {draft
          ? <MultiSelect size="xs" label={t("onb.kinds")} data={options} value={r.kinds} onChange={(k) => setKinds.mutate(k)} />
          : <Group gap={4}>{r.kinds.map((k) => <Badge key={k} variant="outline" tt="none" size="sm">{t(`onb.kind.${k}`)}</Badge>)}</Group>}
        {r.note && <Text size="sm" style={{ whiteSpace: "pre-wrap" }}>{r.note}</Text>}
        {r.files.map((f) => (
          <Group key={f.id} justify="space-between" gap="xs" wrap="nowrap">
            <Anchor size="sm" onClick={() => void download(`/attachments/${f.id}/download`, undefined, f.filename)} style={{ wordBreak: "break-all" }}>{f.filename}</Anchor>
            <Group gap={4} wrap="nowrap">
              <Text size="xs" c="dimmed">{mb(f.size_bytes)}</Text>
              {draft && <CloseButton size="sm" aria-label={t("common.delete")} onClick={() => remove.mutate(f.id)} />}
            </Group>
          </Group>
        ))}
        {r.files_purged_at && <Text size="xs" c="dimmed">{t("onb.purged", { d: fmtDate(r.files_purged_at) })}</Text>}
        {!r.files_purged_at && r.files_deleted_on && r.files.length > 0 && <Text size="xs" c="dimmed">{t("onb.deletedOn", { d: fmtDate(r.files_deleted_on) })}</Text>}
        <Group gap="xs">
          {draft && (
            <FileButton onChange={(f) => f && add.mutate(f)} accept={ACCEPT}>
              {(props) => <Button size="xs" variant="light" leftSection={<IconUpload size={14} />} loading={add.isPending} {...props}>{t("onb.addFile")}</Button>}
            </FileButton>
          )}
          {draft && <Button size="xs" leftSection={<IconSend size={14} />} disabled={!r.files.length || !r.kinds.length} loading={send.isPending} onClick={() => send.mutate(undefined)}>{t("onb.send")}</Button>}
          {(draft || r.status === "sent") && <Button size="xs" variant="subtle" color="red" loading={cancel.isPending} onClick={() => { if (window.confirm(t("onb.cancelConfirm"))) cancel.mutate(undefined); }}>{t("onb.cancel")}</Button>}
        </Group>
      </Stack>
    </Paper>
  );
}
