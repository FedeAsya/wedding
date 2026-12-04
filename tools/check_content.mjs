// Checks content.js before the site is published (run: node tools/check_content.mjs).
// It catches the usual editing slips: a missing quote, comma or bracket, an empty
// required field, and a photo name that does not exist in assets/img/.
import fs from "node:fs";
import vm from "node:vm";
import path from "node:path";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const file = path.join(root, "content.js");
const src = fs.readFileSync(file, "utf8");
const fail = (msg) => { console.error("\n✗ content.js: " + msg + "\n"); process.exit(1); };

const sandbox = { window: {}, document: undefined };
sandbox.globalThis = sandbox;
try {
  vm.runInNewContext(src, sandbox, { filename: "content.js" });
} catch (e) {
  const where = (e.stack || "").match(/content\.js:(\d+)/);
  fail(`typo near line ${where ? where[1] : "?"}: ${e.message}. ` +
       "Usually a missing \" or , on that line or the one above.");
}

const data = sandbox.window.SITE ?? sandbox.window.CONTENT ?? Object.values(sandbox.window).find((v) => v && typeof v === "object");
if (!data || typeof data !== "object") fail("could not find window.SITE = { ... }");

// Walk every value: no empty strings, and every image path must exist.
const warnings = [];
(function walk(v, at) {
  if (typeof v === "string") {
    // Only the essentials must be filled in; other text may be "" (the site hides it).
    if (!v.trim() && /^(names\.(first|second)|text\.\w+\.(date|place))$/.test(at)) fail(`"${at}" is empty. Write TBD if you don't know it yet.`);
    if (/\bTBD\b/.test(v)) warnings.push(at);
    if (/<(?!\/?(sup|sub|br|em|i|b|strong)\b)[a-z]/i.test(v)) fail(`"${at}" contains a tag the site may not show correctly: ${v}`);
    if (/\.(jpe?g|png|webp|gif|svg)$/i.test(v) && !/^https?:/.test(v)) {
      if (!fs.existsSync(path.join(root, v))) fail(`"${at}" points to ${v}, which is not in the folder.`);
    }
  } else if (typeof v === "boolean" || typeof v === "number") {
    // fine: switches like intro: true / false
  } else if (v && typeof v === "object") {
    for (const [k, x] of Object.entries(v)) walk(x, at ? `${at}.${k}` : k);
  }
})(data, "");

console.log("✓ content.js looks good.");
if (warnings.length) console.log("Still TBD: " + warnings.join(", "));
