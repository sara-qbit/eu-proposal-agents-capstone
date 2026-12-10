// Exports demo-presentation.html to ../demo-presentation.pdf (one 1280 × 720 page per slide).
// Run from the repo root after `npm install` in frontend/:  node docs/presentation/export-pdf.mjs
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(path.join(here, "../../frontend/package.json"));
const { chromium } = require("playwright");

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
await page.goto(pathToFileURL(path.join(here, "demo-presentation.html")).href, { waitUntil: "networkidle" });
await page.evaluate(() => document.fonts.ready);
await page.pdf({ path: path.join(here, "../demo-presentation.pdf"), width: "1280px", height: "720px", printBackground: true });
await browser.close();
console.log("Wrote docs/demo-presentation.pdf");
