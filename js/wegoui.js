// Plan-phase controls for simultaneous turns: the order cycle steps through your players (man on the ball first),
// each with his options; tap a square / team-mate / opponent to give the order, or Skip (his default job).
// A timer runs; Go plays the phase. In a clash, pick Dribble / Shield / Release (or Tackle / Jockey / Block).
import { LEN, WID } from './engine.js';
import { RPS, ATT_MOVES, DEF_MOVES, PEN } from './wego.js';
import { TIERS } from './abilities.js';
import { PERSONAS } from './personas.js';
const PERSONA_ICON = Object.fromEntries(Object.entries(PERSONAS).map(([k, v]) => [k, v.icon + ' ']));

const PX = 16, PY = 12, M = 70;
const sx = x => M + x * PX, sy = y => M + y * PY;
const pct = p => Math.round(p * 100) + '%';
const col = p => p >= 0.7 ? '#3ecf6e' : p >= 0.45 ? '#f2c230' : '#e5484d';
const NAMES = { dribble: 'Dribble', shield: 'Shield', release: 'Release', tackle: 'Tackle', jockey: 'Jockey', block: 'Block' };
const LOSE = { dribble: 'loses to Tackle', shield: 'loses to Jockey', release: 'loses to Block', tackle: 'loses to Shield, Release · wins it clean', jockey: 'loses to Dribble · knocks it loose', block: 'never read wrong · knocks it loose' };
const HINT = { dribble: 'beats Jockey', shield: 'beats Tackle', release: 'beats Tackle', tackle: 'beats Dribble', jockey: 'beats Shield', block: 'beats Release' };

