import type { TFunction } from "i18next";

/** A work order title in the app's language when the system wrote it ("Lubrication route LUB-MON"); a title a user
 * wrote is shown as written. */
export function woTitle(title: string, t: TFunction): string {
  const m = /^Lubrication route (.+)$/s.exec(title);
  return m ? t("wo.lubeRouteTitle", { code: m[1] }) : title;
}
