// Match viewer: plays a simulated match back on a scrolling pitch with live sprites and highlight moves.
import { atlas, composeFrame, dirFromVec } from './sprites.js';
import { FORMATIONS, MOVE_CAT, prettyMove } from './data.js';
import { xi } from './sim.js';

const PX = 16, PY = 12;               // pixels per metre (y squashed for the 3/4 view)
const LEN = 105, WID = 68, M = 70;    // pitch size (m), margin (px)
const VW = 960, VH = 540;
const CELEB = ['knee_slide', 'jump_fist_pump', 'airplane_run', 'backflip'];

const sx = x => M + x * PX, sy = y => M + y * PY;

function drawPitch() {
  const c = document.createElement('canvas');
  c.width = LEN * PX + 2 * M; c.height = WID * PY + 2 * M;
  const g = c.getContext('2d');
  g.fillStyle = '#2a6e2e'; g.fillRect(0, 0, c.width, c.height);
  for (let i = 0; i < 14; i++) { g.fillStyle = i % 2 ? '#3a8f3c' : '#348537'; g.fillRect(sx(i * LEN / 14), sy(0), LEN * PX / 14 + 1, WID * PY); }
  // subtle grass noise
  for (let k = 0; k < 9000; k++) { const x = Math.random() * c.width, y = Math.random() * c.height; g.fillStyle = Math.random() < 0.5 ? '#ffffff0d' : '#0000000d'; g.fillRect(x | 0, y | 0, 1, 1); }
  g.strokeStyle = '#eef6ee'; g.lineWidth = 2;
  g.strokeRect(sx(0), sy(0), LEN * PX, WID * PY);
  g.beginPath(); g.moveTo(sx(LEN / 2), sy(0)); g.lineTo(sx(LEN / 2), sy(WID)); g.stroke();
  g.beginPath(); g.ellipse(sx(LEN / 2), sy(WID / 2), 9.15 * PX, 9.15 * PY, 0, 0, Math.PI * 2); g.stroke();
  g.fillStyle = '#eef6ee'; g.fillRect(sx(LEN / 2) - 2, sy(WID / 2) - 2, 4, 4);
  for (const side of [0, 1]) {
    const x0 = side ? LEN - 16.5 : 0, x1 = side ? LEN - 5.5 : 0;
    g.strokeRect(sx(x0), sy(WID / 2 - 20.15), 16.5 * PX, 40.3 * PY);
    g.strokeRect(sx(x1), sy(WID / 2 - 9.16), 5.5 * PX, 18.32 * PY);
    const ps = side ? LEN - 11 : 11;
    g.fillRect(sx(ps) - 2, sy(WID / 2) - 2, 4, 4);
    g.beginPath(); g.ellipse(sx(ps), sy(WID / 2), 9.15 * PX, 9.15 * PY, 0, side ? Math.PI * 0.62 : -Math.PI * 0.38, side ? Math.PI * 1.38 : Math.PI * 0.38); g.stroke();
    // goal
    const gx = side ? sx(LEN) : sx(0) - 2.4 * PX;
    g.fillStyle = '#ffffff22'; g.fillRect(gx, sy(WID / 2 - 3.66), 2.4 * PX, 7.32 * PY);
    g.strokeStyle = '#ffffff55'; g.lineWidth = 1;
    for (let i = 1; i < 6; i++) { g.beginPath(); g.moveTo(gx + i * 2.4 * PX / 6, sy(WID / 2 - 3.66)); g.lineTo(gx + i * 2.4 * PX / 6, sy(WID / 2 + 3.66)); g.stroke(); }
    for (let i = 1; i < 8; i++) { g.beginPath(); g.moveTo(gx, sy(WID / 2 - 3.66) + i * 7.32 * PY / 8); g.lineTo(gx + 2.4 * PX, sy(WID / 2 - 3.66) + i * 7.32 * PY / 8); g.stroke(); }
    g.strokeStyle = '#ffffff'; g.lineWidth = 3;
    g.strokeRect(gx, sy(WID / 2 - 3.66), 2.4 * PX, 7.32 * PY);
    g.strokeStyle = '#eef6ee'; g.lineWidth = 2;
  }
  return c;
}

