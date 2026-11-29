import { sampleSites, crossingFrames, readCounts, readLocations, classify, privateReport, bb84 } from "./logic.mjs";

const ui = id => document.getElementById(id);
const pause = milliseconds => new Promise(resolve => setTimeout(resolve, milliseconds));
const scripts = {
  gift: ["This is about your account. This is your final warning.", "Buy a gift card right now.", "Keep this between us."],
  code: ["A verification text should arrive soon.", "Read me the code immediately."],
  normal: ["Hi, this is the front desk. Your jacket is here.", "Stop by whenever you have time."],
};

function showPage() {
  const section = location.hash.slice(1);
  const call = section === "call" || (section !== "curb" && document.body.dataset.start === "call");
  ui("curb").hidden = call;
  ui("call").hidden = !call;
  ui("curb-link").toggleAttribute("aria-current", !call);
  ui("call-link").toggleAttribute("aria-current", call);
  ui(call ? "call-link" : "curb-link").setAttribute("aria-current", "page");
}

window.addEventListener("hashchange", () => {
  if (location.hash !== "#about") showPage();
});
showPage();

let demoSites = sampleSites.map(site => ({ ...site }));
let sites = demoSites;
let geographic = false;
let selected = 0;
let playing = false;
const pins = ui("pins");

function drawSites(focusIndex) {
  const isLocal = sites !== demoSites;
  ui("map-box").classList.toggle("local", isLocal);
  ui("map-box").classList.toggle("geo", geographic);
  ui("map-source").textContent = geographic ? "Your site locations" :
    isLocal ? "Local aggregate file" : "Fictional block";
  ui("map-key").textContent = geographic ? "N ↑ / SITE TOTALS · NO BASEMAP" :
    isLocal ? "CAMERA FRAME / NO VIDEO" : "SCHEMATIC / NOT TO SCALE";
  pins.replaceChildren();
  sites.forEach((site, i) => {
    const pin = document.createElement("button");
    pin.type = "button";
    pin.className = "pin" + (site.count >= 4 ? " hot" : "") + (i === selected ? " active" : "");
    pin.style.setProperty("--x", site.x + "%");
    pin.style.setProperty("--y", site.y + "%");
    pin.textContent = site.count > 999 ? "999+" : site.count;
    pin.setAttribute("aria-label", site.name + ": " + site.count + " flags");
    pin.setAttribute("aria-pressed", String(i === selected));
    pin.addEventListener("click", () => { selected = i; drawSites(i); });
    pins.append(pin);
  });
  if (focusIndex !== undefined) pins.children[focusIndex].focus();
  ui("site-name").textContent = sites[selected].name;
  const count = sites[selected].count;
  ui("site-summary").textContent = count + (count === 1 ? " proximity flag" : " proximity flags") +
    (geographic ? " · operator-supplied total" : isLocal ? " · selected frame cell" : " · fictional count");
  ui("reset-map").hidden = !isLocal;
}

ui("counts-file").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  const status = ui("import-status");
  status.hidden = false;
  try {
    if (file.size > 32768) throw new Error("Choose a counts export under 32 KB.");
    const data = JSON.parse(await file.text());
    const isGeographic = data?.kind === "sites";
    sites = isGeographic ? readLocations(data) : readCounts(data);
    geographic = isGeographic;
    selected = 0;
    drawSites();
    status.textContent = "Loaded locally. Nothing was uploaded.";
  } catch {
    status.textContent = "Couldn't open that file. Choose a Curb Watch counts export or site-list JSON under 32 KB.";
  }
  event.target.value = "";
});

ui("reset-map").addEventListener("click", () => {
  sites = demoSites;
  geographic = false;
  selected = 0;
  ui("import-status").hidden = true;
  drawSites(0);
});

function showFrame(frame) {
  ui("pedestrian").setAttribute("cx", 180);
  ui("pedestrian").setAttribute("cy", frame.personY);
  ui("vehicle").setAttribute("x", frame.carX - 11.5);
  ui("vehicle").setAttribute("y", 60.5);
  ui("gap-line").setAttribute("d", "M180 " + frame.personY + "L" + frame.carX + " 67");
  ui("frame-time").textContent = (frame.index * .2).toFixed(1) + " s";
}

function streetResult(message, warn = false) {
  const result = ui("street-result");
  result.textContent = message;
  result.classList.toggle("warn", warn);
}

function prepareCrossing() {
  showFrame(crossingFrames(ui("scenario").value)[0]);
  streetResult("Ready. A flag needs two close frames.");
}

