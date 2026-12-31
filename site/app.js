import { AUDIBLE, activity, bestMonth, dawn, nightfall, sunAltitude } from "./model.js";
import { Globe } from "./globe.js";
import { Mixer } from "./mixer.js";
import { TEXT } from "./text.js";

const $ = id => document.getElementById(id);
const [places, dots] = await Promise.all(["data/places.json", "data/globe.json"].map(u => fetch(u).then(r => r.json())));
const muted = new Set();
let lang = navigator.language?.startsWith("fr") ? "fr" : "en", place, area, playing = false, rows = [];

const mixer = new Mixer((i, state) => {
  const row = rows[i];
  if (!row) return;
  row.classList.toggle("sing", state === "sing");
  if (state === "error") row.querySelector("i").textContent = TEXT[lang].missing;
});
const globe = new Globe($("globe"), dots, places, choose);

// Sky colours by height of the sun, from deep night to full day.
const SKY = [[-18, [9, 13, 33], [22, 29, 58]], [-7, [24, 30, 70], [92, 62, 98]], [-1, [44, 52, 100], [164, 88, 88]],
  [6, [42, 80, 122], [146, 104, 92]], [25, [24, 84, 120], [44, 112, 130]]];
function paintSky(alt) {
  let k = SKY.findIndex(s => alt < s[0]);
  if (k < 0) k = SKY.length - 1;
  const a = SKY[Math.max(0, k - 1)], b = SKY[k], t = b === a ? 0 : Math.max(0, Math.min(1, (alt - a[0]) / (b[0] - a[0])));
  const mix = j => `rgb(${a[j].map((v, i) => Math.round(v + (b[j][i] - v) * t))})`;
  document.documentElement.style.setProperty("--sky1", mix(1));
  document.documentElement.style.setProperty("--sky2", mix(2));
}

const levels = () => place.species.map(s => activity(s, +$("month").value, +$("hour").value));

function refresh() {
  const t = TEXT[lang], m = +$("month").value, h = +$("hour").value, now = levels();
  const clock = `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.round(h % 1 * 60)).padStart(2, "0")}`;
  const name = new Intl.DateTimeFormat(lang, { month: "long", timeZone: "UTC" }).format(new Date(Date.UTC(2026, m, 15)));
  $("monthOut").textContent = name; $("month").setAttribute("aria-valuetext", name);
  $("hourOut").textContent = clock; $("hour").setAttribute("aria-valuetext", clock);
  $("summary").textContent = t.heard(now.filter(a => a >= AUDIBLE).length, now.length);
  rows.forEach((row, i) => {
    row.classList.toggle("silent", now[i] < AUDIBLE);
    row.querySelector(".bar span").style.width = `${now[i] < AUDIBLE ? 0 : Math.round(now[i] * 100)}%`;
    row.querySelector("button").disabled = now[i] < AUDIBLE;
  });
  $("night").disabled = nightfall(place, m) === null;
  paintSky(sunAltitude(place, m, h));
  if (playing) mixer.setLevels(now);
}

function labelMute(button, s) {
  const off = muted.has(s.latin);
  button.textContent = off ? TEXT[lang].unmute : TEXT[lang].mute;
  button.setAttribute("aria-label", `${button.textContent} : ${s[lang]}`);
}

function render() {
  const t = TEXT[lang];
  document.documentElement.lang = lang;
  document.title = t.title;
  document.querySelectorAll("[data-t]").forEach(e => { e.innerHTML = t[e.dataset.t]; });
  $("lang").textContent = t.other;
  $("play").textContent = playing ? t.stop : t.play;
  $("globe").setAttribute("aria-label", t.globe);
  [$("place").textContent, $("region").textContent] = place[lang];
  const choice = (text, on, act) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = text; b.onclick = act;
    b.setAttribute("aria-pressed", on);
    return b;
  };
  $("areas").replaceChildren(...Object.entries(t.areas).map(([a, text]) => choice(text, a === area, () => { area = a; render(); $("areas").querySelector("[aria-pressed=true]").focus(); })));
  $("places").replaceChildren(...places.filter(p => p.area === area).map(p => choice(p[lang][1].split(",")[0], p === place, () => choose(p))));
  rows = place.species.map((s, i) => {
    const li = document.createElement("li"), who = document.createElement("div"), b = document.createElement("b"), l = document.createElement("i");
    const bar = document.createElement("div"), off = document.createElement("button");
    b.textContent = s[lang]; l.textContent = s.latin; l.lang = "la"; who.append(b, l);
    if (s.group !== "bird") { const g = document.createElement("span"); g.className = "group"; g.textContent = t.groups[s.group]; who.append(g); }
    bar.className = "bar"; bar.append(document.createElement("span"));
    off.type = "button"; labelMute(off, s);
    off.onclick = () => {
      muted.has(s.latin) ? muted.delete(s.latin) : muted.add(s.latin);
      labelMute(off, s);
      if (playing) mixer.mute(i, muted.has(s.latin));
    };
    li.append(who, bar, off);
    if (playing && mixer.voices[i]?.source) li.classList.add("sing");
    return li;
  });
  $("species").replaceChildren(...rows);
  $("credits").replaceChildren(...[...new Map(places.flatMap(p => p.species).map(s => [s.ref, s])).values()].map(s => {
    const li = document.createElement("li"), a = document.createElement("a"), c = document.createElement("a");
    a.href = s.page; a.textContent = s.ref;
    c.href = s.licence; c.textContent = "CC " + s.licence.split("/").slice(4, 6).join(" ").toUpperCase();
    li.append(`${s[lang]} (${s.latin}), ${s.by}, `, a, ", ", c);
    return li;
  }));
  refresh();
}

function startVoices() {
  mixer.setPlace(place.species);
  place.species.forEach((s, i) => { mixer.voices[i].muted = muted.has(s.latin); });
  mixer.setLevels(levels());
}

function choose(p) {
  place = p; area = p.area;
  const m = bestMonth(p);
  $("month").value = m; $("hour").value = dawn(p, m);
  if (playing) startVoices();
  render();
  globe.turnTo(p);
}

$("play").onclick = async () => {
  if (playing) { playing = false; mixer.stop(); } else {
    await mixer.open();
    playing = true;
    startVoices(); mixer.play();
  }
  render();
};
$("dawn").onclick = () => { $("hour").value = dawn(place, +$("month").value); refresh(); };
$("night").onclick = () => { $("hour").value = nightfall(place, +$("month").value); refresh(); };
$("month").oninput = $("hour").oninput = refresh;
$("lang").onclick = () => { lang = lang === "fr" ? "en" : "fr"; render(); };
choose(places.find(p => p.id === "amazonia") ?? places[0]);
