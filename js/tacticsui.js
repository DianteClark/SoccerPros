// Touch controls for the turn-based match: tap a player, then a square (move / dribble) or a team-mate (pass);
// odds are shown on the pitch before anything is committed. Drag to look around. End Turn hands over.
import { LEN, WID } from './engine.js';

const PX = 16, PY = 12, M = 70;
const sx = x => M + x * PX, sy = y => M + y * PY;
const pct = p => Math.round(p * 100) + '%';
const col = p => p >= 0.7 ? '#3ecf6e' : p >= 0.45 ? '#f2c230' : '#e5484d';

export class TacticsUI {
  constructor(lm, side, host) {
    this.lm = lm; this.E = lm.E; this.side = side; this.sel = null; this.mode = null; this.t = 0;
    lm.overlayUnder = (g, ox, oy) => this.drawUnder(g, ox, oy);
    lm.overlayOver = (g, ox, oy) => this.drawOver(g, ox, oy);
    // ---- the order bar
    const bar = this.bar = document.createElement('div'); bar.className = 'tacbar';
    const mk = (label, cls, fn) => { const b = document.createElement('button'); b.className = 'small ' + cls; b.textContent = label; b.onclick = e => { e.stopPropagation(); fn(); }; bar.append(b); return b; };
    this.info = document.createElement('div'); this.info.className = 'tacinfo'; bar.append(this.info);
    this.bPass = mk('Pass', '', () => this.setMode('pass'));
    this.bLong = mk('Long ball', '', () => this.setMode('long'));
    this.bShoot = mk('Shoot', 'hot', () => { if (this.sel && this.E.orderShoot(this.sel)) this.clear(); });
    this.bTackle = mk('Tackle', 'hot', () => { if (this.sel && this.E.orderTackle(this.sel)) this.clear(); });
    this.bCancel = mk('✕', '', () => this.clear());
    this.bZoom = mk('🔍', '', () => { lm.planZoom = lm.planZoom < 0.999 ? 1 : 0.62; this.bZoom.classList.toggle('on', lm.planZoom < 1); });
    this.bEnd = mk('End turn ▶', 'primary', () => { this.clear(); this.E.endTurn(); });
    lm.planZoom = 0.62; this.bZoom.classList.add('on');
    host.append(bar);
    this.tip = document.createElement('div'); this.tip.className = 'tactip'; host.append(this.tip);
    // ---- touch: tap selects / orders, drag pans the camera
    const cv = lm.cv; let down = null;
    cv.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, cam: { ...(lm.camAim || { x: lm.cam.x, y: lm.cam.y }) }, moved: false }; });
    cv.addEventListener('pointermove', e => {
      if (!down || !this.planning()) return;
      const r = cv.getBoundingClientRect(), k = lm.VW / r.width / (lm.zoOut || 1);
      const dx = (e.clientX - down.x) * k, dy = (e.clientY - down.y) * k;
      if (Math.abs(dx) + Math.abs(dy) > 10) down.moved = true;
      if (down.moved) lm.camAim = { x: clampv(down.cam.x - dx / PX, 0, LEN), y: clampv(down.cam.y - dy / PY, 0, WID) };
    });
    cv.addEventListener('pointerup', e => {
      const d = down; down = null; if (!d || d.moved || !this.planning()) return;
      const r = cv.getBoundingClientRect(), k = lm.VW / r.width / (lm.zoOut || 1), [ox, oy] = lm.lastO || [0, 0];
      const wx = ((e.clientX - r.left) * k + ox - M) / PX, wy = ((e.clientY - r.top) * k + oy - M) / PY;
      this.tap(wx, wy);
    });
    this.wasPlanning = false;
    this.tick = setInterval(() => this.refresh(), 120);
  }
  destroy() { clearInterval(this.tick); this.bar.remove(); this.tip.remove(); this.lm.overlayUnder = this.lm.overlayOver = null; }
  planning() { const E = this.E; return !E.done && E.turn && E.turn.side === this.side && !E.turn.ended && !E.busy(); }
  setMode(m) { this.mode = this.mode === m ? null : m; this.refresh(); }
  clear() { this.sel = null; this.mode = null; this.refresh(); }

  tap(wx, wy) {
    const E = this.E, [c, r] = E.cellOf(wx, wy), at = E.at(c, r);
    if (this.mode === 'pass' || this.mode === 'long') {
      if (at && at.side === this.side && at !== this.sel) { if (E.orderPass(this.sel, at, this.mode === 'long')) this.clear(); }
      else this.mode = null;
      return this.refresh();
    }
    if (at && at.side === this.side) {
      this.sel = (this.sel === at) ? null : at; this.mode = null;
      return this.refresh();
    }
    if (this.sel && E.canMove(this.sel) && E.reach(this.sel).some(q => q[0] === c && q[1] === r)) {
      const pl = this.sel;
      if (E.orderMove(pl, c, r)) { this.sel = E.hold === pl && !pl.acted ? pl : null; }
      return this.refresh();
    }
    if (at && this.sel && at === E.hold && E.cdist(this.sel, at) <= 1 && !this.sel.acted) { if (E.orderTackle(this.sel)) this.clear(); return; }
    this.clear();
  }

  refresh() {
    const E = this.E, lm = this.lm, plan = this.planning();
    // the camera: free while planning (starts on the ball), following the play otherwise
    const was = this.wasPlanning; this.wasPlanning = plan;
    if (plan && !was) { const h = E.hold || E.ball; lm.camAim = { x: h.x, y: h.y }; lm.freeCam = true; }
    if (!plan && was) { lm.freeCam = false; this.sel = null; this.mode = null; }
    this.bar.classList.toggle('off', !plan);
    const half = E.half === 1 ? '1st' : '2nd', n = E.turnsPerHalf * 2, k = (E.turnNo % n) + 1;
    this.info.textContent = E.done ? 'Full-time' : plan ? `Your turn · ${half} half ${Math.ceil(k / 2)}/${E.turnsPerHalf}` : E.turn && E.turn.side !== this.side ? 'Opponent’s turn…' : '…';
    const s = this.sel, carrier = s && E.hold === s;
    const show = (b, on) => { b.style.display = on ? '' : 'none'; };
    show(this.bPass, plan && carrier && !s.acted); show(this.bLong, plan && carrier && !s.acted);
    show(this.bShoot, plan && carrier && !s.acted);
    show(this.bTackle, plan && s && E.hold && E.hold.side !== this.side && !s.acted && E.cdist(s, E.hold) <= 1);
    show(this.bCancel, plan && !!s); show(this.bEnd, plan);
    this.bPass.classList.toggle('on', this.mode === 'pass'); this.bLong.classList.toggle('on', this.mode === 'long');
    if (carrier && plan) { const so = E.shotOdds(s); this.bShoot.textContent = `Shoot ${pct(so.p)}`; }
    if (plan && s && this.bTackle.style.display === '') { const od = E.duelOdds(E.hold, s, true); this.bTackle.textContent = `Tackle ${pct(1 - od.keep)}`; }
    // a line of help for whoever is new to it
    this.tip.textContent = !plan ? '' : this.mode ? 'Tap a team-mate to play it to him' : !s ? 'Tap a player. Drag to look around.'
      : carrier ? (s.moved ? 'Pass, long ball or shoot — or end the turn' : 'Tap a square to dribble, or pass / shoot') : s.moved || s.acted ? 'He has his orders' : 'Tap a square to move him';
  }

  // ---- drawing (world pixels, under the players and over them)
  cellRect(c, r, ox, oy) { const E = this.E, x0 = sx(c * E.cw) - ox, y0 = sy(r * E.ch) - oy; return [x0, y0, E.cw * PX, E.ch * PY]; }
  drawUnder(g, ox, oy) {
    const E = this.E; this.t += 1 / 60;
    if (!this.planning()) return;
    g.save();
    // the grid, faint
    g.strokeStyle = 'rgba(255,255,255,0.10)'; g.lineWidth = 1;
    for (let c = 0; c <= E.C; c++) { const x = Math.round(sx(c * E.cw) - ox) + 0.5; g.beginPath(); g.moveTo(x, sy(0) - oy); g.lineTo(x, sy(WID) - oy); g.stroke(); }
    for (let r = 0; r <= E.R; r++) { const y = Math.round(sy(r * E.ch) - oy) + 0.5; g.beginPath(); g.moveTo(sx(0) - ox, y); g.lineTo(sx(LEN) - ox, y); g.stroke(); }
    const s = this.sel;
    // who still has orders this turn
    for (const p of E.players) if (p.side === this.side && !p.moved && !p.acted) {
      const [x, y, w, h] = this.cellRect(p.c, p.r, ox, oy);
      g.fillStyle = 'rgba(90,170,255,0.10)'; g.fillRect(x + 1, y + 1, w - 2, h - 2);
    }
    if (s) {
      const [x, y, w, h] = this.cellRect(s.c, s.r, ox, oy);
      g.strokeStyle = '#ffe14d'; g.lineWidth = 2; g.strokeRect(x + 1, y + 1, w - 2, h - 2);
      if (E.canMove(s) && !this.mode) {
        const carrier = E.hold === s;
        for (const [c, r] of E.reach(s)) {
          const [cx, cy, cw, chh] = this.cellRect(c, r, ox, oy);
          let p = 1;
          if (carrier) p = E.dribbleRisk(s, E.pathTo(s, c, r)).keep;
          g.fillStyle = carrier ? hexA(col(p), 0.28) : 'rgba(90,170,255,0.28)';
          g.fillRect(cx + 2, cy + 2, cw - 4, chh - 4);
        }
      }
      // opponents' reach around the carrier: where a challenge comes from
      if (E.hold === s && !this.mode) for (const o of E.opps(s)) {
        if (o.gk) continue; const [cx, cy, cw, chh] = this.cellRect(o.c, o.r, ox, oy);
        g.strokeStyle = 'rgba(229,72,77,0.55)'; g.lineWidth = 1; g.strokeRect(cx - cw + 3, cy - chh + 3, cw * 3 - 6, chh * 3 - 6);
      }
    }
    g.restore();
  }
  drawOver(g, ox, oy) {
    const E = this.E; if (!this.planning()) return;
    const s = this.sel; g.save();
    g.font = Math.round(8 / (this.lm.zoOut || 1)) + 'px BoldPixels, monospace'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const zf = 1 / (this.lm.zoOut || 1); const label = (text, x, y, c) => { const w = g.measureText(text).width + 6; g.fillStyle = 'rgba(8,12,20,0.8)'; g.fillRect(Math.round(x - w / 2), Math.round(y - 6 * zf), w, Math.round(12 * zf)); g.fillStyle = c; g.fillText(text, Math.round(x), Math.round(y) + 1); };
    if (s && E.hold === s && (this.mode === 'pass' || this.mode === 'long')) {
      for (const m of E.mates(s)) {
        const od = E.passOdds(s, m, this.mode === 'long');
        const x0 = sx(s.x) - ox, y0 = sy(s.y) - oy, x1 = sx(m.x) - ox, y1 = sy(m.y) - oy;
        g.strokeStyle = hexA(col(od.p), 0.6); g.lineWidth = 1; g.setLineDash(this.mode === 'long' ? [4, 3] : []);
        g.beginPath(); g.moveTo(x0, y0 - 4); g.lineTo(x1, y1 - 4); g.stroke(); g.setLineDash([]);
        label(pct(od.p), x1, y1 - 34, col(od.p));
      }
    } else if (s && E.hold === s && E.canMove(s)) {
      for (const [c, r] of E.reach(s)) {
        const p = E.dribbleRisk(s, E.pathTo(s, c, r)).keep; if (p > 0.99) continue;
        const [cx, cy, cw, chh] = this.cellRect(c, r, ox, oy); label(pct(p), cx + cw / 2, cy + chh / 2, col(p));
      }
    }
    // the ball carrier's marker
    if (E.hold) { const h = E.hold, x = sx(h.x) - ox, y = sy(h.y) - oy - 40 + Math.sin(this.t * 5) * 1.5; g.fillStyle = h.side === this.side ? '#ffe14d' : '#e5484d'; g.beginPath(); g.moveTo(x - 4, y); g.lineTo(x + 4, y); g.lineTo(x, y + 5); g.fill(); }
    g.restore();
  }
}

function clampv(v, a, b) { return Math.max(a, Math.min(b, v)); }
function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; }
