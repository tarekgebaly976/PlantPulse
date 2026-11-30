// Video 33 – Data onboarding: the plant sends its raw data, lets PlantPulse support in for 14 days, support uploads the
// prepared import files, and the plant previews and imports them in order.
"use strict";
const { title, applySays } = require("../_common");

const SUPPORT = "sales@plantpulse-cmms.com";
const csv = (name, rows) => ({ name, mimeType: "text/csv", buffer: Buffer.from(rows.join("\n") + "\n") });
// The plant's own file (any shape) and the two prepared import files (the names the PlantPulse templates write).
const RAW = csv("PM1 equipment and PM sheets.csv", ["Equipment,Description,Area,Task,Every", "VP-7,Vacuum pump 7,Press section,Check seal water,month"]);
const ASSETS = csv("assets_import_template.csv", ["code,name,department_code,parent_code,level,criticality",
  "PM1-PRESS-VP7,Vacuum pump 7,PM,PM1-PRESS,assembly,B", "PM1-PRESS-VP8,Vacuum pump 8,PM,PM1-PRESS,assembly,B"]);
const PM = csv("pm_plans_import_template.csv", ["asset_code,frequency,task,trade,duration_min", "PM1-PRESS-VP7,monthly,Check seal water and vibration,Mechanical,20"]);
const NOTE = "Equipment list and PM sheets of the press section";
let supportPassword = null; // made in scene 04, used to sign in as support in scene 05

const card = (p) => p.locator("[data-testid^=onb-DO-]").filter({ hasText: NOTE }).first();

module.exports = {
  id: "onboarding",
  file: "33-data-onboarding",
  intro: "Data onboarding",
  title: "PlantPulse – Data onboarding",
  covers: "Data onboarding: the plant's administrator sends its raw data in any shape, lets PlantPulse support in for 14 days (with a one-time password where there is no e-mail), support sees only that page and uploads the prepared import files in the PlantPulse template names, the files wait for the ones they need, Preview with the app's own import checks, Import all in order, and support access ending by itself",
  keyframes: [["03-send", 0.6], ["05-support", 0.6], ["06-import", 0.8]],
  scenes: [
    title("01-title", "Data onboarding", "Your plant's data into PlantPulse – prepared for you, imported by you", ""),
    {
      id: "02-how", layout: "cards", chapter: "How it works", title: "Three people, one request",
      cards: [
        { t: "Any shape", d: "Excel, CSV, PDF or photos of tables – sent from Administration › Data onboarding" },
        { t: "Support let in", d: "The administrator lets PlantPulse support in for 14 days; it sees only this page" },
        { t: "Prepared files", d: "Support uploads the import files in the PlantPulse template names" },
        { t: "Preview", d: "The same checks as the import pages, before anything is saved" },
        { t: "In order", d: "Equipment first; a file waits for the ones it needs" },
        { t: "Nothing without you", d: "Only the plant imports; access ends by itself, files deleted after 30 days" },
      ],
    },
    {
      id: "03-send", layout: "app", device: "desktop", chapter: "Data onboarding", step: "1 · Send the data",
      async capture(cap) {
        const s = await cap.login("admin");
        const p = s.page;
        await s.goto("/admin");
        await s.click(p.getByRole("tab", { name: "Data onboarding" }), "Administration › Data onboarding");
        await s.click(p.getByRole("button", { name: "New request" }), "New request", { wait: 900 });
        const d = p.getByRole("dialog");
        await s.quiet(async () => {
          await d.getByLabel("What the files hold").click();
          await p.getByRole("option", { name: "Equipment list" }).click();
          await p.getByRole("option", { name: "Preventive maintenance (PM)" }).click();
          await p.keyboard.press("Escape");
          await d.locator('input[type="file"]').setInputFiles(RAW);
        });
        await s.view("What the files hold, and the files in any shape", { focus: d, zoom: 1.2 });
        await s.type(d.getByLabel("Note"), NOTE, "A note that helps");
        await s.click(d.getByRole("button", { name: "Send to PlantPulse" }), "Sent: PlantPulse is told by e-mail", { wait: 1500 });
      },
    },
    {
      id: "04-letin", layout: "app", device: "desktop", chapter: "Data onboarding", step: "2 · Let support in",
      async capture(cap) {
        const s = await cap.login("admin");
        const p = s.page;
        await s.goto("/admin");
        await s.quiet(async () => {
          await p.getByRole("tab", { name: "Data onboarding" }).click();
          await p.addStyleTag({ content: "[data-testid=support-password]{filter:blur(7px)}" }); // never show a password in a film
          p.once("dialog", (x) => void x.accept());
        });
        await s.click(card(p).getByRole("button", { name: /Let PlantPulse support in/ }), "Let PlantPulse support in – 14 days", { wait: 1500 });
        await s.quiet(async () => { supportPassword = (await p.getByTestId("support-password").textContent()).trim(); });
        await s.view("No e-mail here: a one-time password, shown once", { focus: p.getByRole("dialog"), zoom: 1.3 });
        await s.click(p.getByRole("button", { name: "Done" }), "Until when support can open the plant", { wait: 900 });
        await s.view("Extend or end the access at any time", { focus: p.getByTestId("support-active"), zoom: 1.4 });
      },
    },
    {
      id: "05-support", layout: "app", device: "desktop", chapter: "Data onboarding", step: "3 · PlantPulse support",
      async capture(cap) {
        const s = await cap.login("", "desktop", { email: SUPPORT, password: supportPassword, landing: /\/onboarding$/ });
        const p = s.page;
        await s.settle(1200);
        await s.view("Support sees only Data onboarding", { weight: 1.2 });
        const input = card(p).getByTestId("onb-templates").locator('input[type="file"]');
        await s.quiet(async () => { await input.setInputFiles(PM); await p.waitForTimeout(1200); await input.setInputFiles(ASSETS); await p.waitForTimeout(1200); });
        await s.view("Prepared files, in import order: PM waits for the equipment", { focus: card(p).getByTestId("onb-templates"), zoom: 1.2, weight: 1.2 });
        await s.click(card(p).getByRole("button", { name: "Ready for review" }), "Ready for review: the plant is told", { wait: 1500 });
      },
    },
    {
      id: "06-import", layout: "app", device: "desktop", chapter: "Data onboarding", step: "4 · Preview and import",
      async capture(cap) {
        const s = await cap.login("admin");
        const p = s.page;
        await s.goto("/admin");
        await s.quiet(async () => { await p.getByRole("tab", { name: "Data onboarding" }).click(); });
        const t = card(p).getByTestId("onb-templates");
        await s.click(t.getByRole("button", { name: "Preview" }).first(), "Preview: the same checks as the import pages", { wait: 1500 });
        await s.click(t.getByRole("button", { name: "Import all, in order" }), "Import all, in order", { wait: 2500 });
        await s.view("Imported – support access ends, files deleted after 30 days", { focus: card(p), zoom: 1.1, weight: 1.2 });
        await s.goto("/assets");
        await s.type(p.getByPlaceholder(/Code, name/), "PM1-PRESS-VP", "The new equipment is in the plant", { after: async () => { await p.waitForTimeout(1200); } });
      },
    },
    title("07-end", "Data onboarding", "Prepared for you – imported only by you", ""),
  ],
};