export class MatchView {
  constructor(canvas, home, away, result, { onEvent, onDone } = {}) {
    this.cv = canvas; canvas.width = VW; canvas.height = VH;
    this.g = canvas.getContext('2d'); this.g.imageSmoothingEnabled = false;
    this.home = home; this.away = away; this.res = result;
    this.onEvent = onEvent || (() => {}); this.onDone = onDone || (() => {});
    this.pitch = drawPitch();
    this.speed = 1; this.t = 0; this.min = 0; this.running = false;
    this.ready = new Map(); this.pending = new Set();
    this.ball = { x: LEN / 2, y: WID / 2, h: 0, from: null, to: null, t0: 0, dur: 0, carrier: null };
    this.cam = { x: LEN / 2, y: WID / 2 };
    this.queue = []; this.act = null; this.score = [0, 0]; this.highlight = null; this.banner = null;
    this.evByMin = {};
    for (const e of result.events) (this.evByMin[e.min] = this.evByMin[e.min] || []).push(e);
    this.players = [];
    for (const [side, t] of [[0, home], [1, away]]) {
      const F = FORMATIONS[t.formation];
      for (const s of xi(t)) {
        const [fx, fy] = F[s.slot];
        this.players.push({ p: s.p, team: t, side, role: s.role, fx, fy, x: 0, y: 0, vx: 0, vy: 0, dir: side ? 'W' : 'E', frame: Math.random() * 8, hidden: false });
      }
    }
    this.kickoffPositions();
    this.possession = 0;
  }

  async preload(progress) {
    this.base = { idle: await atlas('base', 'idle'), run: await atlas('base', 'run') };
    const moves = new Set(CELEB);
    for (const e of this.res.events) if (e.move) moves.add(e.move);
    this.moves = {};
    for (const m of moves) {
      const cat = MOVE_CAT[m] || (CELEB.includes(m) ? 'celebrations' : null);
      if (cat) this.moves[m] = await atlas(cat, m);
    }
    // warm the run/idle frames for every player
    let n = 0;
    const total = this.players.length * 8;
    for (const pl of this.players) {
      const cast = { main: { player: pl.p, team: pl.team }, main_keeper: { player: pl.p, team: pl.team } };
      for (const d of ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE']) {
        for (let f = 0; f < this.base.run.frames; f++) this.req(this.base.run, d, f, cast);
        for (let f = 0; f < this.base.idle.frames; f++) this.req(this.base.idle, d, f, cast);
        await Promise.all([...this.pending].map(k => this.promises.get(k)));
        progress && progress(++n / total);
      }
    }
  }

  key(a, d, f, cast) { return `${a.base}|${d}|${f}|` + Object.entries(cast).map(([k, v]) => k + ':' + v.player.id).join(','); }
  req(a, d, f, cast) {
    if (!a) return null;
    const k = this.key(a, d, f, cast);
    if (this.ready.has(k)) return this.ready.get(k);
    if (!this.pending.has(k)) {
      this.pending.add(k);
      this.promises = this.promises || new Map();
      this.promises.set(k, composeFrame(a, d, f, cast).then(c => { this.ready.set(k, c); this.pending.delete(k); }));
    }
    return null;
  }

  kickoffPositions(conceded = null) {
    for (const pl of this.players) {
      const [x, y] = this.slotPos(pl, LEN / 2, false);
      pl.x = pl.side ? Math.max(x, LEN / 2 + 1.5) : Math.min(x, LEN / 2 - 1.5);
      pl.y = y;
    }
    this.ball = { x: LEN / 2, y: WID / 2, h: 0, from: null, to: null, carrier: null };
    const kick = this.players.find(pl => pl.side === (conceded ?? 0) && pl.role === 'ST') || this.players.find(pl => pl.side === (conceded ?? 0) && pl.role !== 'GK');
    if (kick) { kick.x = LEN / 2 - (kick.side ? -1 : 1); kick.y = WID / 2; this.ball.carrier = kick; }
  }

