// The controls on screen: a floating stick on the left half, three buttons on the right, the Focus meter up top.
// Keyboard too: WASD / arrows to move, J = A, K = B (hold to charge), L = C.
import { LEN, WID, GOAL_W } from './engine.js';
import { Pad } from './arcade.js';

const PX = 16, PY = 12, M = 70;
const sx = x => M + x * PX, sy = y => M + y * PY;
const UI = 'assets/ui/v1/';

export class ArcadeUI {
  constructor(lm, side, host, perks = {}) {
    this.lm = lm; this.E = lm.E; this.side = side; this.host = host; this.t = 0;
    this.pad = new Pad(lm.E, side, perks); this.perks = perks; lm.arcade = true;
    lm.overlayUnder = (g, ox, oy) => this.drawUnder(g, ox, oy);
    lm.overlayOver = (g, ox, oy) => this.drawOver(g, ox, oy);
    const root = this.root = document.createElement('div'); root.className = 'arc';
    // the stick: appears where your thumb lands
    const zone = this.zone = document.createElement('div'); zone.className = 'arc-zone';
    const base = this.base = document.createElement('div'); base.className = 'arc-base';
    const knob = this.knob = document.createElement('div'); knob.className = 'arc-knob'; base.append(knob); zone.append(base);
    const btns = document.createElement('div'); btns.className = 'arc-btns';
    const mk = (key, cls) => { const b = document.createElement('button'); b.className = 'arc-btn ' + cls; b.dataset.k = key; const i = document.createElement('i'); const s = document.createElement('span'); b.append(i, s); btns.append(b); return b; };
    this.bC = mk('C', 'c'); this.bA = mk('A', 'a'); this.bB = mk('B', 'b');
    const top = document.createElement('div'); top.className = 'arc-top';
    this.meter = document.createElement('div'); this.meter.className = 'arc-focus'; this.meter.innerHTML = '<b>FOCUS</b><div><i></i></div>';
    top.append(this.meter);
    this.banner = document.createElement('div'); this.banner.className = 'arc-banner';
    root.append(zone, btns, top, this.banner);
    host.append(root);
    this.bind();
    { const im = new Image(); im.onload = () => { this.art = true; }; im.src = UI + 'btn_pass.png'; }
    this.seen = this.E.events.length;
    this.tick = setInterval(() => this.refresh(), 60);
    this.refresh();
  }
  destroy() { clearInterval(this.tick); this.root.remove(); window.removeEventListener('keydown', this.kd); window.removeEventListener('keyup', this.ku); this.lm.overlayUnder = this.lm.overlayOver = null; this.lm.focusSlow = 1; if (this.E.pad === this.pad) this.E.pad = null; }

