// Look at the site in a real browser: pictures at two sizes, the search, and axe-core.
//   node site_look.mjs http://127.0.0.1:8765/ OUTDIR
import { chromium } from "playwright";
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const [url, out] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const axeSource = readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
const report = [];
const browser = await chromium.launch();

for (const [name, viewport] of [["phone", { width: 390, height: 844 }], ["desktop", { width: 1280, height: 900 }]]) {
  const page = await browser.newPage({ viewport });
  const outside = [];
  page.on("request", (r) => { if (!r.url().startsWith(url) && !r.url().startsWith("data:")) outside.push(r.url()); });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto(url, { waitUntil: "load" });
  await page.screenshot({ path: `${out}/${name}-top.png` });
  await page.screenshot({ path: `${out}/${name}-full.png`, fullPage: true });
  await page.fill("#q", "pg_dump");
  await page.waitForTimeout(500);
  await page.screenshot({ path: `${out}/${name}-search-pg_dump.png` });
  const visible = await page.evaluate(() => {
    const rows = [...document.querySelectorAll("[data-search], tr, li, article")];
    return rows.filter((r) => r.offsetParent !== null && /pg_dump/.test(r.textContent)).length;
  });
  // A whole line, typed and sent with Enter: the answer must be the one of the command line tool.
  await page.fill("#q", "sudo -u postgres pg_dump mydb | gzip -9 > /backup/db.sql.gz");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${out}/${name}-whole-line.png` });
  const answer = await page.evaluate(() => ({ text: document.getElementById("answer").textContent.slice(0, 200), focus: document.activeElement.id }));
  if (!/can say OK when it failed/.test(answer.text) || answer.focus !== "answer") { console.error("no answer for a whole line", answer); process.exitCode = 1; }
  await page.fill("#q", "");
  await page.waitForTimeout(400);
  // With every entry open, nothing may push the page sideways.
  const openWidth = await page.evaluate(() => { document.querySelectorAll("details").forEach((d) => { d.open = true; }); const w = document.documentElement.scrollWidth; document.querySelectorAll("details").forEach((d) => { d.open = false; }); return w; });
  if (openWidth > viewport.width) { console.error("sideways scroll with open entries", openWidth); process.exitCode = 1; }
  // Keyboard: Tab to the first few stops and record what has focus.
  const focus = [];
  for (let i = 0; i < 4; i++) {
    await page.keyboard.press("Tab");
    focus.push(await page.evaluate(() => {
      const a = document.activeElement;
      const s = getComputedStyle(a);
      return `${a.tagName.toLowerCase()}${a.id ? "#" + a.id : ""} outline=${s.outlineStyle}/${s.outlineWidth}`;
    }));
  }
  await page.addScriptTag({ content: axeSource });
  const axe = await page.evaluate(async () => {
    const r = await window.axe.run(document, { runOnly: ["wcag2a", "wcag2aa"] });
    return r.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length,
      example: v.nodes[0] && v.nodes[0].html.slice(0, 200) }));
  });
  const width = await page.evaluate(() => document.documentElement.scrollWidth);
  report.push({ size: name, viewport, page_width: width, sideways_scroll: width > viewport.width,
    page_width_all_open: openWidth, search_pg_dump_rows: visible, whole_line_answer: answer, requests_outside_the_site: outside, script_errors: errors,
    first_tab_stops: focus, axe_violations: axe });
  await page.close();
}
await browser.close();
writeFileSync(`${out}/report.json`, JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