  slotPos(pl, ballX, attacking) {
    const depth = 3 + pl.fy * 88 + (attacking ? 8 : -2) + (ballX - LEN / 2) * 0.35;
    const x = pl.side ? LEN - depth : depth;
    const y = 5 + pl.fx * (WID - 10);
    return [Math.max(1, Math.min(LEN - 1, x)), y];
  }

  start() { this.running = true; this.last = performance.now(); this.minuteMs = 700; this.nextMin = 0; requestAnimationFrame(ts => this.loop(ts)); }
  stop() { this.running = false; }

  loop(ts) {
    if (!this.running) return;
    const dt = Math.min(60, ts - this.last) * this.speed; this.last = ts;
    this.update(dt);
    this.draw();
    requestAnimationFrame(t => this.loop(t));
  }

  // ---------------------------------------------------------------- script
  teamPlayers(side) { return this.players.filter(p => p.side === side); }
  byId(id) { return this.players.find(p => p.p.id === id); }
  goalPos(side) { return side === 0 ? [LEN, WID / 2] : [0, WID / 2]; }

  enqueueMinute(min) {
    const evs = this.evByMin[min] || [];
    if (!evs.length) {
      const side = Math.random() < 0.5 ? 0 : 1;
      const mates = this.teamPlayers(side).filter(p => p.role !== 'GK');
      this.queue.push({ k: 'pass', to: mates[Math.floor(Math.random() * mates.length)], side, dur: 650 });
      return;
    }
    for (const e of evs) {
      if (['kickoff', 'halftime', 'fulltime'].includes(e.type)) { this.queue.push({ k: 'text', e, dur: e.type === 'kickoff' ? 300 : 900 }); continue; }
      const pl = this.byId(e.player);
      if (!pl) continue;
      if (e.type === 'build' || e.type === 'pass') this.queue.push({ k: 'pass', to: e.type === 'pass' ? this.byId(e.to) : pl, side: pl.side, dur: 600, e });
      else if (e.type === 'dribble' || e.type === 'tackle') this.queue.push({ k: 'move', pl, e, victim: this.byId(e.victim) });
      else if (e.type === 'shot') this.queue.push({ k: 'move', pl, e, shot: true });
      else if (e.type === 'goal') this.queue.push({ k: 'goal', pl, e });
      else if (e.type === 'save') this.queue.push({ k: 'save', pl, e });
      else if (e.type === 'miss') this.queue.push({ k: 'miss', pl, e });
    }
  }