applySays(module.exports, {
  "03-send": ["The plant's administrator opens Data onboarding under Administration.",
    "And starts a new request.",
    "Choose what the files hold, and add the files in any shape: an Excel sheet, a CSV, a PDF, or a photo of a table.",
    "A short note helps: which sheet holds what, and what to leave out.",
    "Send to PlantPulse. PlantPulse gets an e-mail with the request number and the file names. Never the files themselves."],
  "04-letin": ["Next, the administrator lets PlantPulse support in, for fourteen days.",
    "This test system sends no e-mail, so a one-time password is shown once, to pass on. Where e-mail works, support gets a link instead.",
    "A yellow bar shows until when support can open the plant.",
    "The administrator can extend it, or end it at any time."],
  "05-support": ["PlantPulse support signs in and sees one page only: Data onboarding. No equipment, no work orders, no users.",
    "Support downloads the plant's files, prepares them, and uploads the import files. They line up in import order: the PM plan waits for the equipment list.",
    "Ready for review. The plant's administrators get a notification and an e-mail. Support never imports."],
  "06-import": ["The administrator checks each file with Preview, the same checks as the import pages. Two rows, both correct.",
    "Import all, in order. Equipment first, then the PM plan.",
    "Imported. With nothing left open, support access ends by itself, and the files are deleted thirty days later.",
    "And the new equipment is in the plant, ready for work."],
}, {
  "02-how": { lead: "Data onboarding: getting the plant's data in, the easy way.", says: [
    "Send the data in any shape, from Administration, Data onboarding.",
    "Let PlantPulse support in for fourteen days. It sees only this page.",
    "Support uploads the prepared import files.",
    "Preview each one with the same checks as the import pages.",
    "Import in order: equipment first, then everything that needs it.",
    "And nothing enters the system unless the plant imports it."] },
});
module.exports.scenes.find((x) => x.id === "01-title").narration =
  "Data onboarding. Getting your plant's data into PlantPulse: prepared for you, imported only by you.";
module.exports.scenes.find((x) => x.id === "07-end").narration =
  "That is data onboarding. Your data, prepared by PlantPulse, checked and imported by you.";
