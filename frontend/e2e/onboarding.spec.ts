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

test("data onboarding: support is let in, uploads the prepared files, the administrator imports them in order", async ({ page, browser }) => {
  const n = Date.now() % 1000000;
  await login(page, "admin");
  await page.goto("/admin");
  await page.getByRole("tab", { name: "Data onboarding" }).click();
  await page.getByRole("button", { name: "New request" }).click();
  const dlg = page.getByRole("dialog");
  await dlg.getByLabel("What the files hold").click();
  await page.getByRole("option", { name: "Equipment list" }).click();
  await page.keyboard.press("Escape");
  await dlg.locator('input[type="file"]').setInputFiles(path.join(__dirname, "fixtures", "roster.xlsx"));
  await dlg.getByLabel("Note").fill(`E2E onboarding ${n}`);
  await dlg.getByRole("button", { name: "Send to PlantPulse" }).click();
  await expect(dlg).toBeHidden();
  const card = page.locator("[data-testid^=onb-DO-]").filter({ hasText: `E2E onboarding ${n}` });

  // Let support in: no e-mail here, so the one-time password is shown to the administrator.
  page.once("dialog", (d) => void d.accept());
  await card.getByRole("button", { name: /Let PlantPulse support in|Extend support access/ }).click();
  const password = (await page.getByTestId("support-password").textContent())?.trim() ?? "";
  expect(password).toMatch(/^\w{4}-\w{4}-\w{4}$/);
  await page.getByRole("button", { name: "Done" }).click();
  await expect(page.getByTestId("support-active")).toBeVisible();

  // Support: only this page; uploads the prepared files (out of order) and marks them ready.
  const ctx = await browser.newContext();
  const sup = await ctx.newPage();
  await sup.goto("/login");
  await sup.getByLabel(/email/i).fill("sales@plantpulse-cmms.com");
  await sup.locator('input[name="password"]').fill(password);
  await sup.getByRole("button", { name: /sign in/i }).click();
  await expect(sup).toHaveURL(/\/onboarding$/);
  const scard = sup.locator("[data-testid^=onb-DO-]").filter({ hasText: `E2E onboarding ${n}` });
  await expect(scard).toBeVisible();
  const csv = (rows: string[]) => Buffer.from(rows.join("\n") + "\n");
  const files = scard.locator('input[type="file"]');
  await files.setInputFiles({ name: "pm_plans_import_template.csv", mimeType: "text/csv",
    buffer: csv(["asset_code,frequency,task,trade", `E2E${n}-VP,monthly,Check seal water,Mechanical`]) });
  await expect(scard.getByTestId("onb-templates")).toContainText("pm_plans_import_template.csv");
  await files.setInputFiles({ name: "assets_import_template.csv", mimeType: "text/csv",
    buffer: csv(["code,name,department_code,parent_code,level", `E2E${n},E2E line,PM,,production_line`, `E2E${n}-VP,E2E vacuum pump,PM,E2E${n},unit`]) });
  await expect(scard.getByTestId("onb-templates")).toContainText("assets_import_template.csv");
  await expect(scard.getByTestId("onb-templates")).toContainText("Waits for: Equipment list");
  await scard.getByRole("button", { name: "Ready for review" }).click();
  await expect(scard).toContainText("Ready for review");
  await ctx.close();

  // The administrator imports everything in order; the request closes.
  await page.reload();
  await page.getByRole("tab", { name: "Data onboarding" }).click();
  const tpl = card.getByTestId("onb-templates");
  await tpl.getByRole("button", { name: "Preview" }).first().click();
  await expect(tpl).toContainText("2 row(s) · 2 correct · 0 with errors");
  await tpl.getByRole("button", { name: "Import all, in order" }).click();
  await expect(card).toContainText("Imported", { timeout: 15000 });
  await expect(tpl.getByText(/^Imported: /)).toHaveCount(2);
});
