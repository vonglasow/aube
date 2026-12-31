// What is heard, where, when. No page, no sound here: this file is tested alone.

export const AUDIBLE = 0.06;
const MID_MONTH = [15, 46, 74, 105, 135, 166, 196, 227, 258, 288, 319, 349];
const rad = Math.PI / 180;

/** 0 to 1: how likely a species is to be heard in this month (0-11) at this hour (0-23.99). */
export function activity(species, month, hour) {
  const h = ((hour % 24) + 24) % 24, a = Math.floor(h), f = h - a;
  const atHour = species.hour[a] * (1 - f) + species.hour[(a + 1) % 24] * f;
  return species.month[month] * atHour;
}

export function utcOffset(place, month) {
  const [from, to] = place.summer ?? [13, 0];
  const m = month + 1, on = from <= to || !place.summer ? m >= from && m <= to : m >= from || m <= to; // the southern summer crosses the new year
  return place.utc + (on ? 1 : 0);
}

/** Height of the sun in degrees, in the middle of the month, at local clock time. */
export function sunAltitude(place, month, hour) {
  const day = MID_MONTH[month], b = 2 * Math.PI * (day - 81) / 364;
  const equation = (9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b)) / 60;
  const solar = hour - utcOffset(place, month) + place.lon / 15 + equation;
  const decl = -23.44 * Math.cos(2 * Math.PI * (day + 10) / 365) * rad;
  const s = Math.sin(place.lat * rad) * Math.sin(decl)
    + Math.cos(place.lat * rad) * Math.cos(decl) * Math.cos((solar - 12) * 15 * rad);
  return Math.asin(s) / rad;
}

/** The clock hour the sun rises, to the quarter; the lowest sun when it never crosses the horizon. */
export function dawn(place, month) {
  let low = 0, lowest = 90;
  for (let q = 0; q < 96; q++) {
    const now = sunAltitude(place, month, q / 4);
    if (now < lowest) { lowest = now; low = q / 4; }
    if (now < -0.8 && sunAltitude(place, month, (q + 1) / 4) >= -0.8) return ((q + 1) / 4) % 24;
  }
  return low;
}

/** The clock hour of dark dusk, one hour after sunset, to the quarter; null when the sun stays up or down. */
export function nightfall(place, month) {
  for (let q = 48; q < 144; q++) {
    if (sunAltitude(place, month, q / 4) >= -0.8 && sunAltitude(place, month, (q + 1) / 4) < -0.8) return ((q + 5) / 4) % 24;
  }
  return null;
}

/** The month when the most birds are in season: the page opens at dawn, their hour. */
export function bestMonth(place) {
  const sum = m => place.species.reduce((t, s) => t + (s.group === "bird" ? s.month[m] : 0), 0);
  return [...Array(12).keys()].reduce((a, m) => (sum(m) > sum(a) ? m : a), 0);
}

/** Seconds of silence before a voice comes back: the rarer, the longer. */
export function pause(level, random = Math.random()) {
  return (2 + 26 * (1 - level) ** 2) * (0.6 + 0.8 * random);
}

/** Where a voice stands around the listener. Fixed, so a place keeps its shape. */
export function position(index, count) {
  return { pan: count > 1 ? Math.sin(index * 2.4) * 0.85 : 0, distance: 0.15 + 0.75 * ((index * 0.618) % 1) };
}
