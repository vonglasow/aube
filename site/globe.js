// A dotted Earth, turned by hand, with one light per place.
const rad = Math.PI / 180;

export class Globe {
  constructor(canvas, dots, places, onPick) {
    Object.assign(this, { canvas, dots, places, onPick, lon: 20, lat: 15, chosen: null });
    this.still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    new ResizeObserver(() => this.draw()).observe(canvas);
    let from = null, moved = 0;
    canvas.addEventListener("pointerdown", e => { from = [e.clientX, e.clientY, this.lon, this.lat]; moved = 0; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener("pointermove", e => {
      if (!from) { canvas.style.cursor = this.hit(e) ? "pointer" : "grab"; return; }
      const dx = e.clientX - from[0], dy = e.clientY - from[1], k = 57 / this.radius();
      moved = Math.max(moved, Math.hypot(dx, dy));
      cancelAnimationFrame(this.frame);
      this.lon = from[2] - dx * k; this.lat = Math.max(-80, Math.min(80, from[3] + dy * k));
      this.draw();
    });
    canvas.addEventListener("pointerup", e => { from = null; if (moved < 6) { const p = this.hit(e); if (p) onPick(p); } });
    canvas.addEventListener("pointercancel", () => { from = null; });
  }

  radius() { return Math.min(this.canvas.clientWidth, this.canvas.clientHeight) * 0.46; }

  project(lon, lat) {
    const l = (lon - this.lon) * rad, p = lat * rad, c = this.lat * rad, r = this.radius();
    const z = Math.sin(c) * Math.sin(p) + Math.cos(c) * Math.cos(p) * Math.cos(l);
    return [this.canvas.clientWidth / 2 + r * Math.cos(p) * Math.sin(l),
      this.canvas.clientHeight / 2 - r * (Math.cos(c) * Math.sin(p) - Math.sin(c) * Math.cos(p) * Math.cos(l)), z];
  }

  hit(e) {
    const box = this.canvas.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
    let best = null, near = 24; // the nearest light, for some stand close together
    for (const p of this.places) {
      const [a, b, z] = this.project(p.lon, p.lat), d = Math.hypot(a - x, b - y);
      if (z > 0.05 && d < near) { near = d; best = p; }
    }
    return best;
  }

  turnTo(place) {
    this.chosen = place;
    cancelAnimationFrame(this.frame);
    const a = this.lon, b = this.lat, d = ((place.lon - a + 540) % 360 + 360) % 360 - 180, t0 = performance.now();
    const target = place.lat * 0.7;
    const step = now => {
      const t = this.still ? 1 : Math.min(1, (now - t0) / 1100), e = 1 - (1 - t) ** 3;
      this.lon = a + d * e; this.lat = b + (target - b) * e;
      this.draw();
      if (t < 1) this.frame = requestAnimationFrame(step);
    };
    step(t0);
    if (!this.still) this.frame = requestAnimationFrame(step);
  }

  draw() {
    const { canvas } = this, ratio = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w) return;
    if (canvas.width !== Math.round(w * ratio)) canvas.width = Math.round(w * ratio);
    if (canvas.height !== Math.round(h * ratio)) canvas.height = Math.round(h * ratio);
    const g = canvas.getContext("2d"), css = getComputedStyle(document.documentElement);
    const ink = css.getPropertyValue("--ink"), glow = css.getPropertyValue("--glow"), r = this.radius();
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    g.clearRect(0, 0, w, h);
    g.fillStyle = ink; g.strokeStyle = ink;
    g.globalAlpha = 0.06; g.beginPath(); g.arc(w / 2, h / 2, r, 0, 7); g.fill();
    g.globalAlpha = 0.25; g.stroke();
    const size = r / 170;
    for (let i = 0; i < this.dots.length; i += 2) {
      const [x, y, z] = this.project(this.dots[i], this.dots[i + 1]);
      if (z <= 0) continue;
      g.globalAlpha = 0.15 + 0.6 * z;
      g.fillRect(x - size, y - size, size * 2, size * 2);
    }
    for (const p of this.places) {
      const [x, y, z] = this.project(p.lon, p.lat);
      if (z <= 0) continue;
      const on = p === this.chosen;
      g.globalAlpha = 1; g.fillStyle = glow; g.strokeStyle = glow; g.lineWidth = 2;
      g.beginPath(); g.arc(x, y, on ? 8 : 5, 0, 7); g.fill();
      if (on) { g.beginPath(); g.arc(x, y, 15, 0, 7); g.stroke(); }
    }
    g.globalAlpha = 1; g.lineWidth = 1;
  }
}
