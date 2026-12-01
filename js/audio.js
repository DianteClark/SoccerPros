// Procedural match audio (WebAudio, no files): crowd bed, whistles, kicks, roars and groans.
export class MatchAudio {
  constructor() {
    this.ctx = null; this.muted = false;
    try { this.muted = localStorage.getItem('soccerpros-muted') === '1'; } catch (e) { /* private mode */ }
  }
  // must be called from a user gesture (the Kick off button)
  start() {
    if (this.ctx) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    const ctx = this.ctx = new AC();
    this.master = ctx.createGain(); this.master.gain.value = this.muted ? 0 : 0.9; this.master.connect(ctx.destination);
    // shared noise buffer
    const len = ctx.sampleRate * 2, buf = ctx.createBuffer(1, len, ctx.sampleRate), d = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; }   // brown-ish
    this.noise = buf;
    const wbuf = ctx.createBuffer(1, len, ctx.sampleRate), wd = wbuf.getChannelData(0);
    for (let i = 0; i < len; i++) wd[i] = Math.random() * 2 - 1;
    this.white = wbuf;
    // crowd bed: looping noise through a band-pass, level follows excitement
    const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
    const bp = this.bedFilter = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 520; bp.Q.value = 0.7;
    const g = this.bed = ctx.createGain(); g.gain.value = 0.0;
    src.connect(bp); bp.connect(g); g.connect(this.master); src.start();
    g.gain.setTargetAtTime(0.16, ctx.currentTime, 1.5);
  }
  setMuted(m) {
    this.muted = m;
    try { localStorage.setItem('soccerpros-muted', m ? '1' : '0'); } catch (e) { /* ignore */ }
    if (this.ctx) this.master.gain.setTargetAtTime(m ? 0 : 0.9, this.ctx.currentTime, 0.05);
  }
  stop() { if (this.ctx) { try { this.ctx.close(); } catch (e) { /* ignore */ } this.ctx = null; } }
  suspend(on) { if (this.ctx) on ? this.ctx.suspend() : this.ctx.resume(); }

  // 0..1: how close the ball is to a goal / how lively it is
  tension(k) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime;
    this.bed.gain.setTargetAtTime(0.13 + k * 0.12, t, 0.8);
    this.bedFilter.frequency.setTargetAtTime(480 + k * 380, t, 0.8);
  }

  burst(dur, freq, q, gain, attack = 0.005, type = 'bandpass', white = false) {
    const ctx = this.ctx, t = ctx.currentTime;
    const s = ctx.createBufferSource(); s.buffer = white ? this.white : this.noise; s.loop = true;
    const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    s.connect(f); f.connect(g); g.connect(this.master);
    s.start(t, Math.random()); s.stop(t + dur + 0.05);
    return f;
  }
  kick(power = 1) {
    if (!this.ctx) return;
    const ctx = this.ctx, t = ctx.currentTime;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sine'; o.frequency.setValueAtTime(150, t); o.frequency.exponentialRampToValueAtTime(55, t + 0.09);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.25 * power, t + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.12);
    o.connect(g); g.connect(this.master); o.start(t); o.stop(t + 0.15);
    this.burst(0.05, 1800, 1, 0.06 * power, 0.002, 'bandpass', true);
  }
  whistle(kind = 'short') {
    if (!this.ctx) return;
    const ctx = this.ctx;
    const peep = (at, dur) => {
      const t = ctx.currentTime + at;
      const o = ctx.createOscillator(), lfo = ctx.createOscillator(), lg = ctx.createGain(), g = ctx.createGain();
      o.type = 'square'; o.frequency.value = 2650; lfo.frequency.value = 34; lg.gain.value = 70;
      lfo.connect(lg); lg.connect(o.frequency);
      const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 2700; f.Q.value = 6;
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.09, t + 0.02); g.gain.setValueAtTime(0.09, t + dur - 0.04); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(f); f.connect(g); g.connect(this.master);
      o.start(t); lfo.start(t); o.stop(t + dur + 0.02); lfo.stop(t + dur + 0.02);
    };
    if (kind === 'long') { peep(0, 0.32); peep(0.42, 0.32); peep(0.84, 0.9); }
    else if (kind === 'double') { peep(0, 0.16); peep(0.24, 0.5); }
    else peep(0, 0.22);
  }
  roar() {   // goal!
    if (!this.ctx) return;
    const ctx = this.ctx, t = ctx.currentTime;
    for (const [fq, q, gn] of [[700, 0.6, 0.55], [1400, 1.2, 0.25], [350, 0.8, 0.35]]) {
      const s = ctx.createBufferSource(); s.buffer = this.noise; s.loop = true;
      const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = fq; f.Q.value = q;
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gn, t + 0.35); g.gain.setValueAtTime(gn, t + 1.6); g.gain.exponentialRampToValueAtTime(0.0001, t + 4.5);
      s.connect(f); f.connect(g); g.connect(this.master); s.start(t, Math.random()); s.stop(t + 4.6);
    }
    this.burst(0.35, 3000, 0.8, 0.05, 0.01, 'highpass', true);     // net ripple
  }
  ooh() {    // near miss / big save
    if (!this.ctx) return;
    const f = this.burst(1.6, 900, 1.4, 0.32, 0.18);
    f.frequency.setValueAtTime(900, this.ctx.currentTime);
    f.frequency.exponentialRampToValueAtTime(380, this.ctx.currentTime + 1.4);
  }
  cheer(k = 0.25) { if (this.ctx) this.burst(1.2, 800, 0.7, k, 0.12); }
}
