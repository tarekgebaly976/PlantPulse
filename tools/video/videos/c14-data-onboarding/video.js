// Cartoon 14 – data onboarding (anim "story").
// Facts as in video 33: the plant's administrator sends its raw data in any shape (Excel, CSV, PDF, photos) from
// Administration › Data onboarding with a note; PlantPulse gets an e-mail with the request number and file names, never
// the files; the administrator lets PlantPulse support in for 14 days (extend or end any time; a one-time password where
// there is no e-mail); support sees only that page, uploads the prepared import files and presses Ready for review, never
// imports; the plant previews each file with the same checks as the import pages and imports them in order (equipment
// first, a file waits for the ones it needs); access ends by itself; files deleted 30 days after closing.
"use strict";

const story = (id, chapter, says, captions, spec) => ({ id, layout: "anim", anim: "story", chapter, says, captions, ...spec });
const G = "#0F766E", R = "#DC2626", A = "#D97706", B = "#2563EB";

module.exports = {
  id: "c14-data-onboarding",
  file: "34-cartoon-data-onboarding",
  intro: "Cartoon · Data onboarding",
  title: "PlantPulse cartoon – getting the plant's data in",
  covers: "Cartoon: the plant's data in any shape sent from Data onboarding with a note, an e-mail to PlantPulse without the files, PlantPulse support let in for 14 days and seeing only that page, prepared import files in import order with the PM plan waiting for the equipment, Ready for review, Preview with the app's own checks, Import all in order, access ending by itself and files deleted after 30 days",
  keyframes: [["01-send", 0.6], ["02-letin", 0.6], ["03-prepare", 0.7], ["04-import", 0.8]],
  scenes: [
    story("01-send", "1 · Send the data", [
      "Starting a new system means getting the plant's data in: the equipment list, the PM sheets, spare parts and years of history, each in its own shape.",
      "The plant's administrator sends it all from Data onboarding: Excel, CSV, PDF, even photos of tables, with a short note.",
      "PlantPulse gets an e-mail with the request number and the file names. Never the files themselves.",
    ], ["Every file in its own shape", "Data onboarding: send it as it is", "An e-mail – never the files"], {
      cam: [3270, 540, 1.1],
      cast: { mgr: { role: "manager", x: 3930, flip: true }, eng: { role: "engineer", x: 2630, item: "tablet" } },
      beats: [
        { p: 0, at: 0.3, icon: "paper", x: 2500, y: 300, label: "Equipment.xlsx", until: 1 },
        { p: 0, at: 1.2, icon: "paper", x: 2700, y: 260, label: "PM sheets.pdf", until: 1 },
        { p: 0, at: 2.1, icon: "paper", x: 2900, y: 300, label: "Photo of a table", until: 1 },
        { p: 0, at: 3.2, say: "eng", lines: ["Where do I start?"], color: A },
        { p: 1, at: 0.2, on: "big", card: { title: "Data onboarding · New request", items: [{ row: ["Holds", "Equipment list · PM"] }, { row: ["Files", "3 files · any shape", G] }, { row: ["Note", "Sheet 2 = PM tasks"] }, { btn: ["Send to PlantPulse", G] }], stagger: 0.7 } },
        { p: 1, at: 3.0, say: "mgr", lines: ["Just as they are!"], color: G },
        { p: 2, at: 0.2, on: "big", card: { title: "DO-0001 · Sent", tag: "E-mail", items: [{ li: "Request number and file names", color: B }, { li: "The files stay in your PlantPulse", color: G }], stagger: 0.8 } },
      ],
    }),
    story("02-letin", "2 · Let support in", [
      "Then the administrator lets PlantPulse support in, for fourteen days.",
      "Support sees one page only: Data onboarding. No equipment, no work orders, no users. Where the system sends no e-mail, a one-time password is shown once, to pass on.",
      "The access can be extended or ended at any time, and it ends by itself.",
    ], ["PlantPulse support – 14 days", "One page only", "Ends by itself"], {
      cam: [2150, 640, 1.2],
      cast: { eng: { role: "engineer", x: 2580, item: "tablet", flip: true }, sup: { role: "supervisor", x: 1600, item: "phone" } },
      beats: [
        { p: 0, at: 0.3, on: "tv", card: { title: "Let PlantPulse support in", items: [{ row: ["Account", "sales@plantpulse-cmms.com"] }, { row: ["For", "14 days", A] }, { btn: ["Let support in", A] }], stagger: 0.8 } },
        { p: 0, at: 2.4, say: "eng", lines: ["14 days – that's enough"] },
        { p: 1, at: 0.2, on: "tv", card: { title: "PlantPulse support sees", items: [{ li: "Data onboarding", color: G }, { li: "Equipment", color: R, tick: false }, { li: "Work orders", color: R, tick: false }, { li: "Users", color: R, tick: false }], stagger: 0.7 } },
        { p: 2, at: 0.2, on: "tv", card: { title: "Support access", items: [{ badge: ["Until 14 Dec", A] }, { row: ["Extend", "14 more days"] }, { row: ["End access now", "any time", R] }], stagger: 0.8 } },
        { p: 2, at: 2.6, say: "sup", lines: ["We stay in control ✓"], color: G },
      ],
    }),
    story("03-prepare", "3 · Prepared for you", [
      "Support downloads the plant's files and prepares them as PlantPulse import files, with codes in place of people's and customers' names.",
      "The files line up in import order. The PM plan waits for the equipment list, because it needs those machines.",
      "Then Ready for review. The plant's administrators get a notification and an e-mail. Support never imports.",
    ], ["Prepared as import files", "In order: PM waits for equipment", "Ready for review"], {
      cam: [3270, 540, 1.1],
      cast: { eng: { role: "engineer", x: 2630, item: "tablet" }, mgr: { role: "manager", x: 3930, flip: true } },
      beats: [
        { p: 0, at: 0.3, icon: "paper", x: 2500, y: 300, to: [2900, 340], dur: 1.4, label: "raw", until: 1 },
        { p: 0, at: 1.8, icon: "box", x: 2900, y: 340, label: "templates", until: 1 },
        { p: 1, at: 0.2, on: "big", card: { title: "Prepared import files", items: [{ row: ["1 · Equipment list", "assets_import_template", G] }, { row: ["2 · PM plans", "Waits for: Equipment", A] }], stagger: 0.9 } },
        { p: 2, at: 0.2, on: "big", card: { title: "DO-0001", tag: "Ready for review", items: [{ li: "Notification to the administrators", color: B }, { li: "E-mail too", color: B }, { li: "Support cannot import", color: R, tick: false }], stagger: 0.8 } },
        { p: 2, at: 2.8, say: "mgr", lines: ["Our turn now"], color: G },
      ],
    }),
    story("04-import", "4 · Imported by you", [
      "The administrator checks each file with Preview: the same checks as the import pages. Two rows, both correct.",
      "Import all, in order. Equipment first, then the PM plan. Nothing enters the system unless the plant imports it.",
      "Done. Support access ends by itself, and the files are deleted thirty days later.",
    ], ["Preview – the app's own checks", "Import all, in order", "Access ends – files deleted after 30 days"], {
      cam: [3270, 540, 1.1],
      cast: { mgr: { role: "manager", x: 3930, flip: true }, eng: { role: "engineer", x: 2630, item: "tablet" } },
      beats: [
        { p: 0, at: 0.3, on: "big", card: { title: "Preview · Equipment list", items: [{ row: ["Rows", "2"] }, { row: ["Correct", "2", G] }, { row: ["With errors", "0", G] }], stagger: 0.7 } },
        { p: 1, at: 0.2, on: "big", card: { title: "Import all, in order", items: [{ li: "1 · Equipment list – imported" }, { li: "2 · PM plans – imported", p: 1, at: 1.6 }], stagger: 0.9 } },
        { p: 1, at: 3.2, say: "eng", lines: ["Our data – checked by us ✓"], color: G },
        { p: 2, at: 0.2, on: "big", card: { title: "DO-0001 · Imported", items: [{ badge: ["Support access ended", G] }, { row: ["Files deleted", "in 30 days", B] }], stagger: 0.8 } },
        { p: 2, at: 2.2, pose: "mgr", wave: 1 },
      ],
    }),
  ],
};
