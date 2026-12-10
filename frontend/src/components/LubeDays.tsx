"use client";

import { Alert, Button, Checkbox, Group, Stack, Table, Text } from "@mantine/core";
import { Modal } from "@/components/Modal";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { post, put } from "@/lib/api";
import { fmtNum, useMut, useQ } from "@/lib/hooks";

interface DaysOut { days: number[]; configured: boolean }
interface SpreadOut {
  points_rescheduled: number; points_moved_to_lube_days: number; points_skipped_in_progress: number; work_orders_cancelled: number;
  points_due_next_7_days: number; lube_days: number[]; points_per_weekday: Record<string, number>; applied: boolean;
}

// ISO weekday numbers, in the order of the plant's week: Sunday first.
const ORDER = [7, 1, 2, 3, 4, 5, 6];

/** Lubrication days of the plant (which weekdays lubrication work may fall on) and the spread of the due dates over them. */
export function LubeDays({ opened, onClose }: { opened: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  return (
    <Modal opened={opened} onClose={onClose} title={t("lubeDays.title")} size="lg">
      <Body />
    </Modal>
  );
}

// Mounted only while the dialog is open, so the choice and the preview start fresh each time.
function Body() {
  const { t, i18n } = useTranslation();
  const q = useQ<DaysOut>("/lubrication/days");
  const [draft, setDraft] = useState<number[] | null>(null);
  const [res, setRes] = useState<SpreadOut | null>(null);
  const days = draft ?? q.data?.days ?? [];
  const name = (iso: number) => new Intl.DateTimeFormat(i18n.language, { weekday: "long", timeZone: "UTC" }).format(new Date(Date.UTC(2024, 0, iso))); // 2024-01-01 is a Monday
  const save = useMut(() => put<DaysOut>("/lubrication/days", { days }), { onDone: () => { setRes(null); setDraft(null); } });
  const spread = useMut((apply: boolean) => post<SpreadOut>("/lubrication/spread", { apply }), { success: false, onDone: (r) => setRes(r) });
  const changed = !q.data?.configured || [...days].sort().join() !== [...(q.data?.days ?? [])].sort().join();
  const toggle = (d: number) => { setDraft(days.includes(d) ? days.filter((x) => x !== d) : [...days, d]); setRes(null); };
  return (
    <>
      <Stack data-testid="lube-days">
        <Text size="sm" c="dimmed">{t("lubeDays.hint")}</Text>
        <Group gap="md">
          {ORDER.map((d) => <Checkbox key={d} label={name(d)} checked={days.includes(d)} onChange={() => toggle(d)} data-testid={`lube-day-${d}`} />)}
        </Group>
        <Group>
          <Button disabled={days.length === 0 || !changed} loading={save.isPending} onClick={() => save.mutate(undefined)}>{t("lubeDays.save")}</Button>
          {!q.data?.configured && <Text size="xs" c="dimmed">{t("lubeDays.notSet")}</Text>}
        </Group>
        <Text fw={600} mt="sm">{t("lubeDays.spreadTitle")}</Text>
        <Text size="sm" c="dimmed">{t("lubeDays.spreadHint")}</Text>
        <Group>
          <Button variant="light" disabled={changed} loading={spread.isPending && spread.variables === false} onClick={() => spread.mutate(false)}>{t("lubeDays.preview")}</Button>
          {changed && <Text size="xs" c="dimmed">{t("lubeDays.saveFirst")}</Text>}
        </Group>
        {res && (
          <Stack gap="xs" data-testid="lube-spread-result">
            <Table withTableBorder fz="sm">
              <Table.Thead><Table.Tr><Table.Th>{t("lubeDays.weekday")}</Table.Th><Table.Th ta="end">{t("lubeDays.points")}</Table.Th></Table.Tr></Table.Thead>
              <Table.Tbody>
                {ORDER.map((d) => (
                  <Table.Tr key={d} c={res.lube_days.includes(d) ? undefined : "dimmed"}>
                    <Table.Td>{name(d)}</Table.Td><Table.Td ta="end">{fmtNum(res.points_per_weekday[String(d)] ?? 0, 0)}</Table.Td>
                  </Table.Tr>))}
              </Table.Tbody>
            </Table>
            <Text size="sm">{t("lubeDays.rescheduled", { n: res.points_rescheduled })} · {t("lubeDays.moved", { n: res.points_moved_to_lube_days })}</Text>
            {res.points_skipped_in_progress > 0 && <Text size="sm">{t("lubeDays.inProgress", { n: res.points_skipped_in_progress })}</Text>}
            {res.work_orders_cancelled > 0 && <Text size="sm">{t("lubeDays.cancelled", { n: res.work_orders_cancelled })}</Text>}
            {res.applied
              ? <Alert color="teal">{t("lubeDays.applied")}</Alert>
              : res.points_rescheduled + res.points_moved_to_lube_days === 0
              ? <Text size="sm" c="dimmed">{t("lubeDays.nothing")}</Text>
              : <Group>
                  <Button color="orange" loading={spread.isPending && spread.variables === true} onClick={() => spread.mutate(true)}>{t("lubeDays.apply")}</Button>
                  <Text size="xs" c="dimmed">{t("lubeDays.applyNote")}</Text>
                </Group>}
          </Stack>
        )}
      </Stack>
    </>
  );
}