  begin(a) {
    this.act = a; a.t = 0;
    if (a.e && a.e.text) this.onEvent(a.e);
    if (a.k === 'text') { this.banner = { text: a.e.text, t: 0, dur: 1400 }; this.onEvent(a.e); }
    if (a.k === 'pass' && a.to) {
      const from = this.ball.carrier;
      this.possession = a.side;
      this.ball.from = [this.ball.x, this.ball.y]; this.ball.to = a.to; this.ball.carrier = null; this.ball.t0 = 0; a.dur = a.dur || 600;
      if (from && a.e && a.e.move && this.moves[a.e.move] && a.e.type === 'pass' && Math.random() < 0.5) this.startHighlight(from, a.e.move, a.to);
    }
    if (a.k === 'move') {
      const mv = a.e.move && this.moves[a.e.move];
      this.ball.carrier = a.e.type === 'tackle' ? a.pl : a.pl;
      if (a.e.type === 'tackle' && a.victim) { a.pl.x = a.victim.x + (a.pl.side ? 2 : -2); a.pl.y = a.victim.y; }
      if (mv) this.startHighlight(a.pl, a.e.move, a.victim);
      a.dur = mv ? mv.durations.reduce((x, y) => x + y, 0) : 500;
      if (a.shot) { this.ball.carrier = null; }
    }
    if (a.k === 'goal' || a.k === 'save' || a.k === 'miss') {
      const shooter = a.k === 'save' ? this.byId(a.e.shooter) : a.pl;
      const [gx, gy] = this.goalPos(shooter ? shooter.side : 0);
      const ty = a.k === 'miss' ? gy + (Math.random() < 0.5 ? -6 : 6) : gy + (Math.random() - 0.5) * 5;
      this.ball.from = [this.ball.x, this.ball.y]; this.ball.to = { x: gx, y: ty, fixed: true }; this.ball.t0 = 0; this.ball.carrier = null;
      a.dur = 500;
      if (a.k === 'save') {
        const gk = a.pl;
        this.ball.to = { x: gk.x + (gk.side ? -1 : 1), y: gk.y, fixed: true };
        if (a.e.move && this.moves[a.e.move]) { this.startHighlight(gk, a.e.move, shooter, true); a.dur = Math.max(600, this.highlight.total); }
      }
    }
  }

  startHighlight(pl, move, other, keeperMain = false) {
    const a = this.moves[move];
    if (!a) return;
    const goal = this.goalPos(pl.side);
    let dir = dirFromVec(goal[0] - pl.x, (goal[1] - pl.y) * 0.6);
    if (MOVE_CAT[move] === 'keeper') dir = pl.side ? 'W' : 'E';
    const cast = { main: { player: pl.p, team: pl.team }, main_keeper: { player: pl.p, team: pl.team } };
    const opps = this.teamPlayers(1 - pl.side);
    const near = (other && other.side !== pl.side) ? other : opps.filter(o => o.role !== 'GK').sort((a1, b1) => ((a1.x - pl.x) ** 2 + (a1.y - pl.y) ** 2) - ((b1.x - pl.x) ** 2 + (b1.y - pl.y) ** 2))[0];
    const hidden = [pl];
    for (const id of a.actors) {
      if (id.startsWith('opp')) { const o = id === 'opp1' ? near : opps[(+id.slice(3)) % opps.length]; if (o) { cast[id] = { player: o.p, team: o.team }; hidden.push(o); } }
      if (id.startsWith('keeper')) { const k = opps.find(o => o.role === 'GK'); if (k) { cast[id] = { player: k.p, team: k.team }; hidden.push(k); } }
      if (id.startsWith('mate')) { const m = this.teamPlayers(pl.side).filter(x => x !== pl && x.role !== 'GK')[0]; if (m) cast[id] = { player: m.p, team: m.team }; }
    }
    for (const h of hidden) h.hidden = true;
    this.highlight = { a, pl, dir, cast, f: 0, ft: 0, hidden, total: a.durations.reduce((x, y) => x + y, 0), name: prettyMove(move) };
    for (let f = 0; f < a.frames; f++) this.req(a, dir, f, cast);
  }

  endAct() {
    const a = this.act;
    if (a && (a.k === 'goal')) {
      const side = a.pl.side;
      this.score[side]++;
      this.banner = { text: 'GOAL!', t: 0, dur: 1800, big: true };
      const cel = this.moves[CELEB[Math.floor(Math.random() * CELEB.length)]];
      this.queue.unshift({ k: 'celebrate', pl: a.pl, a: cel, dur: cel ? cel.durations.reduce((x, y) => x + y, 0) + 300 : 1200 });
    }
    if (a && a.k === 'celebrate') this.kickoffPositions(1 - a.pl.side);
    if (a && a.k === 'save') this.ball.carrier = a.pl;
    if (a && a.k === 'miss') { const gk = this.teamPlayers(1 - a.pl.side).find(p => p.role === 'GK'); this.ball.carrier = gk; this.ball.x = gk.x; this.ball.y = gk.y; }
    this.act = null;
  }

