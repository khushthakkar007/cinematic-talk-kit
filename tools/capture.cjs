// Frame review and presenter thumbnails. Needs Node and Playwright (npm i -D playwright && npx playwright install chromium).
// Start the server first (setup.bat / setup.sh, or: python native/server.py --engine none --open none).
//
//   node tools/capture.cjs                     -> talk/thumbs/NN.jpg + thumbs.json (the presenter view's slide pictures)
//   node tools/capture.cjs --review out/       -> every step at 3 moments of its entrance (0.25, 0.6, 1) for frame-by-frame review
//   node tools/capture.cjs --step "Bars" --at 0.1,0.3,0.5,1 --review out/   -> one step, chosen moments
//   --port 8080  --size 1920x1080
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const KIT = path.resolve(__dirname, "..");
(async () => {
  const port = arg("--port", "8080"), [w, h] = arg("--size", "1280x720").split("x").map(Number), review = arg("--review", null);
  const only = arg("--step", null), at = (arg("--at", review ? "0.25,0.6,1" : "1")).split(",").map(Number);
  const out = review ? path.resolve(review) : path.join(KIT, "talk", "thumbs"); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ["--autoplay-policy=no-user-gesture-required", "--ignore-gpu-blocklist"] });
  const p = await b.newPage({ viewport: { width: w, height: h } });
  const errors = []; p.on("pageerror", (e) => errors.push(e.message)); p.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await p.goto(`http://localhost:${port}/show/?capture=1`);
  await p.waitForFunction(() => window.__show && window.__show.ready, null, { timeout: 60000 });
  const steps = await p.evaluate(() => window.__show.steps), map = {};
  for (let i = 0; i < steps.length; i++) {
    if (only && steps[i] !== only) continue;
    for (const t of at) {
      await p.evaluate(([i, t]) => window.__show.seek(i, t), [i, t]); await p.waitForTimeout(220);
      const file = review ? `${String(i + 1).padStart(2, "0")}-${steps[i].replace(/[^\w]+/g, "_")}@${t}.jpg` : `${String(i + 1).padStart(2, "0")}.jpg`;
      await p.screenshot({ path: path.join(out, file), quality: review ? 82 : 70 });
      if (!review) map[steps[i]] = `../talk/thumbs/${file}`;
    }
  }
  if (!review) fs.writeFileSync(path.join(out, "thumbs.json"), JSON.stringify(map, null, 1));
  console.log(`${steps.length} steps · saved to ${path.relative(KIT, out) || out}`);
  console.log(errors.length ? "page errors:\n  " + errors.join("\n  ") : "no page errors");
  await b.close();
})();
