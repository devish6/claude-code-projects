// Every number in V88 (The Vedic Grid), computed with the Numevix engine and asserted. Run:
//   (cd ../vedic-numerology && npx tsx ../tiktok-ai-avatar/v88-vedic-grid-long/script/numbers.ts > ../tiktok-ai-avatar/v88-vedic-grid-long/script/numbers.json)
import assert from "node:assert/strict";
import { computeChart, digitsOf, RULESET_V2 } from "../../../vedic-numerology/modules/numerology-engine";

const R = RULESET_V2;
const chart = (d: number, m: number, y: number) => {
  const c: any = computeChart({ day: d, month: m, year: y }, R, { forecastYear: 2027 });
  const dateDigits = [d, m, y % 100].flatMap(digitsOf);
  const kept = dateDigits.filter((x) => x !== 0);
  const moolankAdded = !R.grid.driverSkipDays.includes(d);
  const gridDigits = [...kept, ...(moolankAdded ? [c.driver] : []), c.conductor];
  const counts: Record<number, number> = {};
  for (let n = 1; n <= 9; n++) counts[n] = gridDigits.filter((x) => x === n).length;
  assert.deepEqual(counts, c.loShuGrid.counts, "grid counts match the engine");
  const bh = [d, m, y].flatMap(digitsOf); const bhSum = bh.reduce((a, b) => a + b, 0);
  return { dob: `${String(d).padStart(2, "0")} ${String(m).padStart(2, "0")} ${y}`, day: d, month: m, year: y,
    dateDigits, droppedZeros: dateDigits.length - kept.length, moolank: c.driver, moolankAdded, bhagyank: c.conductor,
    bhagyankDigits: bh, bhagyankSum: bhSum, gridDigits, counts, missing: c.missingNumbers, repeated: c.repeatedNumbers, yogas: c.arrows };
};

const A = chart(24, 7, 1990), B = chart(6, 11, 1975);

// A: 24 07 1990 — two-digit day, so the Moolank is added; Venus-Moon and the full Venus-Ketu-Mercury row
assert.deepEqual(A.dateDigits, [2, 4, 7, 9, 0]); assert.equal(A.droppedZeros, 1);
assert.equal(A.moolank, 6); assert.equal(A.moolankAdded, true); assert.equal(A.bhagyankSum, 32); assert.equal(A.bhagyank, 5);
assert.deepEqual(A.gridDigits, [2, 4, 7, 9, 6, 5]);
assert.deepEqual(A.missing, [1, 3, 8]); assert.deepEqual(A.repeated, {});
assert.deepEqual([...A.yogas].sort(), ["VENUS_KETU_MERCURY", "VENUS_MOON"]);

// B: 06 11 1975 — one-digit day, so the Moolank is already in the date and is NOT added again; a repeated 1
assert.deepEqual(B.dateDigits, [6, 1, 1, 7, 5]); assert.equal(B.moolank, 6); assert.equal(B.moolankAdded, false);
assert.equal(B.bhagyankSum, 30); assert.equal(B.bhagyank, 3);
assert.deepEqual(B.gridDigits, [6, 1, 1, 7, 5, 3]);
assert.deepEqual(B.missing, [2, 4, 8, 9]); assert.deepEqual(B.repeated, { 1: 2 });
assert.deepEqual([...B.yogas].sort(), ["JUPITER_SUN", "SUN_KETU", "VENUS_KETU_MERCURY"]);

// Mistake 1: if B added the Moolank anyway, 6 would wrongly repeat
assert.equal([...B.gridDigits, B.moolank].filter((x) => x === 6).length, 2);
// Mistake 3: Venus-Moon needs 3 missing — with a 3 added, A would lose it
const A3 = { ...A.counts, 3: 1 };
const ruleVM = R.arrows.find((a) => a.key === "VENUS_MOON")!;
assert.deepEqual(ruleVM.present, [6, 2]); assert.deepEqual(ruleVM.missing, [3]);
assert.equal(ruleVM.missing.every((m) => A3[m] === 0), false);
// Mistake 2: without the Bhagyank, A has no 5, so the 6-7-5 row is gone
assert.equal(A.gridDigits.slice(0, -1).includes(5), false);
// Layout and planets
assert.deepEqual(R.gridLayout, [[3, 1, 9], [6, 7, 5], [2, 8, 4]]);
assert.deepEqual(R.grid.driverSkipDays, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30]);
const yogaRules = Object.fromEntries(R.arrows.filter((a) => [...A.yogas, ...B.yogas].includes(a.key)).map((a) => [a.key, { name: a.name, present: a.present, missing: a.missing }]));
console.log(JSON.stringify({ A, B, layout: R.gridLayout, planets: R.planetMap, yogaRules }, null, 1));
