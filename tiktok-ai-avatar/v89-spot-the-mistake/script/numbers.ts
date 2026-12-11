// Every number in V89, computed with the Numevix engine and asserted. Run:
//   (cd ../vedic-numerology && npx tsx ../tiktok-ai-avatar/v89-spot-the-mistake/script/numbers.ts)
import assert from "node:assert/strict";
import { writeFileSync } from "node:fs";
import { computeChart, digitsOf, RULESET_V2 } from "../../../vedic-numerology/modules/numerology-engine";

const R = RULESET_V2;
const chain = (n: number) => { const s = [n]; while (s[s.length - 1] > 9) s.push(digitsOf(s[s.length - 1]).reduce((a, b) => a + b, 0)); return s; };
const [day, month, year] = [29, 11, 1995];
const c = computeChart({ day, month, year }, R, { forecastYear: 2026 });
const digits = `${String(day).padStart(2, "0")}${String(month).padStart(2, "0")}${year}`.split("").map(Number);
const sum = digits.reduce((a, b) => a + b, 0);

const out = {
  dob: "29 11 1995", digits, sum,
  moolankChain: chain(day), moolank: c.driver, moolankPlanet: R.planetMap[c.driver],
  bhagyankChain: chain(c.compound), bhagyank: c.conductor, bhagyankPlanet: R.planetMap[c.conductor],
  // the deliberate slip on the board: one short
  wrongSum: sum - 1, wrongChain: chain(sum - 1), wrongBhagyank: chain(sum - 1).at(-1)!, wrongPlanet: R.planetMap[chain(sum - 1).at(-1)!],
};
assert.deepEqual(digits, [2, 9, 1, 1, 1, 9, 9, 5]);
assert.equal(c.compound, sum); assert.equal(sum, 37);
assert.deepEqual(out.moolankChain, [29, 11, 2]); assert.equal(out.moolank, 2); assert.equal(out.moolankPlanet, "Moon");
assert.deepEqual(out.bhagyankChain, [37, 10, 1]); assert.equal(out.bhagyank, 1); assert.equal(out.bhagyankPlanet, "Sun");
assert.deepEqual(out.wrongChain, [36, 9]); assert.equal(out.wrongPlanet, "Mars");
assert.deepEqual(R.planetMap, { 1: "Sun", 2: "Moon", 3: "Jupiter", 4: "Rahu", 5: "Mercury", 6: "Venus", 7: "Ketu", 8: "Saturn", 9: "Mars" });
writeFileSync(new URL("./numbers.json", import.meta.url), JSON.stringify(out, null, 1));
console.log(JSON.stringify(out));
