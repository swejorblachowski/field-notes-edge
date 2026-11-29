import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { bb84, classify, crossingFrames, hadamard, privateReport, readCounts, readLocations } from "../site/logic.mjs";

const rules = JSON.parse(readFileSync(new URL("../site/rules.json", import.meta.url)));

test("close crossing flags once; yield and a short tracker glitch do not", () => {
  for (const [name, expected] of Object.entries({ close: 1, yield: 0, jitter: 0 })) {
    assert.equal(crossingFrames(name).filter(frame => frame.event).length, expected);
  }
});

test("counts map loads row-major cells and rejects invalid payloads", () => {
  const cells = readCounts({ version: 1, grid: 2, counts: [0, 1, 2, 3] });
  assert.deepEqual(cells[3], { x: 75, y: 75, count: 3, name: "Frame cell 4" });
  for (const counts of [[1], [0, 0, 0, -1], [0, 0, 0, "2"]]) {
    assert.throws(() => readCounts({ version: 1, grid: 2, counts }));
  }
});

test("local site map preserves north and east, and rejects non-local lists", () => {
  const sites = [
    { name: "Southwest", lat: 34, lon: -118, count: 2 },
    { name: "Northeast", lat: 34.01, lon: -117.99, count: 5 },
  ];
  const [sw, ne] = readLocations({ version: 1, sites });
  assert.ok(ne.x > sw.x && ne.y < sw.y);
  assert.equal(ne.count, 5);
  assert.throws(() => readLocations({ version: 1, sites: [sites[0], { ...sites[1], lat: 45 }] }));
});

test("classifier handles punctuation, groups repeated phrases, and allows ordinary calls", () => {
  assert.equal(classify("Buy gift-cards right now. Right now!", rules).score, 4);
  assert.equal(classify("Don’t tell anyone.", rules).score, 2);
  assert.equal(classify("Your jacket is at the front desk.", rules).score, 0);
  assert.equal(classify("bitcoinish is not a match", rules).score, 0);
});

test("two Hadamards cancel; exactly one of four report outcomes flips", () => {
  const [zero, one] = hadamard(hadamard([1, 0]));
  assert.ok(Math.abs(zero - 1) < 1e-12);
  assert.equal(one, 0);
  for (const input of [0, 1]) {
    for (const first of [.25, .75]) {
      for (const second of [.25, .75]) {
        const draws = [first, second];
        assert.equal(privateReport(input, () => draws.shift()),
          first > .5 && second > .5 ? 1 - input : input);
      }
    }
  }
});

test("ideal BB84 matches perfectly without Eve and shows ~25% error with Eve", () => {
  let seed = 123;
  const random = () => (seed = (1664525 * seed + 1013904223) >>> 0) / 2 ** 32;
  assert.equal(bb84(1024, false, random).errors, 0);
  const { compared, errors } = bb84(8192, true, random);
  assert.ok(compared > 3800 && compared < 4400);
  assert.ok(errors / compared > .21 && errors / compared < .29);
});