  // ---------------------------------------------------------------- input
  bind() {
    const P = this.pad, zone = this.zone, base = this.base, knob = this.knob;
    let sid = null, cx = 0, cy = 0;
    const R = 46;
    const setStick = (dx, dy) => {
      const d = Math.hypot(dx, dy), k = d > R ? R / d : 1, m = Math.min(1, d / R);
      knob.style.transform = `translate(${dx * k}px, ${dy * k}px)`;
      // the pitch is drawn 16 px/m across and 12 down: the stick's screen direction is the pitch direction
      if (m < 0.12) P.stick = { x: 0, y: 0, m: 0 }; else { const ux = dx / d, uy = dy / d; P.stick = { x: ux * m, y: uy * m, m }; }
    };
    zone.addEventListener('pointerdown', e => {
      if (sid != null) return; sid = e.pointerId; zone.setPointerCapture(e.pointerId);
      const r = zone.getBoundingClientRect(); cx = e.clientX; cy = e.clientY;
      base.style.left = (cx - r.left) + 'px'; base.style.top = (cy - r.top) + 'px'; base.classList.add('on'); setStick(0, 0); e.preventDefault();
    });
    zone.addEventListener('pointermove', e => { if (e.pointerId !== sid) return; setStick(e.clientX - cx, e.clientY - cy); e.preventDefault(); });
    const up = e => { if (e.pointerId !== sid) return; sid = null; base.classList.remove('on'); knob.style.transform = ''; P.stick = { x: 0, y: 0, m: 0 }; };
    zone.addEventListener('pointerup', up); zone.addEventListener('pointercancel', up);
    // buttons: press / release (A's hold = lofted pass or contain; B's hold = charge)
    for (const b of [this.bA, this.bB, this.bC]) {
      b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture(e.pointerId); b.classList.add('down'); this.press(b.dataset.k); });
      const rel = e => { if (!b.classList.contains('down')) return; b.classList.remove('down'); this.release(b.dataset.k); };
      b.addEventListener('pointerup', rel); b.addEventListener('pointercancel', rel);
      b.addEventListener('contextmenu', e => e.preventDefault());
    }
    // keyboard
    const keys = new Set();
    const kstick = () => { let x = 0, y = 0; if (keys.has('a') || keys.has('arrowleft')) x--; if (keys.has('d') || keys.has('arrowright')) x++; if (keys.has('w') || keys.has('arrowup')) y--; if (keys.has('s') || keys.has('arrowdown')) y++; const d = Math.hypot(x, y); const sp = keys.has('shift') ? 1 : 0.8; P.stick = d ? { x: x / d * sp, y: y / d * sp, m: sp } : { x: 0, y: 0, m: 0 }; };
    const map = { j: 'A', k: 'B', ' ': 'B', l: 'C' };
    this.kd = e => { const k = e.key.toLowerCase(); if (e.repeat) return; if (map[k]) { this.press(map[k]); e.preventDefault(); return; } keys.add(k); kstick(); };
    this.ku = e => { const k = e.key.toLowerCase(); if (map[k]) { this.release(map[k]); return; } keys.delete(k); kstick(); };
    window.addEventListener('keydown', this.kd); window.addEventListener('keyup', this.ku);
  }
  press(k) {
    const P = this.pad, att = P.attacking() && P.E.ball.owner === P.cur;
    this.downAt = this.downAt || {}; this.downAt[k] = performance.now(); this.downAtt = this.downAtt || {}; this.downAtt[k] = att;
    if (k === 'B' && P.penMode()) { P.penBegin(); return; }
    if (k === 'B' && att) { if (P.beginShot()) this.lm.audio && this.lm.audio.kick && this.lm.audio.kick(0.15); }
    else if (k === 'B') P.slide();
    else if (k === 'C') { att ? P.skill() : P.switchMan(); }
    else if (k === 'A' && !att) { this.containT = setTimeout(() => { if (this.downAt.A) P.contain(true); }, 170); }
    try { navigator.vibrate && navigator.vibrate(8); } catch (e) { /* no haptics */ }
  }
  release(k) {
    const P = this.pad, held = performance.now() - ((this.downAt && this.downAt[k]) || 0), att = this.downAtt && this.downAtt[k];
    if (this.downAt) this.downAt[k] = 0;
    if (k === 'B' && P.penMode()) { P.penRelease(); return; }
    if (k === 'B' && P.charge) { const pw = P.power(); if (P.releaseShot() && pw >= 0.9 && pw <= 1.02 && this.lm.powerShot) this.lm.powerShot(); }
    else if (k === 'A' && att) P.pass(held > 260);
    else if (k === 'A') { clearTimeout(this.containT); if (P.containing) P.contain(false); else P.tackle(); }
  }

  // ---------------------------------------------------------------- per tick
  refresh() {
    const P = this.pad, E = this.E, lm = this.lm;
    this.t += 0.06;
    const att = P.attacking() && E.ball.owner === P.cur, live = P.live();
    const set = (b, icon, label, on = true) => { b.querySelector('span').textContent = label; b.dataset.icon = icon; if (this.art) { const u = `url(${UI}btn_${icon}${b.classList.contains('down') ? '_down' : ''}.png)`; if (b._u !== u) { b._u = u; b.style.setProperty('background-image', u, 'important'); b.classList.add('art'); } } b.classList.toggle('off', !on); };
    const pm = P.penMode();
    this.tipPen = this.tipPen || (() => { const d = document.createElement('div'); d.className = 'arc-pen'; this.root.append(d); return d; })();
    this.tipPen.textContent = pm === 'shoot' ? 'YOUR PENALTY: aim up or down with the stick, hold SHOOT for power, release' : pm === 'save' ? 'THEIR PENALTY: hold the stick up or down (or not at all) and press SAVE to pick your dive' : '';
    this.tipPen.style.display = pm ? '' : 'none';
    if (pm) { set(this.bA, 'pass', '', false); set(this.bB, 'shoot', pm === 'shoot' ? (P.charge ? Math.round(Math.min(1, P.power()) * 100) + '%' : 'SHOOT') : 'SAVE'); set(this.bC, 'skill', '', false); }
    else if (att) { set(this.bA, 'pass', 'PASS'); set(this.bB, 'shoot', P.charge ? Math.round(Math.min(1, P.power()) * 100) + '%' : 'SHOOT'); set(this.bC, 'skill', 'SKILL', P.skillCd <= 0); }
    else if (P.attacking()) { set(this.bA, 'pass', 'PASS', false); set(this.bB, 'shoot', 'SHOOT', false); set(this.bC, 'skill', 'SKILL', false); }
    else { set(this.bA, P.containing ? 'contain' : 'tackle', P.containing ? 'CONTAIN' : 'TACKLE'); set(this.bB, 'slide', 'SLIDE'); set(this.bC, 'switch', 'SWITCH'); }
    this.bB.classList.toggle('charge', !!P.charge); this.bB.classList.toggle('hot', !!P.charge && P.power() > 0.95);
    this.root.classList.toggle('idle', !live && !pm);
    this.coach(live, att);
    // Focus: time slows while you line up a shot (as long as there is Focus left)
    const slow = P.charge && P.focus > 0.02 ? 0.33 : 1;
    lm.focusSlow = slow; P.slowK = slow;
    const cap = 1 + (this.perks.focus_plus ? 0.5 : 0);
    this.meter.querySelector('i').style.width = Math.round(P.focus / cap * 100) + '%';
    this.meter.classList.toggle('active', slow < 1); this.meter.classList.toggle('low', P.focus < 0.2);
    this.root.classList.toggle('focus', slow < 1);
    // callouts
    const evs = E.events;
    for (; this.seen < evs.length; this.seen++) {
      const e = evs[this.seen], mine = e.team === this.side;
      if (e.type === 'goal' && mine && (P.hero != null ? e.player === P.hero : true)) P.stats.goals++;
      const txt = { skillwin: 'SKINNED HIM!', tackle: mine ? 'WON IT!' : null, intercept: mine ? 'PICKED OFF!' : null, save: mine ? 'SAVED!' : null, beaten: !mine ? null : 'ANKLES!', post: 'POST!', bar: 'CROSSBAR!', foul: 'FOUL!', yellow: 'YELLOW', red: 'RED CARD!' }[e.type];
      if (!txt) continue;
      this.banner.textContent = txt; this.banner.className = 'arc-banner show ' + (mine ? 'good' : 'bad');
      clearTimeout(this.bT); this.bT = setTimeout(() => { this.banner.className = 'arc-banner'; }, 900);
      if (e.type === 'skillwin' && lm.speed <= 2) { lm.slowmo = 0.35; lm.zoomHold = lm.t + 0.8; }
      if (['skillwin', 'tackle', 'intercept'].includes(e.type) && mine) { const q = E.players.find(pp => pp.p.id === e.player); if (q && lm.impact) lm.impact(q.x, q.y, e.type === 'skillwin'); }
    }
  }

  // first matches: one tip at a time, each gone once you've done it
  coach(live, att) {
    let step; try { step = +(localStorage.getItem('soccerpros-coach') || 0); } catch (e) { step = 9; }
    if (step >= 4) { if (this.coachEl) this.coachEl.style.display = 'none'; return; }
    const P = this.pad, S = P.stats;
    const done = [P.stick.m > 0.3, S.passes > 0, S.shots > 0, S.tackles > 0][step];
    if (done) { this.coachN = (this.coachN || 0) + 1; if (this.coachN > 12) { try { localStorage.setItem('soccerpros-coach', String(step + 1)); } catch (e) { /* private mode */ } this.coachN = 0; } }
    if (!this.coachEl) { this.coachEl = document.createElement('div'); this.coachEl.className = 'arc-coach'; this.root.append(this.coachEl); }
    const txt = ['Drag anywhere on the left half to move. Push all the way to sprint.', 'On the ball: point the stick at a team-mate (blue ring) and tap PASS.', 'Near goal: hold SHOOT (time slows), aim up or down with the stick, release.', 'Off the ball: TACKLE when you are on him, hold it to CONTAIN, or SLIDE in.'][step];
    const show = live && (step !== 1 && step !== 2 || att) && (step !== 3 || !P.attacking());
    this.coachEl.textContent = txt; this.coachEl.style.display = show ? '' : 'none';
  }
  // ---------------------------------------------------------------- drawing on the pitch
  drawUnder(g, ox, oy) {
    const P = this.pad, p = P.cur, E = this.E; if (!p || E.done) return;
    this.t2 = (this.t2 || 0) + 1 / 60;
    const X = sx(p.x) - ox, Y = sy(p.y) - oy;
    g.save();
    // your man: a bright ring that breathes, with a stamina arc
    const pulse = 1 + Math.sin(this.t2 * 6) * 0.08;
    g.lineWidth = 3; g.strokeStyle = '#ffe14d';
    g.beginPath(); g.ellipse(X, Y, 15 * pulse, 7 * pulse, 0, 0, Math.PI * 2); g.stroke();
    g.lineWidth = 2; g.strokeStyle = p.stamina > 0.55 ? '#3ecf6e' : p.stamina > 0.4 ? '#f2c230' : '#e5484d';
    g.beginPath(); g.ellipse(X, Y, 19, 9, 0, Math.PI * 0.15, Math.PI * (0.15 + 0.7 * Math.min(1, (p.stamina - 0.3) / 0.7))); g.stroke();
    // which way the stick points
    const st = P.stick; if (st.m > 0.12) { const a = Math.atan2(st.y * PY, st.x * PX); g.fillStyle = '#ffe14d'; g.beginPath(); g.moveTo(X + Math.cos(a) * 24, Y + Math.sin(a) * 11); g.lineTo(X + Math.cos(a + 0.35) * 17, Y + Math.sin(a + 0.35) * 8); g.lineTo(X + Math.cos(a - 0.35) * 17, Y + Math.sin(a - 0.35) * 8); g.fill(); }
    // on the ball: who a pass would go to (a soft ring on him)
    if (P.attacking() && E.ball.owner === p && !P.charge) {
      const m = P.passTarget(false); if (m) { const mx = sx(m.x) - ox, my = sy(m.y) - oy; g.strokeStyle = 'rgba(120,220,255,0.85)'; g.lineWidth = 2; g.setLineDash([4, 3]); g.beginPath(); g.ellipse(mx, my, 13, 6, 0, 0, Math.PI * 2); g.stroke(); g.setLineDash([]); }
    }
    // lining up a shot: the corner you're aiming at and the power
    if (P.charge && E.ball.owner === p) {
      const gx = E.goalX(this.side), farY = p.y < WID / 2 ? 1 : -1;
      const aimY = st.m > 0.3 ? Math.max(-1, Math.min(1, st.y / Math.max(0.35, st.m) * 1.1)) : farY * 0.8;
      const ty = WID / 2 + aimY * (GOAL_W / 2 - 0.35), pw = P.power();
      const TX = sx(gx) - ox, TY = sy(ty) - oy - 4 - Math.min(1, pw) * 14;
      g.strokeStyle = pw > 1 ? 'rgba(229,72,77,0.9)' : 'rgba(255,255,255,0.85)'; g.lineWidth = 2; g.setLineDash([6, 4]);
      g.beginPath(); g.moveTo(X, Y - 6); g.lineTo(TX, TY); g.stroke(); g.setLineDash([]);
      g.fillStyle = pw > 1 ? '#e5484d' : '#ffe14d'; g.beginPath(); g.arc(TX, TY, 4 + Math.min(1, pw) * 3, 0, Math.PI * 2); g.fill();
    }
    g.restore();
  }
  drawOver(g, ox, oy) {
    const P = this.pad, p = P.cur; if (!p || this.E.done) return;
    const X = sx(p.x) - ox, Y = sy(p.y) - oy;
    if (P.charge) {
      // the power bar over his head: green to gold, red once you've held it too long
      const pw = P.power(), w = 34, h = 5, x = Math.round(X - w / 2), y = Math.round(Y - 58);
      g.fillStyle = 'rgba(8,12,20,0.85)'; g.fillRect(x - 1, y - 1, w + 2, h + 2);
      g.fillStyle = pw > 1 ? '#e5484d' : pw > 0.8 ? '#ffe14d' : '#3ecf6e'; g.fillRect(x, y, Math.round(w * Math.min(1, pw)), h);
    }
  }
}
void LEN;
