import path from "node:path";
import { expect, test } from "@playwright/test";
import { login } from "./helpers";

test("data onboarding: the administrator sends raw data files to PlantPulse", async ({ page }) => {
  await login(page, "admin");
  await page.goto("/admin");
  await page.getByRole("tab", { name: "Data onboarding" }).click();
  await page.getByRole("button", { name: "New request" }).click();
  const dlg = page.getByRole("dialog");
  await dlg.getByLabel("What the files hold").click();
  await page.getByRole("option", { name: "Equipment list" }).click();
  await page.getByRole("option", { name: "Preventive maintenance (PM)" }).click();
  await page.keyboard.press("Escape");
  await dlg.locator('input[type="file"]').setInputFiles([path.join(__dirname, "fixtures", "failure_codes.xlsx"), path.join(__dirname, "fixtures", "roster.xlsx")]);
  await dlg.getByLabel("Note").fill("Sheet 1: equipment, sheet 2: PM tasks");
  await dlg.getByRole("button", { name: "Send to PlantPulse" }).click();
  await expect(dlg).toBeHidden();
  const card = page.locator(".mantine-Paper-root").filter({ hasText: "Sheet 1: equipment" }).first();
  await expect(card).toContainText("Sent");
  await expect(card).toContainText("roster.xlsx");
  await expect(card.getByRole("button", { name: "Add file" })).toHaveCount(0); // sent: no more files
  page.once("dialog", (d) => void d.accept());
  await card.getByRole("button", { name: "Cancel request" }).click();
  await expect(card).toContainText("Cancelled");
  await expect(card).toContainText("Files are deleted on");
});
