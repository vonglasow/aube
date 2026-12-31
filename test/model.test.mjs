import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { AUDIBLE, activity, bestMonth, dawn, nightfall, pause, position, sunAltitude, utcOffset } from "../site/model.js";

const places = JSON.parse(readFileSync(new URL("../site/data/places.json", import.meta.url)));
const by = id => places.find(p => p.id === id);
const bird = (p, latin) => by(p).species.find(s => s.latin === latin);

test("sunrise is close to the almanac", () => {
  const near = (id, month, hour) => assert.ok(Math.abs(dawn(by(id), month) - hour) <= 0.5, `${id} ${dawn(by(id), month)}`);
  near("amazonia", 5, 6.0); near("bialowieza", 5, 4.1); near("kruger", 11, 5.0); near("borneo", 2, 6.2); near("daintree", 6, 6.75);
});
test("the sun is high at noon and low at midnight", () => {
  for (const p of places) assert.ok(sunAltitude(p, 2, 12) > 15 && sunAltitude(p, 2, 0) < -15, p.id);
});
test("Poland has summer time, Iceland has not", () => {
  assert.equal(utcOffset(by("bialowieza"), 5), 2); assert.equal(utcOffset(by("bialowieza"), 11), 1); assert.equal(utcOffset(by("iceland"), 5), 0);
  const south = { utc: 12, summer: [10, 3] };
  assert.equal(utcOffset(south, 0), 13); assert.equal(utcOffset(south, 11), 13); assert.equal(utcOffset(south, 6), 12);
});
test("migrants are silent when away", () => {
  for (const h of [0, 6, 12, 22]) {
    assert.ok(activity(bird("bialowieza", "Luscinia luscinia"), 0, h) < AUDIBLE);
    assert.ok(activity(bird("kruger", "Halcyon senegalensis"), 6, h) < AUDIBLE);
  }
});
test("the owl prefers night, the oriole prefers day", () => {
  const owl = bird("bialowieza", "Strix aluco"), oriole = bird("bialowieza", "Oriolus oriolus");
  assert.ok(activity(owl, 1, 23) > 2 * activity(owl, 1, 12));
  assert.ok(activity(oriole, 5, 7) > 2 * activity(oriole, 5, 0));
});
test("hours join up at midnight and levels stay in range", () => {
  for (const s of places.flatMap(p => p.species)) {
    assert.equal(s.month.length, 12); assert.equal(s.hour.length, 24);
    assert.ok(Math.abs(activity(s, 4, 23.999) - activity(s, 4, 0)) < 0.01);
    for (let m = 0; m < 12; m++) for (let h = 0; h < 24; h++) { const a = activity(s, m, h); assert.ok(a >= 0 && a <= 1); }
  }
});
test("each place opens on a dawn with at least three voices", () => {
  for (const p of places) { const m = bestMonth(p); const n = p.species.filter(s => activity(s, m, dawn(p, m)) >= AUDIBLE).length; assert.ok(n >= 3, `${p.id} ${n}`); }
});
test("rare voices wait longer, positions stay in range", () => {
  assert.ok(pause(0.1, 0.5) > pause(0.9, 0.5));
  for (let i = 0; i < 7; i++) { const { pan, distance } = position(i, 7); assert.ok(Math.abs(pan) <= 1 && distance > 0 && distance < 1); }
});
test("every sound may be mixed and has its credit", () => {
  for (const s of places.flatMap(p => p.species)) { assert.ok(s.by && s.page.startsWith("https://") && /^(XC|IN)\d+$/.test(s.ref)); assert.match(s.licence, /creativecommons\.org/); assert.doesNotMatch(s.licence, /-nd/); }
});
test("northern places open in the season of song", () => {
  for (const id of ["iceland", "bialowieza", "fontainebleau", "camargue", "highlands", "lapland"]) { const m = bestMonth(by(id)) + 1; assert.ok(m >= 4 && m <= 7, `${id} ${m}`); }
});
test("nightfall comes one hour after sunset", () => {
  assert.ok(Math.abs(nightfall(by("daintree"), 11) - 19.75) <= 0.5, String(nightfall(by("daintree"), 11)));
  assert.ok(nightfall(by("bialowieza"), 5) > 21);
});
test("the Queensland night belongs to the frogs", () => {
  const heard = h => by("daintree").species.filter(s => s.group === "frog" && activity(s, 11, h) >= AUDIBLE).length;
  assert.ok(heard(21) >= 3, `night ${heard(21)}`); assert.ok(heard(21) > heard(12), `noon ${heard(12)}`);
});
test("each animal keeps its hour", () => {
  const more = (p, name, m, h, other) => assert.ok(activity(bird(p, name), m, h) > 2 * activity(bird(p, name), m, other), name);
  more("kruger", "Crocuta crocuta", 6, 22, 12);
  more("kruger", "Paraxerus cepapi", 11, 11, 23);
  more("borneo", "Hylobates funereus", 9, 6, 18);
  more("borneo", "Megapomponia merula", 8, 18, 12);
  assert.ok(activity(bird("borneo", "Hylobates funereus"), 8, 22) < AUDIBLE);
  assert.ok(activity(bird("kruger", "Paraxerus cepapi"), 6, 22) < AUDIBLE);
});
test("every voice has its sound file, and a name in both languages", () => {
  for (const s of places.flatMap(p => p.species)) assert.ok(s.fr && s.en && existsSync(new URL("../site/" + s.audio, import.meta.url)), s.latin);
});
test("every place has an area and a clock that fits its longitude", () => {
  for (const p of places) assert.ok(p.area && Math.abs(p.utc - p.lon / 15) < 2, p.id);
});