  update(dt) {
    this.t += dt;
    // advance the match clock when idle
    if (!this.act && !this.queue.length && !this.highlight) {
      if (this.min > 90) { if (!this.doneFired) { this.doneFired = true; this.onDone(); } return; }
      this.enqueueMinute(this.min++);
    }
    if (!this.act && this.queue.length && !this.highlight) this.begin(this.queue.shift());
    if (this.act) {
      this.act.t += dt;
      if (this.act.k === 'celebrate' && !this.highlight && this.act.a && this.act.t < 50) {
        const pl = this.act.pl; const cast = { main: { player: pl.p, team: pl.team } };
        this.highlight = { a: this.act.a, pl, dir: pl.side ? 'SW' : 'SE', cast, f: 0, ft: 0, hidden: [pl], total: this.act.dur, name: '' };
      }
      if (this.act.t >= (this.act.dur || 600) && !this.highlight) this.endAct();
    }
    if (this.highlight) {
      const h = this.highlight;
      h.ft += dt;
      while (h.f < h.a.frames && h.ft >= h.a.durations[h.f]) { h.ft -= h.a.durations[h.f]; h.f++; }
      if (h.f >= h.a.frames) { for (const p of h.hidden) p.hidden = false; this.highlight = null; }
    }
    if (this.banner) { this.banner.t += dt; if (this.banner.t > this.banner.dur) this.banner = null; }
    // ball
    const b = this.ball;
    if (b.to) {
      b.t0 += dt;
      const tx = b.to.fixed ? b.to.x : b.to.x, ty = b.to.y;
      const d = Math.hypot(tx - b.from[0], ty - b.from[1]);
      const k = Math.min(1, b.t0 / Math.max(250, d * 22));
      b.x = b.from[0] + (tx - b.from[0]) * k; b.y = b.from[1] + (ty - b.from[1]) * k;
      b.h = Math.sin(k * Math.PI) * Math.min(4, d * 0.08);
      if (k >= 1) { if (!b.to.fixed) b.carrier = b.to; b.to = null; b.h = 0; }
    } else if (b.carrier) {
      const c = b.carrier, f = c.side ? -0.9 : 0.9;
      b.x = c.x + f; b.y = c.y + 0.4; b.h = 0;
    }
    // players
    const att = this.possession;
    for (const pl of this.players) {
      let [tx, ty] = this.slotPos(pl, b.x, pl.side === att);
      if (pl.role === 'GK') { tx = pl.side ? LEN - 2 : 2; ty = WID / 2 + (b.y - WID / 2) * 0.12; }
      if (b.carrier === pl) { const [gx, gy] = this.goalPos(pl.side); tx = pl.x + (gx - pl.x) * 0.15; ty = pl.y + (gy - pl.y) * 0.1; }
      else if (pl.side !== att && pl.role !== 'GK') {
        const dd = Math.hypot(b.x - pl.x, b.y - pl.y);
        if (dd < 14) { tx = tx * 0.5 + b.x * 0.5; ty = ty * 0.5 + b.y * 0.5; }
      }
      tx += Math.sin((this.t / 900) + pl.p.id) * 1.2; ty += Math.cos((this.t / 1100) + pl.p.id * 1.7) * 1.2;
      const dx = tx - pl.x, dy = ty - pl.y, dist = Math.hypot(dx, dy);
      const sp = (4.5 + pl.p.stats.speed / 25 || 6) * dt / 1000;
      if (dist > 0.4) { pl.x += dx / dist * Math.min(sp, dist); pl.y += dy / dist * Math.min(sp, dist); pl.dir = dirFromVec(dx * PX, dy * PY); pl.moving = true; }
      else { pl.moving = false; pl.dir = dirFromVec((b.x - pl.x) * PX, (b.y - pl.y) * PY); }
      pl.frame += dt / (pl.moving ? 75 : 240);
    }
    // camera
    this.cam.x += ((this.highlight ? this.highlight.pl.x : b.x) - this.cam.x) * Math.min(1, dt / 400);
    this.cam.y += ((this.highlight ? this.highlight.pl.y : b.y) - this.cam.y) * Math.min(1, dt / 400);
  }

