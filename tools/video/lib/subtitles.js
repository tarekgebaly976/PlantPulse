// Arabic subtitles for an English video, timed on its own voice: node tools/video/lib/subtitles.js <video>
// Uses out/<video>/timeline.json and audio/durations.json (after render) and the Arabic sentences in videos/<video>/ar.js
// (same parts, same order). Writes out/<video>/<video>-ar.ass and out/<file>-ar-subtitles.mp4 (subtitles burned in).
// Needs a font with Arabic (e.g. fonts-noto-core: "Noto Sans Arabic"). Desktop app scenes get the subtitle at the top,
// because their step caption sits at the bottom.
"use strict";
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..");
const video = process.argv[2];
if (!video) { console.error("Usage: node tools/video/lib/subtitles.js <video>"); process.exit(2); }
const def = require(path.join(ROOT, "videos", video, "video.js"));
const ar = require(path.join(ROOT, "videos", video, "ar.js")).say;
const OUT = path.join(ROOT, "out", video);
const tl = JSON.parse(fs.readFileSync(path.join(OUT, "timeline.json"), "utf8"));
const dur = JSON.parse(fs.readFileSync(path.join(OUT, "audio", "durations.json"), "utf8"));
const top = new Set(def.scenes.filter((s) => s.layout === "app" && s.device === "desktop").map((s) => s.id));
const ts = (x) => `${Math.floor(x / 3600)}:${String(Math.floor(x / 60) % 60).padStart(2, "0")}:${(x % 60).toFixed(2).padStart(5, "0")}`;

const events = [];
for (const [scene, d] of Object.entries(dur)) {
  if (!ar[scene]) continue;
  if (ar[scene].length !== d.parts.length) throw new Error(`${scene}: ${ar[scene].length} Arabic lines for ${d.parts.length} voice parts`);
  d.parts.forEach((p, k) => {
    const v = tl.voice.find((x) => x.id === p.id);
    if (v) events.push(`Dialogue: 0,${ts(v.at)},${ts(v.at + p.seconds + 0.25)},AR,,0,0,0,,${top.has(scene) ? "{\\an8}" : ""}${ar[scene][k]}`);
  });
}
const ass = path.join(OUT, `${video}-ar.ass`);
fs.writeFileSync(ass, `[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: AR,Noto Sans Arabic,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H8C1A1208,-1,0,0,0,100,100,0,0,3,16,0,2,140,140,24,178

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
${events.join("\n")}
`);
const src = path.join(ROOT, "out", `${def.file}.mp4`), dst = path.join(ROOT, "out", `${def.file}-ar-subtitles.mp4`);
execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", src, "-vf", `ass=${ass}`, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
  "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst], { stdio: "inherit" });
console.log(`${events.length} subtitles -> ${dst}`);
