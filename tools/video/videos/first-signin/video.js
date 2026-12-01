// Video 35 – First sign-in: the Google Play app, the company code typed once, signing in with the welcome e-mail,
// changing the first password, the same on a computer, the administrator's first checks, and changing the company.
// The company code page is the website's own page (site/public/app.html), run locally; its lookup is answered in the
// filming browser with the local demo, so no real company, code or address appears.
"use strict";
const { title, applySays } = require("../_common");
const { BASE } = require("../../lib/capture");

const SITE = process.env.VIDEO_SITE_URL || "http://localhost:8090";  // python3 site/server.py with SITE_PORT=8090
const ADMIN = "admin@demo.example.com";
// The code page asks the website which address a code opens; here every code opens the local demo.
// Arabic film: the sign-in page is switched to Arabic with its own language button (not filmed).
const arabic = async (cap, p) => { if (cap.lang === "ar") { await p.locator('button:has-text("العربية")').click(); await p.waitForTimeout(600); } };
const langRow = (p) => p.locator('button:has-text("বাংলা")').locator("..");
const route = async (page) => {
  await page.route("**/api/company?**", (r) => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ url: `${BASE}/login` }) }));
};

module.exports = {
  id: "first-signin",
  file: "35-first-sign-in",
  intro: "First sign-in",
  title: "PlantPulse – First sign-in",
  covers: "First sign-in: the Google Play app, the company code typed once (from the welcome e-mail), signing in with the e-mail and first password, changing the password straight away, the same on a computer with the language at the bottom of the sign-in page, the administrator's first checks (plant settings, users one by one or from Excel), and changing the company code in the app",
  keyframes: [["03-code", 0.5], ["04-signin", 0.8], ["07-admin", 0.5]],
  scenes: [
    title("01-title", "First sign-in", "Your company's PlantPulse on your phone and computer – in two minutes", ""),
    {
      id: "02-app", layout: "cards", chapter: "Before you start", title: "Three things from your welcome e-mail",
      cards: [
        { t: "Google Play", d: "Install “PlantPulse CMMS – Maintenance” on your Android phone" },
        { t: "Company code", d: "In your welcome e-mail – typed once, the first time the app opens" },
        { t: "E-mail and password", d: "Your sign-in – change the first password straight away" },
      ],
    },
    {
      id: "03-code", layout: "app", device: "phone", chapter: "On the phone", step: "1 · Company code",
      async capture(cap) {
        const s = await cap.anon(`${SITE}/app?change=1${cap.lang === "ar" ? "&lang=ar" : ""}`, "phone", { app: true, route });
        const p = s.page;
        await s.view("The first time the app opens: your company code", { focus: p.locator("#card"), zoom: 1.1 });
        await s.type(p.locator("#code"), "demo", "Type the code from your welcome e-mail");
        await s.click(p.locator("#go"), "Continue – your company's PlantPulse opens", { wait: 2500, after: async () => { await p.waitForURL(/\/login/); await s.settle(1500); await arabic(cap, p); } });
        cap.keep = s;
      },
    },
    {
      id: "04-signin", layout: "app", device: "phone", chapter: "On the phone", step: "2 · Sign in",
      async capture(cap) {
        const s = cap.keep;
        const p = s.page;
        await s.type(p.locator('input[type="email"]'), ADMIN, "The e-mail from your welcome e-mail");
        await s.type(p.locator('input[name="password"]'), cap.password, "The first password");
        await s.click(p.locator('button[type="submit"]'), "Signed in: your plant's Home", { wait: 2500, after: async () => {
          await p.waitForURL(/\/$/);
          if (cap.lang === "ar") {  // the account's own language follows the film, as cap.login does
            const csrf = (await s.ctx.cookies()).find((c) => c.name === "cmms_csrf")?.value ?? "";
            await p.request.post(`${BASE}/api/v1/auth/locale`, { data: { locale: "ar" }, headers: { "X-CSRF-Token": csrf } });
            await p.reload();
          }
          await s.settle(1500);
        } });
      },
    },
    {
      id: "05-password", layout: "app", device: "phone", chapter: "On the phone", step: "3 · Your own password",
      async capture(cap) {
        const s = cap.keep;
        const p = s.page;
        await s.click(p.getByTestId("account-menu"), "Profile menu");
        await s.click(p.getByRole("menuitem", { name: "Change password" }), "Change password", { wait: 1000 });
        await s.view("Current password, new password, repeat – then Save", { focus: p.getByRole("dialog"), zoom: 1.1 });
        cap.keep = null;  // closed after this scene; the password is not changed in the film
      },
    },
    {
      id: "06-computer", layout: "app", device: "desktop", chapter: "On a computer", step: "Same sign-in",
      async capture(cap) {
        const s = await cap.anon("/login", "desktop");
        const p = s.page;
        await s.quiet(async () => { await arabic(cap, p); });
        await s.view("Your company's address, from the welcome e-mail");
        await s.view("Arabic, English or Bengali – one tap", { focus: langRow(p), zoom: 1.6 });
      },
    },
    {
      id: "07-admin", layout: "app", device: "desktop", chapter: "For the administrator", step: "First checks",
      async capture(cap) {
        const s = await cap.login("admin");
        const p = s.page;
        await s.goto("/admin");
        await s.click(p.getByRole("tab", { name: "Plant settings" }), "Plant settings: name, time zone, currency", { wait: 1200 });
        await s.click(p.getByRole("tab", { name: "Users", exact: true }), "Users: your team, one by one", { wait: 1200 });
        await s.view("… or all at once from the Excel template", { focus: p.getByRole("button", { name: "Import users (Excel)" }), zoom: 1.5 });
      },
    },
    {
      id: "08-change", layout: "app", device: "phone", chapter: "More than one company", step: "Change the company code",
      async capture(cap) {
        const s = await cap.anon("/login", "phone", { app: true });
        const p = s.page;
        await s.quiet(async () => { await arabic(cap, p); });
        await s.view("In the app: Change the company code", { focus: p.getByTestId("change-company"), zoom: 1.4 });
      },
    },
    title("09-end", "First sign-in", "Questions? Just reply to your welcome e-mail", ""),
  ],
};

