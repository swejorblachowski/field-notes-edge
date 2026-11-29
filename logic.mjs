const runs = {
  close: [[35, 10], [83, 20], [136, 36], [161, 53], [178, 57], [200, 66], [254, 84], [309, 111]],
  yield: [[35, 10], [69, 24], [99, 36], [116, 53], [116, 62], [116, 80], [116, 103], [152, 124]],
  jitter: [[35, 10], [69, 24], [99, 36], [173, 62], [110, 65], [116, 78], [121, 103], [152, 124]],
};

export const sampleSites = [
  { name: "Library crossing", x: 33, y: 50, count: 8 },
  { name: "Bus loop", x: 75, y: 50, count: 4 },
  { name: "Gym entrance", x: 33, y: 72, count: 1 },
];

export function crossingFrames(scenario) {
  let previous = Infinity;
  let streak = 0;
  let counted = false;
  return runs[scenario].map(([carX, personY], index) => {
    const gap = Math.hypot(carX - 180, 67 - personY);
    const closeAndClosing = gap <= 28 && (streak > 0 || gap < previous) && index > 0;
    streak = closeAndClosing ? streak + 1 : 0;
    const event = streak === 2 && !counted;
    counted ||= event;
    previous = gap;
    return { carX, personY, gap, index, event, counted };
  });
}

export function readCounts(data) {
  if (!data || data.version !== 1 || !Number.isInteger(data.grid) || data.grid < 1 ||
      data.grid > 8 || !Array.isArray(data.counts) || data.counts.length !== data.grid ** 2 ||
      !data.counts.every(n => Number.isSafeInteger(n) && n >= 0 && n <= 1000000000)) {
    throw new Error("This isn’t a valid Curb Watch counts export.");
  }
  return data.counts.map((count, index) => ({
    name: "Frame cell " + (index + 1),
    x: (index % data.grid + .5) * 100 / data.grid,
    y: (Math.floor(index / data.grid) + .5) * 100 / data.grid,
    count,
  }));
}

export function readLocations(data) {
  const valid = site => site && typeof site.name === "string" && site.name.trim().length > 0 &&
    site.name.length <= 60 && Number.isFinite(site.lat) && Math.abs(site.lat) <= 85 &&
    Number.isFinite(site.lon) && Math.abs(site.lon) <= 180 &&
    Number.isSafeInteger(site.count) && site.count >= 0 && site.count <= 1000000000;
  if (data.version !== 1 || !Array.isArray(data.sites) || data.sites.length < 1 ||
      data.sites.length > 30 || !data.sites.every(valid)) {
    throw new Error("Invalid site list.");
  }
  const minLat = Math.min(...data.sites.map(site => site.lat));
  const maxLat = Math.max(...data.sites.map(site => site.lat));
  const minLon = Math.min(...data.sites.map(site => site.lon));
  const maxLon = Math.max(...data.sites.map(site => site.lon));
  if (maxLat - minLat > .5 || maxLon - minLon > .5) throw new Error("Choose one local area.");
  const lat = (maxLat + minLat) / 2;
  const lon = (maxLon + minLon) / 2;
  const aspect = Math.cos(lat * Math.PI / 180);
  const span = Math.max(maxLat - minLat, (maxLon - minLon) * aspect, .0001);
  return data.sites.map(site => ({
    name: site.name.trim(),
    count: site.count,
    x: 50 + (site.lon - lon) * aspect / span * 70,
    y: 50 - (site.lat - lat) / span * 70,
  }));
}

function normalize(text) {
  return text.toLowerCase().replaceAll("’", "'").replace(/[^a-z0-9']+/g, " ").trim();
}

export function classify(text, rules) {
  const sentence = " " + normalize(text) + " ";
  const matches = rules.filter(rule =>
    rule.phrases.some(phrase => sentence.includes(" " + phrase + " ")));
  const score = matches.reduce((total, rule) => total + rule.weight, 0);
  return { matches, score };
}

// State vectors are [amplitude of |0>, amplitude of |1>]. This toy needs only real numbers.
export function hadamard([zero, one]) {
  return [(zero + one) * Math.SQRT1_2, (zero - one) * Math.SQRT1_2];
}

export function measure(state, random = Math.random) {
  const p0 = state[0] ** 2;
  const p1 = state[1] ** 2;
  return random() < p0 / (p0 + p1) ? 0 : 1;
}

function basisState(bit, basis) {
  const state = bit === 0 ? [1, 0] : [0, 1];
  return basis === 0 ? state : hadamard(state);
}

export function privateReport(bit, random = Math.random) {
  const plus = hadamard([1, 0]);
  const first = measure(plus, random);
  const second = measure(plus, random);
  return first === 1 && second === 1 ? 1 - bit : bit;
}

export function bb84(size, intercept, random = Math.random) {
  let compared = 0;
  let errors = 0;
  const coin = () => measure(hadamard([1, 0]), random);
  for (let i = 0; i < size; i++) {
    const bit = coin();
    const alice = coin();
    const bob = coin();
    let state = basisState(bit, alice);
    if (intercept) {
      const eve = coin();
      const read = measure(eve === 0 ? state : hadamard(state), random);
      state = basisState(read, eve);
    }
    const received = measure(bob === 0 ? state : hadamard(state), random);
    if (alice === bob) {
      compared++;
      if (bit !== received) errors++;
    }
  }
  return { compared, errors };
}