ui("scenario").addEventListener("change", prepareCrossing);
ui("replay").addEventListener("click", async () => {
  if (playing) return;
  playing = true;
  ui("replay").disabled = true;
  ui("scenario").disabled = true;
  const target = sites === demoSites ? selected : null;
  const frames = crossingFrames(ui("scenario").value);
  streetResult("Checking the gap between tracks…");
  for (const frame of frames) {
    showFrame(frame);
    if (frame.event) {
      if (target !== null) {
        demoSites[target].count++;
        if (sites === demoSites) drawSites();
      }
      streetResult(target === null ? "Close pass flagged. Local file unchanged."
        : "Close pass flagged at " + demoSites[target].name + ".", true);
    }
    await pause(200);
  }
  if (!frames.at(-1).counted) streetResult("No flag. The gap stayed open or closed for only one frame.");
  ui("replay").disabled = false;
  ui("scenario").disabled = false;
  playing = false;
});

ui("sample").addEventListener("click", () => {
  let yes = 0;
  const n = 512;
  const trueYes = 154;
  for (let i = 0; i < n; i++) yes += privateReport(Number(i < trueYes));
  const estimate = Math.max(0, Math.min(1, (yes / n - .25) / .5));
  const percent = x => (100 * x).toFixed(1) + "%";
  ui("sample-result").textContent = percent(yes / n) + " reported “yes” · " +
    percent(estimate) + " estimated after correction · " + percent(trueYes / n) + " actual.";
});

ui("bb84").addEventListener("click", () => {
  const { compared, errors } = bb84(256, ui("eve").checked);
  const rate = compared ? (100 * errors / compared).toFixed(1) + "%" : "not available";
  ui("bb84-result").textContent = compared + " matching-basis measurements · " + errors +
    " mismatches · error rate " + rate + ".";
});

let rules = [];
let playback = 0;
function showSignals(text) {
  const { matches, score } = classify(text, rules);
  const title = !text ? "Waiting for a line" : score >= 3 ? "Pause and verify" :
    score ? "One caution signal" : "No listed signals";
  const note = !text ? "Play a script or enter an example." : score >= 3 ?
    "Hang up and use a number you already trust." : score ?
    "Slow down. Verify before sharing or paying." : "This is not a safety guarantee.";
  const heading = document.createElement("strong");
  heading.textContent = title;
  ui("call-result").replaceChildren(heading, note);
  ui("call-result").classList.toggle("warn", score > 0);
  ui("signals").replaceChildren(...rules.map(rule => {
    const item = document.createElement("li");
    const match = document.createElement("small");
    match.textContent = matches.includes(rule) ? "Matched" : "Not matched";
    match.classList.toggle("hit", matches.includes(rule));
    item.append(rule.label, match);
    return item;
  }));
}

function resetCall() {
  playback++;
  ui("play-call").textContent = "▶ Play transcript";
  ui("transcript").textContent = "Transcript lines will appear here.";
  showSignals("");
}

ui("call-scenario").addEventListener("change", resetCall);
ui("play-call").addEventListener("click", async () => {
  if (ui("play-call").dataset.playing === String(playback)) {
    resetCall();
    return;
  }
  resetCall();
  const run = playback;
  ui("play-call").dataset.playing = String(run);
  ui("play-call").textContent = "Stop playback";
  ui("transcript").replaceChildren();
  const lines = [];
  for (const line of scripts[ui("call-scenario").value]) {
    await pause(550);
    if (run !== playback) return;
    lines.push(line);
    const paragraph = document.createElement("p");
    paragraph.textContent = line;
    ui("transcript").append(paragraph);
    showSignals(lines.join(" "));
  }
  delete ui("play-call").dataset.playing;
  ui("play-call").textContent = "▶ Replay transcript";
});

ui("custom-call").addEventListener("submit", event => {
  event.preventDefault();
  const text = ui("custom-text").value.trim();
  if (!text) return;
  resetCall();
  ui("transcript").textContent = "Checked typed text, not the scripted call.";
  showSignals(text);
});

drawSites();
prepareCrossing();
try {
  const response = await fetch(new URL("rules.json", import.meta.url));
  if (!response.ok) throw new Error("Rules unavailable");
  rules = await response.json();
  resetCall();
} catch {
  ui("call-result").textContent = "Couldn't load the rules. Serve the site over HTTP and reload.";
  ui("play-call").disabled = true;
  ui("custom-call").querySelector("button").disabled = true;
}