  draw() {
    const g = this.g;
    const ox = Math.round(Math.max(0, Math.min(this.pitch.width - VW, sx(this.cam.x) - VW / 2)));
    const oy = Math.round(Math.max(0, Math.min(this.pitch.height - VH, sy(this.cam.y) - VH / 2)));
    g.drawImage(this.pitch, -ox, -oy);
    const items = [];
    for (const pl of this.players) if (!pl.hidden) items.push({ y: pl.y, pl });
    if (this.highlight) items.push({ y: this.highlight.pl.y, hl: this.highlight });
    items.sort((a, b) => a.y - b.y);
    for (const it of items) {
      if (it.pl) {
        const pl = it.pl, a = pl.moving ? this.base.run : this.base.idle;
        const f = Math.floor(pl.frame) % a.frames;
        const cast = { main: { player: pl.p, team: pl.team }, main_keeper: { player: pl.p, team: pl.team } };
        const img = this.req(a, pl.dir, f, cast);
        const o = a.origin[pl.dir];
        g.fillStyle = '#00000044'; g.beginPath(); g.ellipse(sx(pl.x) - ox, sy(pl.y) - oy, 9, 3.5, 0, 0, Math.PI * 2); g.fill();
        if (img) g.drawImage(img, Math.round(sx(pl.x) - ox - o[0]), Math.round(sy(pl.y) - oy - o[1]));
      } else {
        const h = it.hl, a = h.a, o = a.origin[h.dir];
        const img = this.req(a, h.dir, Math.min(h.f, a.frames - 1), h.cast);
        if (img) g.drawImage(img, Math.round(sx(h.pl.x) - ox - o[0]), Math.round(sy(h.pl.y) - oy - o[1]));
      }
    }
    // ball (hidden while a highlight shows its own ball)
    if (!this.highlight) {
      const b = this.ball, X = sx(b.x) - ox, Y = sy(b.y) - oy;
      g.fillStyle = '#00000055'; g.beginPath(); g.ellipse(X, Y + 1, 4, 1.6, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(X, Y - 3 - b.h * PY, 3.4, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#111'; g.fillRect(Math.round(X) - 1, Math.round(Y - 4 - b.h * PY), 2, 2);
    }
    // HUD
    g.fillStyle = '#0b0f14cc'; g.fillRect(10, 10, 330, 34);
    g.font = 'bold 16px ui-monospace, monospace'; g.fillStyle = '#fff';
    g.fillText(`${this.home.short} ${this.score[0]} - ${this.score[1]} ${this.away.short}`, 22, 33);
    g.fillStyle = '#f2c230'; g.fillText(`${Math.min(90, this.min)}'`, 270, 33);
    if (this.highlight && this.highlight.name) {
      g.fillStyle = '#0b0f14cc'; g.fillRect(VW / 2 - 160, VH - 52, 320, 32);
      g.fillStyle = '#cbbcff'; g.textAlign = 'center'; g.fillText(this.highlight.name.toUpperCase() + '!', VW / 2, VH - 30); g.textAlign = 'left';
    }
    if (this.banner) {
      const big = this.banner.big;
      g.font = `bold ${big ? 64 : 22}px ui-monospace, monospace`; g.textAlign = 'center';
      g.fillStyle = '#000a'; g.fillText(this.banner.text, VW / 2 + 3, VH / 2 + 3);
      g.fillStyle = big ? '#f2c230' : '#fff'; g.fillText(this.banner.text, VW / 2, VH / 2);
      g.textAlign = 'left';
    }
  }
}
