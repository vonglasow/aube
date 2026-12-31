// Plays the voices of one place. Each one sings, falls silent, comes back.
import { AUDIBLE, pause, position } from "./model.js";

export class Mixer {
  constructor(onVoice) { this.onVoice = onVoice; this.voices = []; this.buffers = new Map(); this.run = 0; }

  open() {
    if (this.ctx) return this.ctx.resume();
    const ctx = this.ctx = new (window.AudioContext || window.webkitAudioContext)();
    this.master = ctx.createGain();
    this.master.gain.value = 0;
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -10; limiter.ratio.value = 8;
    this.master.connect(limiter).connect(ctx.destination);
    this.air = ctx.createConvolver();
    this.air.buffer = this.echo(1.8);
    this.air.connect(this.master);
    return ctx.resume();
  }

  /** A short outdoor echo: noise that dies away. */
  echo(seconds) {
    const n = Math.floor(this.ctx.sampleRate * seconds), b = this.ctx.createBuffer(2, n, this.ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = b.getChannelData(c);
      for (let i = 0, last = 0; i < n; i++) { last += 0.35 * (Math.random() * 2 - 1 - last); d[i] = last * (1 - i / n) ** 4; }
    }
    return b;
  }

  async load(url) {
    if (!this.buffers.has(url)) {
      const job = fetch(url).then(r => { if (!r.ok) throw new Error(`${r.status} ${url}`); return r.arrayBuffer(); })
        .then(b => this.ctx.decodeAudioData(b));
      job.catch(() => this.buffers.delete(url));
      this.buffers.set(url, job);
    }
    return this.buffers.get(url);
  }

  /** Change the voices. Only those that can be heard are downloaded. */
  setPlace(species) {
    this.clear();
    this.run++;
    // A decoded sound weighs about 7 MB: forget those of the place left behind.
    const kept = new Set(species.map(s => s.audio));
    for (const url of this.buffers.keys()) if (!kept.has(url)) this.buffers.delete(url);
    this.voices = species.map((s, i) => {
      const { pan, distance } = position(i, species.length), { ctx } = this;
      const level = ctx.createGain(), far = ctx.createBiquadFilter(), side = ctx.createStereoPanner(), wet = ctx.createGain();
      level.gain.value = 0;
      far.type = "lowpass"; far.frequency.value = 12000 - 7500 * distance;
      side.pan.value = pan; wet.gain.value = 0.15 + 0.5 * distance;
      level.connect(far).connect(side).connect(this.master);
      side.connect(wet).connect(this.air);
      return { s, i, level, distance, amount: 0, muted: false, active: false, timer: 0, source: null, nodes: [level, far, side, wet] };
    });
  }

  setLevels(amounts) {
    for (const v of this.voices) {
      v.amount = amounts[v.i];
      const on = v.amount >= AUDIBLE && !v.muted;
      const back = v.s.group === "insect" ? 0.45 : 1; // cicadas never stop: keep them behind
      const gain = on ? back * Math.sqrt(v.amount) * (1 - 0.7 * v.distance) : 0;
      v.level.gain.setTargetAtTime(gain, this.ctx.currentTime, 0.5);
      if (on && !v.active) { v.active = true; this.next(v, Math.random() * (v.i ? 6 : 0.5)); }
      if (!on && v.active) this.hush(v);
    }
  }

  mute(i, muted) { this.voices[i].muted = muted; this.setLevels(this.voices.map(v => v.amount)); }

  next(v, seconds) {
    clearTimeout(v.timer);
    const run = this.run;
    v.timer = setTimeout(async () => {
      let buffer;
      try { buffer = await this.load(v.s.audio); } catch { this.onVoice(v.i, "error"); v.active = false; return; }
      if (run !== this.run || !v.active || v.source) return;
      const src = v.source = this.ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(v.level);
      src.onended = () => {
        if (v.source !== src) return;
        v.source = null;
        this.onVoice(v.i, "rest");
        if (v.active) this.next(v, pause(v.amount));
      };
      src.start();
      this.onVoice(v.i, "sing");
    }, seconds * 1000);
  }

  hush(v) {
    v.active = false;
    clearTimeout(v.timer);
    const src = v.source;
    v.source = null;
    if (src) { src.stop(this.ctx.currentTime + 2); this.onVoice(v.i, "rest"); }
  }

  clear() {
    for (const v of this.voices) {
      this.hush(v);
      v.level.gain.setTargetAtTime(0, this.ctx.currentTime, 0.3);
      setTimeout(() => v.nodes.forEach(n => n.disconnect()), 2500);
    }
    this.voices = [];
  }

  play() { this.master.gain.setTargetAtTime(1.6, this.ctx.currentTime, 0.8); }
  stop() { this.clear(); this.run++; this.master.gain.setTargetAtTime(0, this.ctx.currentTime, 0.3); }
}