applySays(module.exports, {
  "03-code": ["The first time the app opens, it asks for your company code.",
    "Type the code from your welcome e-mail. Only once.",
    "Tap Continue, and your company's PlantPulse opens. From then on, the app goes there straight away."],
  "04-signin": ["Sign in with the e-mail address from the welcome e-mail.",
    "And the first password.",
    "You are in: your plant's Home, with today's work."],
  "05-password": ["First thing: your own password. Open the profile menu.",
    "Change password.",
    "Type the current password, then your new one twice, and save."],
  "06-computer": ["On a computer, open your company's address from the welcome e-mail, and sign in the same way.",
    "Arabic, English or Bengali: one tap at the bottom of the sign-in page."],
  "07-admin": ["Administrators: under Administration, check the plant settings: the name, the time zone and the currency.",
    "Then add your team under Users, one by one.",
    "Or everyone at once, from the Excel template."],
  "08-change": ["Working with more than one company? In the app, tap Change the company code on the sign-in page."],
}, {
  "02-app": { lead: "Start on an Android phone, with your welcome e-mail at hand.", says: [
    "From Google Play, install PlantPulse CMMS, Maintenance.",
    "Your company code is in the welcome e-mail. You type it once.",
    "Then sign in with your e-mail and the first password, and change it straight away."] },
});
module.exports.scenes.find((x) => x.id === "01-title").narration =
  "First sign-in to PlantPulse. Your company's system on your phone and your computer, in two minutes.";
module.exports.scenes.find((x) => x.id === "09-end").narration =
  "That is all. Any question? Just reply to your welcome e-mail.";