export class WegoUI {
  constructor(lm, side, host) {
    this.lm = lm; this.E = lm.E; this.side = side; this.cur = null; this.mode = null; this.t = 0; this.queue = [];
    lm.overlayUnder = (g, ox, oy) => this.drawUnder(g, ox, oy);
    lm.overlayOver = (g, ox, oy) => this.drawOver(g, ox, oy);
    const bar = this.bar = document.createElement('div'); bar.className = 'tacbar';
    const mk = (label, cls, fn) => { const b = document.createElement('button'); b.className = 'small ' + cls; b.textContent = label; b.onclick = e => { e.stopPropagation(); fn(); }; bar.append(b); return b; };
    this.info = document.createElement('div'); this.info.className = 'tacinfo'; bar.append(this.info);
    this.bPass = mk('Pass', '', () => this.setMode('pass'));
    this.bLong = mk('Long', '', () => this.setMode('long'));
    this.bShoot = mk('Shoot', 'hot', () => this.order({ kind: 'shoot' }));
    this.bEgo = mk('Ego ⚡', 'ego', () => { this.egoMode = !this.egoMode; this.thenFor = null; this.refresh(); });
    this.bOver = mk('Overtake', 'ego', () => this.order({ kind: 'overtake' }));
    this.bCall = mk('Call for it', 'primary', () => this.setMode('call'));
    this.bPress = mk('Press', 'hot', () => this.order({ kind: 'press' }));
    this.bMark = mk('Mark', '', () => this.setMode('mark'));
    this.bZone = mk('Zone', '', () => this.setMode('zone'));
    this.bCurl = mk('Curl: none', '', () => { this.bend = this.bend === 0 ? -1 : this.bend === -1 ? 1 : 0; this.lbl = null; this.refresh(); });
    this.bend = 0; this.Z = !!this.E.zoneAt; if (this.Z) this.bZone.textContent = 'Guard';
    this.bHold = mk('Hold', '', () => this.order({ kind: 'hold' }));
    this.bCome = mk('Come', 'hot', () => this.order({ kind: 'come' }));
    this.bNarrow = mk('Narrow', '', () => this.order({ kind: 'narrow' }));
    this.bSkip = mk('Keep', '', () => { this.E.setOrder(this.cur, null); this.cur.skip = true; this.next(); });
    this.bZoom = mk('🔍', '', () => { lm.planZoom = lm.planZoom < 0.999 ? 1 : 0.62; this.bZoom.classList.toggle('on', lm.planZoom < 1); });
    this.bGo = mk('Go ▶', 'primary', () => { this.E.submit(); });
    lm.planZoom = 0.62; this.bZoom.classList.add('on');
    host.append(bar);
    this.tip = document.createElement('div'); this.tip.className = 'tactip'; host.append(this.tip);
    this.timer = document.createElement('div'); this.timer.className = 'tactimer'; this.timer.append(document.createElement('div')); host.append(this.timer);
    // the face-off picker
    this.face = document.createElement('div'); this.face.className = 'faceoff'; this.face.style.display = 'none'; host.append(this.face);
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
      this.tap(((e.clientX - r.left) * k + ox - M) / PX, ((e.clientY - r.top) * k + oy - M) / PY);
    });
    this.banner = document.createElement('div'); this.banner.className = 'banner'; host.append(this.banner);
    this.seenEv = this.E.events.length;
    this.wasPlanning = false;
    this.tick = setInterval(() => this.refresh(), 100);
  }
  destroy() { clearInterval(this.tick); for (const n of [this.bar, this.tip, this.timer, this.face, this.banner]) n.remove(); this.lm.overlayUnder = this.lm.overlayOver = null; }
  planning() { const E = this.E; return !E.done && E.state === 'plan' && !E.busy(); }
  mine() { return this.E.players.filter(p => p.side === this.side && this.E.ctl(p)); }        // the players you give orders to
  // the cycle: man on the ball first, then furthest forward to deepest, keeper last
  cycle() {
    const E = this.E, H = E.hold;
    // with the ball: the man on it, then front to back. Without it: whoever is nearest the ball first
    const theirs = H && H.side !== this.side, bx = H ? H.x : E.ball.x, by = H ? H.y : E.ball.y;
    return this.mine().sort((a, b) => (b === H) - (a === H) || (a.gk ? 1 : 0) - (b.gk ? 1 : 0)
      || (theirs ? Math.hypot(a.x - bx, a.y - by) - Math.hypot(b.x - bx, b.y - by) : E.fwd(this.side, b.c) - E.fwd(this.side, a.c)));
  }
  next() {
    this.mode = null;
    const list = this.cycle(), plans = this.E.plans[this.side];
    const i = list.indexOf(this.cur);
    for (let k = 1; k <= list.length; k++) { const p = list[(i + k) % list.length]; if (!plans.has(p) && !p.skip) { this.cur = p; this.focus(p); return this.refresh(); } }
    this.cur = null; this.refresh();                               // everyone has orders: Go
    if (this.E.only) setTimeout(() => { if (this.planning() && this.mine().every(q => this.E.plans[this.side].has(q))) this.E.submit(); }, 350);   // just you: go straight away
  }
  sugText(p) {
    const o = this.E.suggest && this.E.suggest.get(p); if (!o) return 'no plan';
    return { move: 'runs', dribble: 'carries it', pass: `passes to ${o.to && o.to.p.name.split(' ').pop()}`, long: `long ball to ${o.to && o.to.p.name.split(' ').pop()}`, shoot: 'shoots', press: 'presses', mark: `marks ${o.who && o.who.p.name.split(' ').pop()}`, zone: 'covers his zone', guard: 'guards a zone', call: 'calls for it', hold: 'holds', come: 'comes out', narrow: 'narrows the angle' }[o.kind] || o.kind;
  }
  focus(p) { if (this.lm.freeCam) this.lm.camAim = { x: p.x, y: p.y }; }
  setMode(m) { this.mode = this.mode === m ? null : m; this.refresh(); }
  order(o) {
    const E = this.E, p = this.cur; if (!p) return;
    // Ego, second half: the finish from the end of his carry
    if (this.thenFor === p && ['pass', 'long', 'shoot'].includes(o.kind)) {
      const base = E.plans[this.side].get(p);
      if (base && E.setOrder(p, { ...base, then: o })) { this.thenFor = null; this.egoMode = false; this.next(); }
      return;
    }
    if (this.egoMode && o.kind === 'dribble') { if (E.setOrder(p, { ...o, ego: true })) { this.thenFor = p; this.mode = null; this.refresh(); } return; }
    if (E.setOrder(p, o)) { this.egoMode = false; this.next(); }
  }

  tap(wx, wy) {
    if (this.Z) return this.tapZ(wx, wy);
    const E = this.E, [c, r] = E.cellOf(wx, wy), at = E.at(c, r), p = this.cur;
    if (at && at.side === this.side && E.ctl(at) && (!this.mode || this.mode === 'zone')) {
      if (this.mode !== 'zone') { this.cur = at; at.skip = false; this.mode = null; return this.refresh(); }
    }
    if (!p) return;
    if (this.mode === 'pass' || this.mode === 'long') { if (at && at.side === this.side && at !== p) this.order({ kind: this.mode, to: at }); return; }
    if (this.mode === 'mark') { if (at && at.side !== this.side) this.order({ kind: 'mark', who: at }); return; }
    if (this.mode === 'zone') { this.order({ kind: 'zone', c, r }); return; }
    if (this.mode === 'call') { if (E.reach(p).some(q => q[0] === c && q[1] === r)) this.order({ kind: 'call', c, r }); return; }
    if (at && at.side !== this.side && E.hold !== p) { this.order({ kind: 'mark', who: at }); return; }   // tapping an opponent = mark him
    if (E.reach(p).some(q => q[0] === c && q[1] === r)) this.order({ kind: E.hold === p ? 'dribble' : 'move', c, r });
  }

  // zones: tap a player (nearest to the tap), or a zone (a circle -- the dead space between them is nobody's)
  tapZ(wx, wy) {
    const E = this.E, p = this.cur;
    const at = E.players.filter(q => Math.hypot(q.x - wx, q.y - wy) < 1.8).sort((a, b) => Math.hypot(a.x - wx, a.y - wy) - Math.hypot(b.x - wx, b.y - wy))[0];
    const zone = () => { const z = E.zoneAt(wx, wy); if (z) return z; const n = E.zones.slice().sort((a, b) => Math.hypot(a.x - wx, a.y - wy) - Math.hypot(b.x - wx, b.y - wy))[0]; return n && Math.hypot(n.x - wx, n.y - wy) < n.R + 2 ? n : null; };
    if (at && at.side === this.side && E.ctl(at) && at !== p && !['pass', 'long'].includes(this.mode)) { this.cur = at; at.skip = false; this.mode = null; return this.refresh(); }
    if (!p) return;
    if (this.mode === 'pass' || this.mode === 'long') { if (at && at.side === this.side && at !== p) this.order({ kind: this.mode, to: at, bend: this.mode === 'pass' ? this.bend : 0 }); return; }
    if (this.mode === 'mark') { if (at && at.side !== this.side) this.order({ kind: 'mark', who: at }); return; }
    const z = zone(); const slot = z ? [...E.plans[this.side].values()].filter(o => o.z === z.id).length : 0;
    if (this.mode === 'zone') { if (z) this.order(E.zoneOrder('guard', p, z)); return; }
    if (this.mode === 'call') { if (z && E.reachZones(p).includes(z)) this.order(E.zoneOrder('call', p, z, { slot })); return; }
    if (at && at.side !== this.side && E.hold !== p) { this.order({ kind: 'mark', who: at }); return; }
    const carrier = E.hold === p;
    if (z && E.reachZones(p, carrier).includes(z)) this.order(E.zoneOrder(carrier ? 'dribble' : 'move', p, z, { slot }));
  }
  // big moments, called out: one word, the side's colour, a pop
  callouts() {
    const E = this.E, evs = E.events;
    for (; this.seenEv < evs.length; this.seenEv++) {
      const e = evs[this.seenEv], mine = e.team === this.side;
      const txt = { intercept: 'CUT OUT!', tackle: 'TACKLE!', block: 'BLOCKED!', save: 'SAVED!', overtake: 'OVERTAKE!', ego: 'EGO!', sss: 'AWAKENING!', call: null, goldengoal: 'GOLDEN GOAL!', overtime: 'GOLDEN GOAL TIME', shootout: 'PENALTIES!',
        dribble: e.split ? 'SPLIT THEM!' : e.text && /past|dead|flows/.test(e.text) ? 'SKINNED HIM!' : e.text && /shields|holds him/.test(e.text) ? 'SHIELDED!' : null, shot: 'WIDE!', box: 'INTO THE BOX!', firsttime: 'FIRST TIME!', behind: 'IN BEHIND!', foul: 'FOUL!', yellow: 'YELLOW CARD', red: 'RED CARD!', heavy: 'HEAVY TOUCH', pen: e.text && /SAVES/.test(e.text) ? 'SAVED!' : 'MISSED!' }[e.type];
      if (!txt) continue;
      this.banner.textContent = txt; this.banner.className = 'banner show ' + (mine ? 'good' : 'bad');
      clearTimeout(this.bannerT); this.bannerT = setTimeout(() => { this.banner.className = 'banner'; }, 1100);
      if (['tackle', 'block', 'save', 'intercept'].includes(e.type) && this.lm.speed <= 2) this.lm.shake = Math.max(this.lm.shake || 0, 0.18);
      try { if (e.type === 'save' || e.type === 'shot') this.lm.audio.ooh(); else if (e.type === 'tackle' || e.type === 'block') this.lm.audio.kick(0.6); } catch (er) { /* no audio */ }
    }
  }
  refresh() {
    this.callouts();
    const E = this.E, lm = this.lm, plan = this.planning();
    const was = this.wasPlanning; this.wasPlanning = plan;
    if (plan && !was) {                                            // a new plan phase: start the cycle at the man on the ball
      for (const p of this.mine()) p.skip = false;
      this.egoMode = false; this.thenFor = null;
      lm.freeCam = true; this.cur = null; this.next();
      const h = E.hold || E.ball; if (!this.cur) lm.camAim = { x: h.x, y: h.y };
    }
    if (!plan && was) { lm.freeCam = false; this.cur = null; this.mode = null; }
    this.bar.classList.toggle('off', !plan);
    const p = this.cur, carrier = p && E.hold === p, theirs = E.hold && E.hold.side !== this.side;
    const show = (b, on) => { b.style.display = on ? '' : 'none'; };
    show(this.bPass, plan && carrier); show(this.bLong, plan && carrier); show(this.bShoot, plan && carrier);
    show(this.bPress, plan && p && !carrier && theirs); show(this.bMark, plan && p && !carrier && !p.gk); show(this.bZone, plan && p && !carrier && !p.gk);
    show(this.bSkip, plan && !!p);
    show(this.bCurl, plan && carrier && this.Z && this.mode === 'pass'); this.bCurl.textContent = 'Curl: ' + (this.bend === -1 ? 'left' : this.bend === 1 ? 'right' : 'none');
    show(this.bEgo, plan && carrier && (E.egoAvail(p) || E.sssOf(p) === 'flow') && this.thenFor !== p); this.bEgo.classList.toggle('on', !!this.egoMode);
    show(this.bOver, plan && p && !carrier && E.canOvertake(p));
    show(this.bCall, plan && p && !carrier && E.hold && E.hold.side === this.side && !E.ctl(E.hold)); this.bCall.classList.toggle('on', this.mode === 'call');
    for (const b of [this.bHold, this.bCome, this.bNarrow]) show(b, plan && p && p.gk && !carrier);
    if (p && p.gk) show(this.bPress, false); show(this.bGo, plan);
    this.bPass.classList.toggle('on', this.mode === 'pass'); this.bLong.classList.toggle('on', this.mode === 'long');
    this.bMark.classList.toggle('on', this.mode === 'mark'); this.bZone.classList.toggle('on', this.mode === 'zone');
    if (carrier) { const sp = E.shotOdds(p).p; this.bShoot.textContent = `Shoot ${pct(sp)}`; this.bShoot.style.setProperty('background', sp >= 0.3 ? '#00a800' : sp >= 0.15 ? '#b88800' : '#a80020', 'important'); }
    const n = E.phasesPerHalf(), k = (E.phaseNo % n) + 1, done = this.mine().filter(q => E.plans[this.side].has(q)).length;
    this.info.textContent = E.done ? 'Full-time' : E.state === 'pens' || E.so && !E.done ? `Penalties ${E.so.score[0]}-${E.so.score[1]}` : E.extra ? (plan ? `GOLDEN GOAL ${E.extra}/${E.K.GG_PHASES}` : 'Golden goal…') : plan ? `${E.half === 1 ? 'H1' : 'H2'} ${k}/${n} · ${done}/${this.mine().length}${this.Z && E.wind.s > 0.3 ? ' · wind ' + windArrow(E.wind) : ''}` : E.state === 'clash' ? 'Clash!' : 'Playing…';
    this.tip.textContent = !plan ? '' : !p ? 'All set — Go ▶' : this.mode === 'pass' || this.mode === 'long' ? `${p.p.name}: tap a team-mate`
      : this.mode === 'call' ? `${p.p.name}: tap the square to run into — he'll shout for the ball`
      : this.mode === 'mark' ? `${p.p.name}: tap the man to mark` : this.mode === 'zone' ? `${p.p.name}: tap the ${this.Z ? 'zone to guard — he attacks anything that comes into it' : 'square to cover'}`
      : p.gk && !carrier ? `${p.p.name} (keeper): Hold his line, Come for the ball, or Narrow the angle`
      : this.thenFor === p ? `EGO: ${p.p.name} carries it there — now Pass, Long or Shoot from the end of the run`
      : this.egoMode && carrier ? `EGO: tap the square he carries it to (then he gets a second action)`
      : carrier ? `${p.p.name} has the ball (${this.sugText(p)}). Tap a ${this.Z ? 'zone' : 'square'} to carry it, or pass / shoot` : `${p.p.name}: ${this.sugText(p)} — tap a ${this.Z ? 'zone' : 'square'} to move, an opponent to mark, or Keep`;
    // the timer
    const left = plan ? E.planLeft() / E.K.PLAN_T : 0;
    this.timer.style.display = plan && E.human >= 0 ? '' : 'none';
    this.timer.firstChild.style.width = Math.round(left * 100) + '%';
    this.timer.classList.toggle('low', left < 0.25);
    this.drawFace();
  }
  // the face-off: both men named, your three options with what each beats and the stat odds before the read
  drawFace() {
    const E = this.E, C = E.fo, lm = this.lm;
    // a penalty: you are the taker (pick a corner) or the keeper (pick where to dive)
    const P = E.state === 'pens' && E.pen && !E.pen.done ? E.pen : null;
    const shoot = P && E.ctl(P.taker) && !P.tPick, save = P && P.gk && E.ctl(P.gk) && !P.kPick;
    if (shoot || save) {
      if (this.penFor === P) return;
      this.penFor = P; this.face.innerHTML = ''; this.face.style.display = '';
      lm.freeCam = true; lm.planZoom = 1; lm.camAim = { x: (P.taker.x + (P.gk ? P.gk.x : P.taker.x)) / 2, y: P.taker.y };
      this.face.append(div('facehead', shoot ? `🎯 ${P.taker.p.name} vs ${P.gk ? P.gk.p.name : 'an empty net'}` : `🧤 ${P.gk.p.name} vs ${P.taker.p.name}`),
        div('facebase', `Penalties ${E.so.score[0]}-${E.so.score[1]} · ${shoot ? 'beat his guess: a wrong guess and it is almost always in' : 'guess his corner: get it right and you will probably save it'}`));
      const row = div('facerow', '');
      for (const m of PEN) { const b = document.createElement('button'); b.className = 'facebtn'; b.innerHTML = `<b>${m === 'left' ? '◀ Left' : m === 'right' ? 'Right ▶' : '▲ Centre'}</b><i>${shoot ? 'shoot' : 'dive'}</i>`; b.onclick = () => { this.face.style.display = 'none'; shoot ? E.pickPen(m, null) : E.pickPen(null, m); }; row.append(b); }
      this.face.append(row); return;
    }
    if (this.penFor) { this.penFor = null; this.face.style.display = 'none'; }
    // the result of the last face-off you were in: both picks, the read, the odds and who won
    const F = this.faceFor;
    if (F && F.resolved && !F.shown) {
      F.shown = true; F.until = performance.now() + 1700;
      const mine = F.att.side === this.side ? F.aPick : F.dPick, his = F.att.side === this.side ? F.dPick : F.aPick;
      const rd = RPS[F.aPick][F.dPick] * (F.att.side === this.side ? 1 : -1);
      const iWon = (F.att.side === this.side) === F.won;
      this.face.innerHTML = '';
      this.face.append(div('facehead', `${NAMES[mine]} vs ${NAMES[his]}`),
        div('faceread stamp ' + (rd > 0 ? 'good' : rd < 0 ? 'bad' : ''), rd > 0 ? 'READ IT!' : rd < 0 ? 'READ WRONG' : 'NO READ'),
        div('faceres ' + (iWon ? 'good' : 'bad'), `${pct(F.att.side === this.side ? F.p : 1 - F.p)} → ${iWon ? 'WON' : 'LOST'}`));
      this.face.style.display = '';
    }
    if (F && F.shown) {
      if (performance.now() < F.until) return;
      this.face.style.display = 'none'; this.faceFor = null; lm.planZoom = this.zoomWas ?? lm.planZoom; if (!this.planning()) lm.freeCam = false;
    }
    const mineAtt = C && !C.resolved && C.att.side === this.side && !C.aPick, mineDef = C && !C.resolved && C.def.side === this.side && !C.dPick;
    if (!(mineAtt || mineDef)) { if (!this.faceFor) this.face.style.display = 'none'; return; }
    if (this.faceFor === C) { const left = Math.max(0, E.K.CLASH_T - ((E.rt || 0) - C.t0)); if (this.faceT) this.faceT.style.width = (left / E.K.CLASH_T * 100) + '%'; return; }
    this.faceFor = C; this.face.style.display = ''; this.face.innerHTML = '';
    // close-up on the two of them
    this.zoomWas = lm.planZoom; lm.planZoom = 1; lm.freeCam = true; lm.camAim = { x: (C.att.x + C.def.x) / 2, y: (C.att.y + C.def.y) / 2 };
    const me = mineAtt ? C.att : C.def, him = mineAtt ? C.def : C.att, moves = mineAtt ? ATT_MOVES : DEF_MOVES;
    this.face.append(div('facehead', `${mineAtt ? '⚡' : '🛡'} ${me.p.name}  vs  ${him.p.name}`));
    const tags = [C.att, C.def].map(q => (q.ab || []).filter(a => a.cat === (q === C.att ? 'dribble' : 'defend') && q.spirit >= (TIERS[a.tier] || {}).cost).map(a => `${q.p.name.split(' ').pop()}: ${a.name} (${a.tier})`)).flat();
    if (tags.length) this.face.append(div('faceab', '✦ ' + tags.join(' · ')));
    { const [fav, w] = E.favourite(him, !mineAtt), P = (PERSONA_ICON[him.p.persona] || '');
      this.face.append(div('facelean', `${P}${him.p.name.split(' ').pop()} leans ${NAMES[fav]} (${Math.round(w * 100)}%)`)); }
    const theirs = mineAtt ? DEF_MOVES : ATT_MOVES;
    const base = theirs.reduce((t, o) => t + (mineAtt ? E.clashOdds(C.att, C.def, 'dribble', o).p : 1 - E.clashOdds(C.att, C.def, o, 'tackle').p), 0) / 3;
    const bl = div('facebase', ''); bl.innerHTML = `Before the read: <span style="color:${col(base)}">${pct(base)}</span> · right read +20%, wrong −20%`; this.face.append(bl);
    const row = div('facerow', '');
    for (const m of moves) {
      const b = document.createElement('button'); b.className = 'facebtn';
      b.innerHTML = `<b>${NAMES[m]}</b><i>${HINT[m]}</i>`;
      b.onclick = () => { mineAtt ? E.pickClash(m, null) : E.pickClash(null, m); };
      row.append(b);
    }
    this.face.append(row);
    const tb = div('facetimer', ''); this.faceT = document.createElement('div'); tb.append(this.faceT); this.face.append(tb);
  }

  // ---- drawing
  cellRect(c, r, ox, oy) { const E = this.E; return [sx(c * E.cw) - ox, sy(r * E.ch) - oy, E.cw * PX, E.ch * PY]; }
  drawUnder(g, ox, oy) {
    const E = this.E; this.t += 1 / 60;
    if (!this.planning()) return;
    g.save();
    if (this.Z) { this.drawZones(g, ox, oy); g.restore(); return; }
    g.strokeStyle = 'rgba(255,255,255,0.10)'; g.lineWidth = 1;
    for (let c = 0; c <= E.C; c++) { const x = Math.round(sx(c * E.cw) - ox) + 0.5; g.beginPath(); g.moveTo(x, sy(0) - oy); g.lineTo(x, sy(WID) - oy); g.stroke(); }
    for (let r = 0; r <= E.R; r++) { const y = Math.round(sy(r * E.ch) - oy) + 0.5; g.beginPath(); g.moveTo(sx(0) - ox, y); g.lineTo(sx(LEN) - ox, y); g.stroke(); }
    const p = this.cur;
    if (p) {
      const [x, y, w, h] = this.cellRect(p.c, p.r, ox, oy);
      g.strokeStyle = '#ffe14d'; g.lineWidth = 2; g.strokeRect(x + 1, y + 1, w - 2, h - 2);
      if (!this.mode || this.mode === 'zone' || this.mode === 'call') for (const [c, r] of (this.mode === 'zone' ? allCells(E) : E.reach(p))) {
        const [cx, cy, cw, ch] = this.cellRect(c, r, ox, oy);
        let fill = 'rgba(90,170,255,0.24)';
        if (E.hold === p && !this.mode) { const n = E.threats(p, c, r); fill = hexA(n === 0 ? '#3ecf6e' : n === 1 ? '#f2c230' : '#e5484d', 0.28); }
        if (this.mode === 'zone') fill = 'rgba(255,255,255,0.06)';
        g.fillStyle = fill; g.fillRect(cx + 2, cy + 2, cw - 4, ch - 4);
      }
    }
    // the plan so far: arrows for runs, lines for passes and marks, rings for zones
    // suggested orders (what he does if you leave him) faint; your own orders bright
    if (E.suggest) { g.globalAlpha = 0.4; for (const [q, o] of E.suggest) if (!E.plans[this.side].has(q)) this.drawOrder(g, q, o, ox, oy, q === p); g.globalAlpha = 1; }
    for (const [q, o] of this.E.plans[this.side]) this.drawOrder(g, q, o, ox, oy, q === p);
    g.restore();
  }
  // the zones: faint circles (the gaps between are dead space); where the man you're ordering can get to, lit
  drawZones(g, ox, oy) {
    const E = this.E, p = this.cur, carrier = p && E.hold === p;
    const reach = p ? new Set(this.mode === 'zone' ? E.zones : E.reachZones(p, carrier)) : new Set();
    for (const z of E.zones) {
      const X = sx(z.x) - ox, Y = sy(z.y) - oy, on = reach.has(z) && (!this.mode || this.mode === 'zone' || this.mode === 'call');
      g.beginPath(); g.ellipse(X, Y, z.R * PX, z.R * PY, 0, 0, Math.PI * 2);
      if (on) { const n = carrier && !this.mode ? E.threatsZ(p, z) : -1; g.fillStyle = n < 0 ? (this.mode === 'zone' ? 'rgba(229,72,77,0.10)' : 'rgba(90,170,255,0.18)') : hexA(n === 0 ? '#3ecf6e' : n === 1 ? '#f2c230' : '#e5484d', 0.22); g.fill(); }
      g.strokeStyle = on ? 'rgba(255,255,255,0.35)' : 'rgba(255,255,255,0.12)'; g.lineWidth = 1; g.stroke();
    }
    if (p) { g.strokeStyle = '#ffe14d'; g.lineWidth = 2; g.beginPath(); g.ellipse(sx(p.x) - ox, sy(p.y) - oy, 14, 8, 0, 0, Math.PI * 2); g.stroke(); }
    if (E.suggest) { g.globalAlpha = 0.4; for (const [q, o] of E.suggest) if (!E.plans[this.side].has(q)) this.drawOrder(g, q, o, ox, oy, q === p); g.globalAlpha = 1; }
    for (const [q, o] of E.plans[this.side]) this.drawOrder(g, q, o, ox, oy, q === p);
  }
  // a pass's real path (pace, curl, wind) and where it can be attacked
  passPath(q, o) {
    const E = this.E, key = `${q.x.toFixed(1)},${q.y.toFixed(1)},${o.to.x.toFixed(1)},${o.to.y.toFixed(1)},${o.bend || 0}`;
    if (o._pk === key) return o._pp;
    const [rx, ry] = E.runPoint(o.to), aim = E.aimAt(q, rx, ry, o.kind === 'long', o.bend || 0);
    o._pk = key; o._pp = { path: aim.path, risks: E.laneRisk(q, aim.path) }; return o._pp;
  }
  drawOrder(g, q, o, ox, oy, hot, tint = null) {
    if (this.Z && o.x != null && (o.kind === 'move' || o.kind === 'dribble' || o.kind === 'call') && o.c == null) { o.c = this.E.cellOf(o.x, o.y)[0]; o.r = this.E.cellOf(o.x, o.y)[1]; }
    const E = this.E, x0 = sx(q.x) - ox, y0 = sy(q.y) - oy - 4;
    g.lineWidth = hot ? 2 : 1.25; g.setLineDash([]);
    const arrow = (x1, y1, colr, dash) => { colr = tint || colr; g.strokeStyle = colr; g.setLineDash(dash || []); g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); g.setLineDash([]);
      const a = Math.atan2(y1 - y0, x1 - x0); g.fillStyle = colr; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x1 - Math.cos(a - 0.4) * 6, y1 - Math.sin(a - 0.4) * 6); g.lineTo(x1 - Math.cos(a + 0.4) * 6, y1 - Math.sin(a + 0.4) * 6); g.fill(); };
    const P = (o2) => o2.x != null ? [o2.x, o2.y] : E.centre(o2.c, o2.r);
    if (this.Z && (o.kind === 'pass' || o.kind === 'long') && o.to) {
      const { path, risks } = this.passPath(q, o); g.strokeStyle = tint || '#3ecf6e'; g.setLineDash(o.kind === 'long' ? [4, 3] : []); g.beginPath();
      path.forEach((pt, i) => { const X = sx(pt.x) - ox, Y = sy(pt.y) - oy - 4 - pt.z * 6; i ? g.lineTo(X, Y) : g.moveTo(X, Y); }); g.stroke(); g.setLineDash([]);
      for (const r of risks) { g.fillStyle = 'rgba(229,72,77,0.9)'; g.beginPath(); g.arc(sx(r.at.x) - ox, sy(r.at.y) - oy - 4, 3, 0, Math.PI * 2); g.fill(); }
      return;
    }
    if (o.kind === 'guard') { const z = E.zoneById(o.z); if (z) { g.strokeStyle = tint || 'rgba(229,72,77,0.75)'; g.lineWidth = hot ? 2 : 1.25; g.beginPath(); g.ellipse(sx(z.x) - ox, sy(z.y) - oy, z.R * PX, z.R * PY, 0, 0, Math.PI * 2); g.stroke(); arrow(sx(o.x) - ox, sy(o.y) - oy - 4, 'rgba(229,72,77,0.75)', [2, 3]); } return; }
    if (o.kind === 'call') { const [x, y] = P(o); arrow(sx(x) - ox, sy(y) - oy - 4, '#3ecf6e'); g.fillStyle = '#3ecf6e'; g.font = '8px BoldPixels, monospace'; g.textAlign = 'center'; g.fillText('CALL!', sx(x) - ox, sy(y) - oy - 14); }
    else if (o.kind === 'move' || o.kind === 'dribble') {
      const [x, y] = P(o); arrow(sx(x) - ox, sy(y) - oy - 4, o.ego ? '#c9a6ff' : o.kind === 'dribble' ? '#ffe14d' : 'rgba(120,190,255,0.9)');
      if (o.ego) { g.fillStyle = '#c9a6ff'; g.font = '8px BoldPixels, monospace'; g.textAlign = 'center'; g.fillText(o.then ? 'EGO → ' + o.then.kind.toUpperCase() : 'EGO', sx(x) - ox, sy(y) - oy - 14); }
    }
    else if (o.kind === 'overtake' && E.hold) arrow(sx(E.hold.x) - ox, sy(E.hold.y) - oy - 4, '#c9a6ff', [3, 2]);
    else if (o.kind === 'pass' || o.kind === 'long') arrow(sx(o.to.x) - ox, sy(o.to.y) - oy - 4, '#3ecf6e', o.kind === 'long' ? [4, 3] : null);
    else if (o.kind === 'mark') arrow(sx(o.who.x) - ox, sy(o.who.y) - oy - 4, 'rgba(229,72,77,0.85)', [2, 3]);
    else if (o.kind === 'press' && E.hold) arrow(sx(E.hold.x) - ox, sy(E.hold.y) - oy - 4, '#e5484d');
    else if (o.kind === 'zone') { const [x, y] = E.centre(o.c, o.r), R = E.zoneR(q); g.strokeStyle = 'rgba(229,72,77,0.7)'; g.beginPath(); g.ellipse(sx(x) - ox, sy(y) - oy, R * PX, R * PY, 0, 0, Math.PI * 2); g.stroke(); }
    else if (o.kind === 'come' || o.kind === 'narrow') { g.fillStyle = o.kind === 'come' ? '#e5484d' : '#f2c230'; g.font = '8px BoldPixels, monospace'; g.textAlign = 'center'; g.fillText(o.kind === 'come' ? 'COME' : 'NARROW', x0, y0 - 40); }
    else if (o.kind === 'shoot') { const gx = E.goalX(q.side); arrow(sx(gx) - ox, sy(WID / 2) - oy, '#ff8a3d'); }
  }
  drawOver(g, ox, oy) {
    const E = this.E;
    if (!this.planning()) {
      const R = E.reveal, age = R ? (E.rt || 0) - R.t : 9;
      if (R && age < 1.4 && E.state !== 'plan') {
        g.save(); g.globalAlpha = 1 - age / 1.4;
        for (const [q, o] of R.orders) if (o.kind !== 'hold' && o.kind !== 'zone' && o.kind !== 'mark') this.drawOrder(g, q, o, ox, oy, false, '#ff5a7a');
        g.restore();
      }
      return;
    }
    const p = this.cur; g.save();
    const zf = this.lm._inZo ? 1 / this.lm.planZoom : 1;            // labels keep their size in the pulled-back view
    g.font = Math.round(11 * zf) + 'px BoldPixels, monospace'; g.textAlign = 'center'; g.textBaseline = 'middle';
    const label = (text, x, y, c) => { const w = g.measureText(text).width + 6; g.fillStyle = 'rgba(8,12,20,0.85)'; g.fillRect(Math.round(x - w / 2), Math.round(y - 8 * zf), w, Math.round(16 * zf)); g.fillStyle = c; g.fillText(text, Math.round(x), Math.round(y) + 1); };
    if (p && E.hold === p && (this.mode === 'pass' || this.mode === 'long')) {
      const lo = this.mode === 'long', key = this.mode + this.bend + (E.phaseNo || 0);
      if (!this.lbl || this.lbl.key !== key || this.t - this.lbl.t > 0.5) this.lbl = { key, t: this.t, m: new Map(E.mates(p).map(m => [m, E.inPassRange(p, m, lo) ? E.passOdds(p, m, lo, lo ? 0 : this.bend).p : null])) };
      for (const [m, v] of this.lbl.m) { if (!E.players.includes(m)) continue; if (v == null) { label('too far', sx(m.x) - ox, sy(m.y) - oy - 52, '#8a94a6'); continue; } label(pct(v), sx(m.x) - ox, sy(m.y) - oy - 52, col(v)); }
    } else if (p && E.hold === p && !this.mode && this.Z) {
      for (const z of E.reachZones(p, true)) { const n = E.threatsZ(p, z); if (!n || E.inZone(p, z)) continue; label(n === 1 ? 'x1' : n === 2 ? 'x2 DOUBLE' : 'x' + n, sx(z.x) - ox, sy(z.y) - oy, n === 1 ? '#f2c230' : '#e5484d'); }
    } else if (p && E.hold === p && !this.mode) {
      for (const [c, r] of E.reach(p)) { const n = E.threats(p, c, r); if (!n) continue; const [cx, cy, cw, ch] = this.cellRect(c, r, ox, oy); label(n === 1 ? 'x1' : 'x2', cx + cw / 2, cy + ch / 2, n === 1 ? '#f2c230' : '#e5484d'); }
    }
    // who still needs an order
    for (const q of this.mine()) if (!E.plans[this.side].has(q) && q !== p) { g.fillStyle = q.skip ? 'rgba(200,200,200,0.6)' : '#ffe14d'; g.beginPath(); g.arc(sx(q.x) - ox, sy(q.y) - oy - 40, 2.5 * zf, 0, Math.PI * 2); g.fill(); }
    if (E.hold) { const h = E.hold, x = sx(h.x) - ox, y = sy(h.y) - oy - 46 + Math.sin(this.t * 5) * 1.5; g.fillStyle = h.side === this.side ? '#ffe14d' : '#e5484d'; g.beginPath(); g.moveTo(x - 4 * zf, y); g.lineTo(x + 4 * zf, y); g.lineTo(x, y + 5 * zf); g.fill(); }
    g.restore();
  }
}

function windArrow(w) { const a = Math.atan2(w.y, w.x), i = Math.round(a / (Math.PI / 4)); return (['→', '↘', '↓', '↙', '←', '↖', '↑', '↗'][(i + 8) % 8]) + (w.s > 1.3 ? '‼' : ''); }
function div(cls, text) { const d = document.createElement('div'); d.className = cls; d.textContent = text; return d; }
function allCells(E) { const out = []; for (let c = 0; c < E.C; c++) for (let r = 0; r < E.R; r++) out.push([c, r]); return out; }
function clampv(v, a, b) { return Math.max(a, Math.min(b, v)); }
function hexA(hex, a) { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; }
