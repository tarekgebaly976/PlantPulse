"use client";

import { Text } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { Onboarding } from "@/components/Onboarding";
import { PageHeader } from "@/components/ui";
import { useSession } from "@/lib/session";

/** Data onboarding: the plant's administrators (also under Administration) and PlantPulse support while let in. */
export default function OnboardingPage() {
  const { t } = useTranslation();
  const { can } = useSession();
  if (!can("plant.admin") && !can("onboarding.support")) return <Text c="dimmed" p="xl">{t("app.noAccess")}</Text>;
  return (
    <>
      <PageHeader title={t("onb.tab")} />
      <Onboarding />
    </>
  );
}
