// Simultaneous turns ("we-go"): both sides plan every player in secret, then the phase plays out in real time on the
// live bodies. Who gets where first decides interceptions and duels; a clash (carrier meets a defender) is a face-off
// with a rock-paper-scissors read on top of the stats and abilities. Grid helpers, odds and the playback scripts
// come from the turn-based engine (tactics.js).
import { TacticsEngine } from './tactics.js';
import { LEN, WID, GOAL_W } from './engine.js';
import { TIERS } from './abilities.js';
import { overall } from './data.js';
import { EGO } from './ego.js';
import { PERSONAS } from './personas.js';

const hyp = Math.hypot, clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// ---- tuning knobs (the design spec's table): one place to change numbers after a playtest
export const KNOBS = {
  PLAY: 3.0,            // seconds of real-time play per phase
  PHASES: 10,           // phases per half (club 7v7)
  PLAN_T: 30,           // plan timer, seconds (full team)
  CLASH_R: 1.6,         // metres: carrier and defender this close = a clash
  MAX_CLASH: 2,         // clashes per phase
  READ: 0.2,            // a correct read in a clash
  STAT_K: 0.01,         // clash odds per stat point
  AI_READ: 0.6,         // how often the AI reads you right
  WINDUP: 0.3,
  DRIB_THREAT: 1.1,     // how likely a defender within reach of a carry is to get to it
  CLASH_T: 8,           // seconds to pick in a face-off
  SAVE_EDGE: 0.05,      // keeper save odds trimmed (goal rate dial)
  GG_PHASES: 4,         // golden-goal phases before a shootout
  SSS_P: 0.03,          // SSS awakening chance per big moment (Academy, S rank)          // seconds before a pass / shot leaves the boot
};
// attacker: dribble / shield / release; defender: tackle / jockey / block -> +1 attacker read right, -1 defender did
export const RPS = {
  dribble: { jockey: 1, tackle: -1, block: 0 },
  shield: { tackle: 1, jockey: -1, block: 0 },
  release: { tackle: 1, block: -1, jockey: 0 },
};
export const ATT_MOVES = ['dribble', 'shield', 'release'], DEF_MOVES = ['tackle', 'jockey', 'block'];
export const PEN = ['left', 'centre', 'right'];

export class WegoEngine extends TacticsEngine {
  constructor(home, away, seed, opts = {}) {
    super(home, away, seed, opts);
    this.academy = !!opts.academy;                                   // Academy: SSS can awaken, a shorter plan timer
    if (opts.phasesHalf) this.phasesHalf = opts.phasesHalf;
    if (opts.academy || opts.knobs) this.knobs = { ...KNOBS, ...(opts.academy ? { PLAN_T: 15 } : {}), ...(opts.knobs || {}) };
    this.chem = [100, 100];
    this.only = opts.only ? new Set(opts.only) : null;               // Academy: you control just these players (your own)
  }
  // does the human give this player his orders (and his clash picks)?
  ctl(pl) { return pl.side === this.human && (!this.only || this.only.has(pl.p.id)); }
  pers(pl) { return PERSONAS[pl.p.persona] || null; }
  // the turn-based constructor calls startTurn(0): here that opens the first plan phase
  startTurn() { this.beginPlan(); }
  get K() { return this.knobs || KNOBS; }
  phasesPerHalf() { return this.phasesHalf || this.K.PHASES; }

  // ---- stats on the grid
  // Speed: 2-4 squares a phase (tired, under 40% stamina: one less); keepers 1-2 (Reaction)
  moveRange(pl) {
    if (pl.gk) return (pl.s.reaction || 60) >= 75 ? 2 : 1;
    const sp = pl.s.speed || 60;
    return Math.max(1, 2 + (sp >= 70 ? 1 : 0) + (sp >= 86 ? 1 : 0) - (pl.stamina < 0.4 ? 1 : 0));
  }
  // Pass: a ground pass reaches 3-7 squares; a long ball 3 more
  passRange(pl, lofted) { const r = clamp(Math.round(3 + ((pl.s.pass || 60) - 50) / 12.5), 3, 7); return lofted ? r + 3 : r; }
  inPassRange(pl, to, lofted) { return this.cdist(pl, to) <= this.passRange(pl, lofted) && (!lofted || this.cdist(pl, to) >= 2); }

  // a carry's real risk: the defenders who can get to his path in a phase, each a clash he might lose
  dribbleRisk(pl, path) {
    const pts = [[pl.x, pl.y], ...path.map(([c, r]) => this.centre(c, r))], duels = [];
    const distToPath = o => { let best = 1e9; for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], vx = x1 - x0, vy = y1 - y0, L2 = vx * vx + vy * vy || 1;
      const t = clamp(((o.x - x0) * vx + (o.y - y0) * vy) / L2, 0, 1); best = Math.min(best, hyp(o.x - x0 - vx * t, o.y - y0 - vy * t)); } return best; };
    for (const o of this.opps(pl)) {
      const end = path[path.length - 1] || [pl.c, pl.r];
      if (o.gk && !this.inBox(o.side, end[0], end[1])) continue;
      const reach = this.moveRange(o) * Math.min(this.cw, this.ch) * 1.0 + this.K.CLASH_R, d = distToPath(o);
      const pc = clamp((1 - d / reach) * this.K.DRIB_THREAT, 0, 0.92);
      if (pc <= 0.02) continue;
      let pw = 0; for (const a of ATT_MOVES) for (const dd of DEF_MOVES) pw += this.clashOdds(pl, o, a, dd).p; pw /= 9;
      duels.push([o, pc, pw]);
    }
    duels.sort((a, b) => b[1] * (1 - b[2]) - a[1] * (1 - a[2]));
    let keep = 1; for (const [, pc, pw] of duels.slice(0, this.K.MAX_CLASH)) keep *= 1 - pc * (1 - pw);
    return { keep, duels: duels.map(d => [d[0]]), likely: duels.filter(d => d[1] >= 0.45).length };
  }

  // ---- Ego (B rank and up: once a match he acts twice), Overtake (an Egoist takes the ball off a team-mate),
  // SSS (Academy only: an S-rank player awakens in a big moment, once in his career)
  rank(pl) { return pl.p.ovr ?? overall(pl.p); }
  egoAvail(pl) { return !pl.gk && !pl.egoDone && this.rank(pl) >= 70; }
  egoKey(pl) {
    if (pl.ego && EGO[pl.ego]) return pl.ego;
    const s = pl.s; return [['dribble', 'gauntlet'], ['shoot', 'long'], ['speed', 'burst'], ['pass', 'switch'], ['defense', 'domain']].sort((a, b) => (s[b[0]] || 0) - (s[a[0]] || 0))[0][1];
  }
  isEgoist(pl) { return !pl.gk && (pl.p.persona === 'egoist' || (!pl.p.persona && !!pl.ego)); }
  canOvertake(pl) { const H = this.hold; return H && H !== pl && H.side === pl.side && this.isEgoist(pl) && this.cdist(pl, H) <= 1; }
  sssOf(pl) { return pl.sssMode && pl.sssMode.left > 0 ? pl.sssMode.kind : null; }
  bigMoment(pl) {
    const H = this.hold, close = Math.abs(this.score[0] - this.score[1]) <= 1, late = this.phaseNo >= this.phasesPerHalf() * 2 - 4;
    const nearGoal = H && (H.side === pl.side ? this.toGoal(H.side, H.c, H.r) <= 3 : this.toGoal(H.side, H.c, H.r) <= 3);
    return close && (late || nearGoal);
  }
  rollSSS() {
    if (!this.academy) return;
    for (const pl of this.players) {
      const m = pl.sssMode;
      if (m && m.left > 0) { m.left--; if (m.left === 0) { pl.stamina = Math.min(pl.stamina, 0.3); pl.spirit = 0; this.log('sss_end', pl.side, pl, `${pl.p.name} is spent — the awakening fades.`); } continue; }
      if (m || pl.p.sssAwoken || this.rank(pl) < (this.K.SSS_RANK ?? 90) || !this.bigMoment(pl) || this.r() > (this.K.SSS_P ?? 0.03)) continue;
      const kind = pl.gk ? 'wall' : (pl.s.defense || 0) > Math.max(pl.s.shoot || 0, pl.s.dribble || 0) ? 'domain' : 'flow';
      pl.sssMode = { kind, left: 3 }; pl.p.sssAwoken = kind;
      this.log('sss', pl.side, pl, `${pl.p.name} AWAKENS — ${kind === 'flow' ? 'FLOW' : kind === 'domain' ? 'DOMAIN' : 'THE WALL'}!`, { kind, name: kind });
      this.highlight = { kind: 'zone', player: pl };
    }
  }

  // ------------------------------------------------------------------ plan phase
  beginPlan() {
    if (this.done) return;
    this.state = 'plan';
    this.phaseNo = this.phaseNo || 0;
    this.plans = [new Map(), new Map()];
    for (const p of this.players) { p.order = null; p.clashed = -1; p.tried = false; }
    const k = this.phaseNo % this.phasesPerHalf();
    this.clock = this.extra ? 5400 + (this.extra - 1) * 225 : (this.half === 1 ? 0 : 2700) + k * (2700 / this.phasesPerHalf());
    this.clock0 = this.clock;
    if (this.hold) this.stats.poss[this.hold.side] += 1;
    for (const p of this.players) p.spirit = Math.min(100, p.spirit + 1);              // spirit comes from being involved: a trickle here
    this.planStart = this.rt || 0;
    this.rollSSS();
    // the AI writes its plan now (hidden); a human side plans through the UI and calls submit()
    for (const side of [0, 1]) if (side !== this.human && this.ment) {
      const left = this.phasesPerHalf() * 2 - this.phaseNo, diff = this.score[side] - this.score[1 - side];
      this.ment[side] = left <= 6 && diff < 0 ? 1 : left <= 4 && diff > 0 ? -1 : 0;   // chase it late; shut up shop late
    }
    for (const side of [0, 1]) if (side !== this.human) this.aiPlan(side);
    // your side gets suggested orders up front (drawn faint): change the ones you care about, then Go
    this.suggest = this.human >= 0 ? new Map([...this.aiOrders(this.human)].filter(([p, o]) => this.ctl(p) && !o.ego && o.kind !== 'overtake')) : null;
    if (this.human < 0 || this.instant) this.startPlay();
  }
  // a human side's order for one player (validated); null clears it (back to his default job)
  setOrder(pl, o) {
    if (this.state !== 'plan' || !this.ctl(pl)) return false;
    if (o && !this.validOrder(pl, o)) return false;
    if (o) this.plans[pl.side].set(pl, o); else this.plans[pl.side].delete(pl);
    return true;
  }
  validOrder(pl, o) {
    const carrier = this.hold === pl;
    switch (o.kind) {
      case 'move': case 'dribble':
        if (o.ego && !(carrier && (this.egoAvail(pl) || this.sssOf(pl) === 'flow'))) return false;
        if (o.then && !['pass', 'long', 'shoot'].includes(o.then.kind)) return false;
        return (o.kind === 'dribble') === carrier && this.reach(pl).some(q => q[0] === o.c && q[1] === o.r);
      case 'overtake': return this.canOvertake(pl);
      case 'call': return !carrier && this.hold && this.hold.side === pl.side && this.reach(pl).some(q => q[0] === o.c && q[1] === o.r);
      case 'pass': case 'long': return carrier && o.to && o.to.side === pl.side && o.to !== pl && this.inPassRange(pl, o.to, o.kind === 'long');
      case 'shoot': return carrier;
      case 'press': return !carrier && this.hold && this.hold.side !== pl.side;
      case 'mark': return !carrier && o.who && o.who.side !== pl.side;
      case 'zone': return !carrier && o.c != null;
      case 'hold': return true;
      case 'come': case 'narrow': return !!pl.gk;
    }
    return false;
  }
  submit() {
    if (this.state !== 'plan') return;
    const side = this.human;
    if (side >= 0) {
      const def = this.suggest && this.suggest.size ? new Map([...this.aiOrders(side)].map(([p, o]) => [p, this.suggest.get(p) || o])) : this.aiOrders(side);
      for (const [p, o] of def) if (!this.plans[side].has(p) && !(o.ego && this.ctl(p)) && !(o.kind === 'overtake' && !this.only)) this.plans[side].set(p, o);
      this.answerCall(side);
    }
    this.startPlay();
  }
  // Call for it: your player asks the AI man on the ball for it -- his personality decides if he listens
  answerCall(side) {
    const H = this.hold; if (!H || H.side !== side || this.ctl(H)) return;
    const caller = [...this.plans[side]].find(([p, o]) => o.kind === 'call')?.[0]; if (!caller) return;
    const P = this.pers(H), yes = (P ? P.call : 0.8) * (0.85 + this.chem[side] / 700);
    const cur = this.plans[side].get(H);
    if (cur && cur.kind === 'overtake') return;
    if (this.inPassRange(H, caller, false) && this.r() < yes) {
      this.plans[side].set(H, { kind: 'pass', to: caller }); this.chem[side] = Math.min(100, this.chem[side] + 2);
      this.log('call', side, H, this.say(`${H.p.name} hears the call and plays it to ${caller.p.name}.`, `${caller.p.name} calls for it — ${H.p.name} obliges.`));
    } else {
      this.chem[side] = Math.max(30, this.chem[side] - 3);
      this.log('call', side, H, P && P.call < 0.5 ? this.say(`${H.p.name} ignores the call. He wants it himself.`, `${caller.p.name} screams for it... ${H.p.name} doesn't even look.`) : `${H.p.name} doesn't see ${caller.p.name}'s call.`);
    }
  }
  planLeft() { return Math.max(0, this.K.PLAN_T - ((this.rt || 0) - (this.planStart || 0))); }

  // ------------------------------------------------------------------ AI planning (also every player's default job)
  aiPlan(side) { for (const [p, o] of this.aiOrders(side)) this.plans[side].set(p, o); }
  aiOrders(side) {
    const out = new Map(), H = this.hold, mine = this.players.filter(p => p.side === side);
    const used = new Set();
    const claim = (c, r) => { used.add(c + ',' + r); };
    const freeFor = (c, r) => this.free(c, r) && !used.has(c + ',' + r);
    if (H && H.side === side) {
      // runs first (into space ahead; the rest support at an angle), so the man on the ball can play into them
      const others = mine.filter(p => p !== H && !p.gk).sort((a, b) => this.fwd(side, b.c) - this.fwd(side, a.c));
      const ment = (this.ment && this.ment[side]) || 0, runners = 2 + ment;     // mentality: how many go beyond the ball
      claim(H.c, H.r);
      others.forEach((p, i) => {
        const cells = this.reach(p).filter(([c, r]) => freeFor(c, r));
        const score = ([c, r]) => (i < runners ? -this.fwd(side, c) * 1.2 : hyp(c - H.c - this.dirOf(side) * 1, r - (H.r + (p.r < H.r ? -1 : 1) * 1.5)))
          + this.opps(p).filter(o => Math.max(Math.abs(o.c - c), Math.abs(o.r - r)) <= 1).length * 1.5 + this.r() * 0.6;
        cells.sort((a, b) => score(a) - score(b));
        if (cells[0]) { claim(...cells[0]); out.set(p, { kind: 'move', c: cells[0][0], r: cells[0][1] }); } else out.set(p, { kind: 'hold' });
      });
      // the man on the ball: shoot, pass (to where his man is running) or carry it, whichever is worth most
      const so = this.shotOdds(H), cur = this.value(side, H.c, H.r), dg = 0.45 + this.danger(side, H.c, H.r);
      const P = this.pers(H) || { shoot: 1, pass: 0, dribble: 0 };
      let best = { ev: so.p * 2.1 * P.shoot * (1 + 0.15 * (((this.ment && this.ment[side]) || 0))) - (1 - so.p) * 0.1 - (so.p < 0.07 ? 1 : 0), o: { kind: 'shoot' } };
      for (const m of this.mates(H)) for (const lofted of [false, true]) {
        if (!this.inPassRange(H, m, lofted) || (lofted && this.cdist(H, m) < 3)) continue;
        const run = out.get(m), [mc, mr] = run && run.kind === 'move' ? [run.c, run.r] : [m.c, m.r];
        const od = this.passOdds(H, m, lofted), v = this.value(side, mc, mr) - cur;
        const ev = od.p * (v + 0.12 + P.pass + this.shotOdds({ ...m, c: mc, r: mr }).p * 0.3) - (1 - od.p) * dg;
        if (ev > best.ev) best = { ev, o: { kind: lofted ? 'long' : 'pass', to: m } };
      }
      for (const [c, r] of this.reach(H)) {
        if (used.has(c + ',' + r)) continue;
        const rk = this.dribbleRisk(H, this.pathTo(H, c, r)), v = this.value(side, c, r) - cur;
        const ev = rk.keep * v - (1 - rk.keep) * dg + this.shotOdds({ ...H, c, r }).p * 0.3 + P.dribble;
        if (ev > best.ev) best = { ev, o: { kind: 'dribble', c, r } };
      }
      // Ego (or Flow): carry it, then finish it -- if that square is a real chance
      if (best.o.kind === 'dribble' && (this.egoAvail(H) || this.sssOf(H) === 'flow')) {
        const sp = this.shotOdds({ ...H, c: best.o.c, r: best.o.r }).p;
        if (sp >= 0.16 && (this.sssOf(H) === 'flow' || this.r() < 0.7)) best.o = { ...best.o, ego: true, then: { kind: 'shoot' } };
      }
      out.set(H, best.o);
      // an Egoist next to the ball with a better look takes it himself (not on your team: you give that order)
      for (const m of this.mates(H)) {
        if (!this.canOvertake(m) || this.ctl(m) || (side === this.human && !this.only)) continue;
        if (this.shotOdds(m).p > this.shotOdds(H).p + 0.06 && this.r() < 0.45) { out.set(m, { kind: 'overtake' }); break; }
      }
    } else if (H) {
      // out of possession: the nearest presses, the next screens the lane, the rest mark the most dangerous men
      const ds = mine.filter(p => !p.gk).sort((a, b) => this.cdist(a, H) - this.cdist(b, H));
      if (ds[0]) out.set(ds[0], { kind: 'press' });
      const mt = (this.ment && this.ment[side]) || 0;
      if (ds[1] && (mt > 0 || ['hothead', 'workhorse'].includes(ds[1].p.persona)) && this.cdist(ds[1], H) <= 2) out.set(ds[1], { kind: 'press' });   // attacking: two hunt the ball
      if (mt < 0 && ds[2]) { const c = clamp(H.c - this.dirOf(H.side) * 2, 0, this.C - 1); out.set(ds[2], { kind: 'zone', c, r: clamp(H.r, 1, this.R - 2) }); }   // defensive: a second screen
      if (ds[1] && !out.has(ds[1])) { const c = clamp(H.c - this.dirOf(H.side), 0, this.C - 1); out.set(ds[1], { kind: 'zone', c, r: H.r }); }
      const threats = this.players.filter(o => o.side !== side && !o.gk && o !== H).sort((a, b) => this.toGoal(a.side, a.c, a.r) - this.toGoal(b.side, b.c, b.r));
      for (const d of ds.slice(2)) {
        const t = threats.find(o => ![...out.values()].some(q => q.kind === 'mark' && q.who === o));
        out.set(d, t ? { kind: 'mark', who: t } : { kind: 'hold' });
      }
    } else for (const p of mine) out.set(p, { kind: 'hold' });
    const gk = mine.find(p => p.gk);
    if (gk && !out.has(gk)) {
      const thr = H && H.side !== side ? this.toGoal(H.side, H.c, H.r) : 99;
      const through = thr < 3 && !this.opps(H).some(o => !o.gk && this.toGoal(H.side, o.c, o.r) < thr);
      out.set(gk, { kind: through && (gk.s.block || 60) >= 65 ? 'come' : thr < this.C / 3 ? 'narrow' : 'hold' });
    }
    return out;
  }

  // ------------------------------------------------------------------ play phase (real time)
  startPlay() {
    this.state = 'play'; this.playT = 0; this.clashN = 0; this.act = null;
    for (const side of [0, 1]) for (const [p, o] of this.plans[side]) p.order = o;
    this.reveal = this.human >= 0 ? { t: this.rt || 0, orders: [...this.plans[1 - this.human]] } : null;
    // the squares a man was given are the squares he covers this phase: pace him to get there in time
    for (const p of this.players) {
      p.boost = null; const o = p.order;
      if (o && (o.kind === 'move' || o.kind === 'dribble' || o.kind === 'call')) {
        const [x, y] = this.centre(o.c, o.r), need = hyp(x - p.x, y - p.y) / (this.K.PLAY * 0.8), v = p.vmax * (o.kind === 'dribble' ? 0.86 : 1);
        if (need > v) p.boost = { k: Math.min(1.8, need / v), t: 99 };
      }
    }
    let H = this.hold;
    // Overtake: the Egoist takes the ball off his own man and goes himself (team chemistry pays for it)
    const ot = H && this.players.find(p => p.side === H.side && p.order && p.order.kind === 'overtake' && this.canOvertake(p));
    if (ot) {
      const from = H; this.ball.owner = ot; this.ball.last = ot; this.hold = ot; H = ot;
      this.chem = this.chem || [100, 100]; this.chem[ot.side] = Math.max(40, this.chem[ot.side] - 12);
      from.order = { kind: 'hold' }; from.stun = 0.5; this.anim(from, 'appeal');
      this.log('overtake', ot.side, ot, this.say(`${ot.p.name} takes it off ${from.p.name}'s feet! OVERTAKE!`, `${ot.p.name} won't wait — he steals it from his own team-mate!`));
      const so = this.shotOdds(ot);
      if (so.p >= 0.1) ot.order = { kind: 'shoot' };
      else { const cells = this.reach(ot).sort((a, b) => this.fwd(ot.side, b[0]) - this.fwd(ot.side, a[0])); ot.order = cells[0] ? { kind: 'dribble', c: cells[0][0], r: cells[0][1] } : { kind: 'hold' }; }
      this.highlight = { kind: 'ego', player: ot, ego: this.egoKey(ot) };
    }
    const o = H && H.order;
    if (H && o && o.ego) {
      if (this.sssOf(H) !== 'flow') { H.egoDone = true; this.egoCount && this.egoCount[H.side]++; }
      this.log('ego', H.side, H, this.say(`${H.p.name}'s EGO awakens!`, `${H.p.name} decides this is HIS moment!`), { kind: this.egoKey(H), name: (EGO[this.egoKey(H)] || {}).name });
      if (!this.highlight) this.highlight = { kind: 'ego', player: H, ego: this.egoKey(H) };
      this.gainSpirit(H, 20);
    }
    if (H && o && (o.kind === 'pass' || o.kind === 'long' || o.kind === 'shoot')) this.act = { t: this.K.WINDUP, pl: H, o };
    if (this.onPlay) this.onPlay();
  }
  reachOf(o) { return 0.75 + (o.s.defense || 60) / 220 + (o.order && o.order.kind === 'zone' ? 0.45 : 0); }
  // how many men can reach this carry (honest: each is a likely clash)
  threats(pl, c, r) { return this.dribbleRisk(pl, this.pathTo(pl, c, r)).likely; }
  zoneR(o) { if (this.sssOf(o) === 'domain') return 2 * Math.min(this.cw, this.ch); return (1 + clamp(((o.s.defense || 60) - 60) / 60, 0, 0.5)) * Math.min(this.cw, this.ch); }
  target(pl) {
    const o = pl.order, b = this.ball, H = this.hold;
    if (!o || o.kind === 'hold') return this.centre(pl.c, pl.r);
    switch (o.kind) {
      case 'move': case 'dribble': case 'call': return this.centre(o.c, o.r);
      case 'press': { const c = b.owner; return c && c.side !== pl.side ? [c.x + c.vx * 0.35, c.y + c.vy * 0.35] : H ? [H.x, H.y] : [pl.x, pl.y]; }   // hunt him down
      case 'mark': {                                                   // goal-side of his man; a sharper forward (Offense) leaves him a step behind
        const w = o.who, d = this.dirOf(w.side), lag = clamp(((w.s.offense || 60) - (pl.s.defense || 60)) / 40, 0, 0.9);
        return [w.x - d * 1.2 - w.vx * lag, w.y - w.vy * lag];
      }
      case 'come': {                                                  // off his line at the carrier, to the edge of his box
        const c = b.owner || b, gx = this.goalX(1 - pl.side), d = this.dirOf(1 - pl.side);
        const fx = gx + d * Math.min(Math.abs(c.x - gx) * 0.7, 9);
        return [fx, WID / 2 + (c.y - WID / 2) * 0.6];
      }
      case 'narrow': {                                                // a couple of steps out, on the line from the ball to the goal centre
        const c = b.owner || b, gx = this.goalX(1 - pl.side), d = this.dirOf(1 - pl.side), k = 2.2 / Math.max(2.2, hyp(c.x - gx, c.y - WID / 2));
        return [gx + (c.x - gx) * k + d * 0.4, WID / 2 + (c.y - WID / 2) * k];
      }
      case 'zone': {
        const [zx, zy] = this.centre(o.c, o.r), R = this.zoneR(pl);
        const bx = b.owner ? b.owner.x : b.x, by = b.owner ? b.owner.y : b.y;
        return hyp(bx - zx, by - zy) < R ? [bx, by] : [zx, zy];          // anything entering his zone, he goes for
      }
    }
    return [pl.x, pl.y];
  }
  playStep(dt) {
    const b = this.ball, K = this.K;
    this.playT += dt;
    for (const pl of this.players) {
      const fl = b.fly && b.flight && b.flight.decided ? b.flight : null;
      const [tx, ty] = pl.cutTo ? pl.cutTo : fl && pl === fl.to && pl.order && pl.order.kind !== 'move' && pl.order.kind !== 'call' ? [b.fly.x1, b.fly.y1] : this.target(pl);
      pl.tx = clamp(tx, 0.5, LEN - 0.5); pl.ty = clamp(ty, 0.5, WID - 0.5);
      const ok = pl.order && pl.order.kind;
      pl.urg = ok === 'press' || ok === 'zone' || ok === 'come' ? 1 : ok === 'mark' ? 0.95 : ok === 'dribble' ? 0.9 : 0.85;
    }
    // Ego / Flow: once the carry is done (or most of the phase gone), the second action
    { const H = b.owner, o = H && H.order;
      if (o && o.then && !this.act && !b.fly && (hyp(H.x - H.tx, H.y - H.ty) < 0.8 || this.playT > K.PLAY * 0.7)) { this.act = { t: this.playT + 0.05, pl: H, o: o.then }; o.then = null; } }
    // the man on the ball plays it after his wind-up
    if (this.act && b.owner !== this.act.pl) this.act = null;                      // lost it before he could play it
    if (this.act && this.playT >= this.act.t) { const a = this.act; this.act = null; this.launch(a.pl, a.o); return; }
    // a pass on its way: anyone who gets to its path in time can cut it out
    if (b.fly && b.flight && !b.flight.decided && b.flight.kind !== 'shot' && b.z < 1.3) {
      for (const o of this.players) {
        if (o.side === b.flight.from.side || o.tried || o.gk) continue;
        if (hyp(o.x - b.x, o.y - b.y) > this.reachOf(o)) continue;
        o.tried = true;
        const F = b.flight, ps = F.from.s.pass || 60;
        const q = clamp(0.28 + ((o.s.defense || 60) - ps) / 150 + (o.order && o.order.kind === 'zone' ? 0.15 : 0) - (F.kind === 'long' ? 0.1 : 0), 0.05, 0.8);
        if (this.r() < q) {
          b.fly = null; b.flight = null; this.give(o);
          o.face = [F.from.x - o.x, F.from.y - o.y]; this.anim(o, b.z > 0.9 ? 'header_defend' : 'intercept');
          this.log('intercept', o.side, o, this.say(`${o.p.name} steps in and cuts it out!`, `Read it! ${o.p.name} intercepts.`));
          this.gainSpirit(o, 8);
          break;
        }
      }
    }
    // the carrier runs into a defender: a clash
    const H = b.owner;
    if (H && this.sssOf(H) === 'flow' && H.flowSkip !== this.phaseNo) {
      const o = this.opps(H).find(q => !q.gk && hyp(q.x - H.x, q.y - H.y) < K.CLASH_R);
      if (o) { H.flowSkip = this.phaseNo; o.stun = 1.2; this.anim(o, 'whiff'); this.log('dribble', H.side, H, `${H.p.name} flows straight past ${o.p.name}.`); }
    }
    if (H && !b.fly && this.clashN < K.MAX_CLASH && H.clashed !== this.phaseNo && !this.act) {
      const o = this.opps(H).filter(q => (!q.gk || this.inBox(q.side, ...this.cellOf(H.x, H.y))) && q.clashed !== this.phaseNo && q.stun <= 0)
        .sort((a, c) => hyp(a.x - H.x, a.y - H.y) - hyp(c.x - H.x, c.y - H.y))[0];
      if (o && hyp(o.x - H.x, o.y - H.y) < K.CLASH_R) { this.startClash(H, o); return; }
    }
    if (this.playT >= K.PLAY && !b.fly && !this.recv && !this.scripts.length && !this.act && !(b.owner && b.owner.order && b.owner.order.then)) this.endPlay();
    if (this.playT >= K.PLAY * 2.5 && !this.scripts.length) { this.act = null; if (!b.fly) this.endPlay(); }      // never hang a phase
  }
  launch(pl, o) {
    const b = this.ball;
    if (o.kind === 'shoot') { this.resolveShot(pl); return; }
    const to = o.to, lofted = o.kind === 'long';
    if (!to || !this.players.includes(to)) { if (o.kind !== 'shoot') return; }
    const od = this.passOdds(pl, to, lofted);
    if (od.ab) { this.spend(pl, od.ab); this.fire2(pl, od.ab, to); }
    this.stats.passes[pl.side]++;
    // the odds you were shown are the odds you get: the pass is decided as it is struck. A good one finds the
    // receiver where his run takes him; a bad one is cut out by the best-placed defender (or overhit into space).
    const ok = this.r() < od.p;
    const [ax0, ay0] = to.order && (to.order.kind === 'move' || to.order.kind === 'call') ? this.centre(to.order.c, to.order.r) : [to.x, to.y];
    let tx = clamp(ax0, 0.5, LEN - 0.5), ty = clamp(ay0, 0.5, WID - 0.5), cutter = null;
    { // how far along his run he can be when it arrives
      const d0 = hyp(tx - pl.x, ty - pl.y), T0 = lofted ? clamp(0.6 + d0 / 22, 0.7, 2.0) : clamp(d0 / 17, 0.35, 1.6), run = hyp(tx - to.x, ty - to.y), can = (to.vmax || 7) * (T0 + 0.3) * 0.8;
      if (run > can) { const k = can / run; tx = to.x + (tx - to.x) * k; ty = to.y + (ty - to.y) * k; }
    }
    if (!ok) {
      // the defender who can get to the line of the pass in time cuts it out where he meets it
      const D = hyp(tx - pl.x, ty - pl.y), TT = lofted ? clamp(0.6 + D / 22, 0.7, 2.0) : clamp(D / 17, 0.35, 1.6);
      let best = null;
      for (const o of this.opps(pl)) {
        if (o.gk && !this.inBox(o.side, ...this.cellOf(tx, ty))) continue;
        for (let u = lofted ? 0.85 : 0.2; u <= 1.001; u += 0.1) {
          const px = pl.x + (tx - pl.x) * u, py = pl.y + (ty - pl.y) * u, tBall = 0.3 + TT * u, tMan = hyp(o.x - px, o.y - py) / ((o.vmax || 7) * 0.8);
          if (tMan <= tBall && (!best || tBall < best.t)) { best = { o, x: px, y: py, t: tBall }; break; }
        }
      }
      if (best) { tx = best.x; ty = best.y; cutter = best.o; cutter.order = { kind: 'hold' }; cutter.cutTo = [tx, ty]; cutter.urg = 1; }
      else {                                                         // nobody gets there: overhit, it runs loose
        const ux = (tx - pl.x) / (D || 1), uy = (ty - pl.y) / (D || 1);
        tx = clamp(tx + ux * 5 + (this.r() - 0.5) * 3, 0.5, LEN - 0.5); ty = clamp(ty + uy * 5 + (this.r() - 0.5) * 3, 0.5, WID - 0.5);
      }
    }
    const d = hyp(tx - pl.x, ty - pl.y), T = lofted ? clamp(0.6 + d / 22, 0.7, 2.0) : clamp(d / 17, 0.35, 1.6);
    pl.face = [tx - pl.x, ty - pl.y];
    const an = this.kickAnimName(pl, lofted ? 'cross' : 'ground', tx, ty);
    const lead = (this.contactT && this.contactT[an]) || 0.25;
    pl.actLead = lead; this.anim(pl, an);
    this.assist = pl;
    pl.pendingKick = { t: lead, t0: lead, fn: () => {
      if (b.owner !== pl) return;
      this.flyBall(tx, ty, T, lofted ? Math.min(6, d * 0.22) : 0.05, () => this.arrive(to, tx, ty, ok ? to : cutter), lofted ? 1.0 : 0);
      b.flight = { kind: lofted ? 'long' : 'pass', from: pl, to, decided: true };
      if (ok) to.cutTo = [tx, ty];                                    // he runs onto it
      b.last = pl; this.hold = null;
    } };
  }
  // the ball lands: the intended man if he got there, otherwise whoever is nearest
  arrive(to, x, y, decided = null) {
    const b = this.ball; b.flight = null;
    const near = this.players.filter(p => !p.gk || this.inBox(p.side, ...this.cellOf(x, y))).sort((a, c) => hyp(a.x - x, a.y - y) - hyp(c.x - x, c.y - y));
    const who = decided || (hyp(to.x - x, to.y - y) < 2.2 ? to : near[0]);
    for (const p of this.players) p.cutTo = null;
    this.give(who); who.face = [x - who.x || 1, y - who.y];
    this.anim(who, b.z > 1 ? 'chest' : 'trap');
    if (who.side !== to.side) this.log('intercept', who.side, who, this.say(`${who.p.name} gets there first.`, `Loose — ${who.p.name} pounces.`));
    else { this.log('pass', who.side, this.assist, '', { to: who.p.id }); this.gainSpirit(this.assist, 3); this.gainSpirit(who, 4); }
    who.order = { kind: 'hold' };
  }

  // back to kick-off positions at a jog; anyone not there yet carries on while you plan (no teleports)
  walkAll() { this.queue({ k: 'run', moves: this.players.slice(), calm: true, noSnap: true, max: 3.5 }); }
  // a kick-off: the ball goes straight to the taker's feet (the next frame draws it there, no slide from the net)
  kickoff(...a) { super.kickoff(...a); const b = this.ball, o = b.owner; if (o) { b.x = o.x + this.dirOf(o.side) * 0.5; b.y = o.y; b.fly = null; this.recv = null; } }
  // the ball changes hands without teleporting: close enough and it is at his feet, otherwise it rolls to him
  // (he comes to meet it) and is his once it arrives. The logical holder changes at once.
  give(pl) {
    const b = this.ball; this.hold = pl; b.last = pl;
    if (hyp(b.x - pl.x, b.y - pl.y) < 1.1) { b.owner = pl; this.recv = null; }
    else { b.owner = null; this.recv = pl; }
  }
  stepRecv(dt) {
    const b = this.ball, R = this.recv; if (!R || b.fly) return;
    if (b.owner && b.owner !== R) { this.recv = null; return; }
    const dx = R.x - b.x, dy = R.y - b.y, d = hyp(dx, dy);
    if (d < 0.7) { b.owner = R; this.recv = null; return; }
    const v = Math.min(d / dt, 9);                                 // a real roll, not a tow-rope
    b.x += dx / d * v * dt; b.y += dy / d * v * dt; b.vx = 0; b.vy = 0; b.z = 0;
    R.tx = b.x; R.ty = b.y; R.urg = 1;
  }

  // ------------------------------------------------------------------ clashes
  clashOdds(att, def, aPick, dPick) {
    const K = this.K;
    const a = (att.s.dribble || 60) * 0.7 + (att.s.speed || 60) * 0.3, d = (def.s.defense || 60) * 0.75 + (def.s.speed || 60) * 0.25;
    let p = 0.5 + (a - d) * K.STAT_K + (RPS[aPick][dPick] || 0) * K.READ + (dPick === 'tackle' ? -0.07 : dPick === 'block' ? 0.03 : 0) + (aPick === 'shield' ? -0.05 : aPick === 'dribble' ? 0.02 : 0);   // Tackle: the big swing; Block: the safe one
    p += (att.stamina - def.stamina) * 0.1;
    const aab = this.abBonus(att, 'dribble'), dab = this.abBonus(def, 'defend');
    if (aab) p += 0.05 * TIERS[aab.tier].val;
    if (dab) p -= 0.05 * TIERS[dab.tier].val;
    if (aab && dab) p += (TIERS[aab.tier].val - TIERS[dab.tier].val) * 0.03;
    if (this.sssOf(def) === 'domain') p -= 0.12;                      // Domain: he wins the close ones
    if (this.sssOf(att) === 'flow') p += 0.1;
    return { p: clamp(p, 0.12, 0.88), aab, dab };
  }
  // what a man tends to do in a clash: his personality and his tools. Shown in the face-off, so a read is a read.
  tendency(pl, attacking) {
    const st = pl.s, per = pl.p.persona;
    const w = attacking
      ? { dribble: (st.dribble || 60) / 60, shield: 1.1 - ((st.speed || 60) - 60) / 120, release: (st.pass || 60) / 60 }
      : { tackle: (st.defense || 60) / 60, jockey: (st.speed || 60) / 60, block: 1 };
    const lean = { showman: ['dribble', 'jockey'], egoist: ['dribble', 'tackle'], maestro: ['release', 'block'], team: ['release', 'block'], hothead: ['shield', 'tackle'], workhorse: ['shield', 'jockey'], ice: [null, null] }[per];
    if (lean) { const k = lean[attacking ? 0 : 1]; if (k && w[k] != null) w[k] *= 2; }
    // a human's own habits: the AI remembers what you picked
    const h = this.habits && this.ctl(pl) && this.habits[attacking ? 'att' : 'def'];
    const ht = h ? Object.values(h).reduce((a, b) => a + b, 0) : 0;
    if (ht) for (const k in w) w[k] = w[k] * 0.4 + ((h[k] || 0) / ht) * 3 * 0.6 + 0.1;
    const t = Object.values(w).reduce((a, b) => a + b, 0);
    for (const k in w) w[k] /= t;
    return w;
  }
  favourite(pl, attacking) { const w = this.tendency(pl, attacking); return Object.entries(w).sort((a, b) => b[1] - a[1])[0]; }
  sampleW(w) { let x = this.r(); for (const [k, v] of Object.entries(w)) { x -= v; if (x <= 0) return k; } return Object.keys(w)[0]; }
  aiPick(pl, moves, versus) {
    const attacking = versus === 'def', other = this.fo ? (attacking ? this.fo.def : this.fo.att) : null;
    // a read: guess what the other man will do from his tendency and pick what beats it; otherwise play to type
    if (other && this.r() < this.K.AI_READ + (pl.p.persona === 'ice' ? 0.15 : 0)) {
      const theirs = this.sampleW(this.tendency(other, !attacking));
      const beats = attacking ? ATT_MOVES.filter(m => RPS[m][theirs] === 1) : DEF_MOVES.filter(m => RPS[theirs][m] === -1);
      const safe = attacking ? ATT_MOVES.filter(m => RPS[m][theirs] === 0) : DEF_MOVES.filter(m => RPS[theirs][m] === 0);
      const pool = beats.length ? beats : safe;
      if (pool.length) return pool[Math.floor(this.r() * pool.length)];
    }
    return this.sampleW(this.tendency(pl, attacking));
  }
  startClash(att, def) {
    this.state = 'clash'; this.clashN++;
    att.clashed = def.clashed = this.phaseNo;
    att.vx *= 0.3; att.vy *= 0.3; def.vx *= 0.3; def.vy *= 0.3;
    att.face = [def.x - att.x, def.y - att.y]; def.face = [att.x - def.x, att.y - def.y];
    const human = this.human;
    void human; this.fo = { att, def, aPick: null, dPick: null };
    if (!this.ctl(att)) this.fo.aPick = this.aiPick(att, ATT_MOVES, 'def');
    if (!this.ctl(def)) this.fo.dPick = this.aiPick(def, DEF_MOVES, 'att');
    this.fo.t0 = this.rt || 0;
    if (this.fo.aPick && this.fo.dPick) this.resolveClash();
    else if (this.onClash) this.onClash(this.fo);                  // the human's pick comes from the face-off UI (timed)
  }
  pickClash(aPick, dPick) {
    const C = this.fo; if (!C || C.resolved) return;
    this.habits = this.habits || { att: {}, def: {} };
    if (aPick && !C.aPick && this.ctl(C.att)) this.habits.att[aPick] = (this.habits.att[aPick] || 0) + 1;
    if (dPick && !C.dPick && this.ctl(C.def)) this.habits.def[dPick] = (this.habits.def[dPick] || 0) + 1;
    if (!C.aPick) C.aPick = aPick; if (!C.dPick) C.dPick = dPick;
    if (C.aPick && C.dPick) this.resolveClash();
  }
  resolveClash() {
    const C = this.fo, { att, def, aPick, dPick } = C;
    C.resolved = true;
    const od = this.clashOdds(att, def, aPick, dPick);
    if (od.aab) { this.spend(att, od.aab); this.fire2(att, od.aab, def); }
    if (od.dab) { this.spend(def, od.dab); this.fire2(def, od.dab, att); }
    const won = this.r() < od.p;
    C.won = won; C.p = od.p; this.hitStop = 0.14; this.impact = { t: this.rt || 0, kind: 'clash' };
    this.log('clash', att.side, att, '', { aPick, dPick, won });
    if (won) {
      this.gainSpirit(att, 8);
      if (aPick === 'release') {
        // out of the duel with the ball moved on: his planned pass / shot, or the nearest free man
        const o = att.order && ['pass', 'long', 'shoot'].includes(att.order.kind) ? att.order : null;
        const mate = this.mates(att).filter(m => !m.gk).sort((a, c) => this.passOdds(att, c).p - this.passOdds(att, a).p)[0];
        const go = o || (mate ? { kind: 'pass', to: mate } : { kind: 'shoot' });            // nobody to find: he has a go himself
        this.queue({ k: 'call', fn: () => { this.state = 'play'; if (this.ball.owner === att) this.launch(att, go); } });
      } else if (aPick === 'shield') {
        this.log('dribble', att.side, att, this.say(`${att.p.name} shields it from ${def.p.name}.`, `Strong! ${att.p.name} holds him off.`));
        def.stun = 0.6; this.anim(att, 'shield_loop'); this.queue({ k: 'wait', wait: 0.5, fn: null });
      } else {
        this.log('dribble', att.side, att, this.say(`${att.p.name} skips past ${def.p.name}!`, `${att.p.name} leaves ${def.p.name} for dead!`));
        def.stun = 1.4;
        this.queue({ k: 'beat', att, def, to: [att.c, att.r] });
      }
    } else {
      this.gainSpirit(def, 8);
      if (dPick === 'block' && aPick === 'release') {
        this.log('block', def.side, def, this.say(`${def.p.name} blocks it!`, `Charged down by ${def.p.name}!`));
      } else this.log('tackle', def.side, def, this.say(`${def.p.name} wins it!`, `Brilliant challenge from ${def.p.name}!`));
      // a Tackle that wins takes it clean; a Jockey or Block only knocks it loose (whoever is quickest to it has it)
      if (dPick === 'tackle') { this.hold = def; att.stun = 1.0; this.queue({ k: 'tackle', att, def, won: true }); }
      else { att.stun = 0.6; this.queue({ k: 'loose', att, def }); }
    }
    this.queue({ k: 'call', fn: () => { this.fo = null; if (this.state === 'clash') this.state = 'play'; } });
  }

  passOdds(pl, to, lofted) {
    const od = super.passOdds(pl, to, lofted), ch = (this.chem || [100, 100])[pl.side];
    od.p = clamp(od.p * (0.9 + ch / 1000), 0.02, 0.98); return od;
  }

  // ------------------------------------------------------------------ shots
  // odds from where he actually stands (mid-phase) and the keeper's order: Come smothers close shots but leaves
  // the goal open from range; Narrow is a smaller edge on the near angles
  shotOdds(pl) {
    const live = this.state === 'play' || this.state === 'shot';
    const q = live ? Object.assign(Object.create(Object.getPrototypeOf(pl)), pl, (([c, r]) => ({ c, r }))(this.cellOf(pl.x, pl.y))) : pl;
    const od = super.shotOdds(q), gk = this.keeper(1 - pl.side), go = gk && gk.order && gk.order.kind;
    od.save = clamp(od.save - this.K.SAVE_EDGE, 0.03, 0.95);           // tuned for 10-phase halves: a built chance should go in
    if (go === 'come') od.save = clamp(od.save + (od.d < 9 ? 0.14 : -0.1), 0.05, 0.92);
    else if (go === 'narrow') od.save = clamp(od.save + (od.d < 14 ? 0.06 : 0.02), 0.05, 0.92);
    if (pl.p && pl.p.persona === 'ice') od.on = Math.min(0.97, od.on + 0.05);
    if (this.sssOf(pl) === 'flow') od.blocks = [];                   // Flow: nothing gets in the way of the shot
    if (gk && this.sssOf(gk) === 'wall') od.save = clamp(od.save + 0.25, 0.05, 0.95);
    od.p = clamp(od.on * (1 - od.save) * od.blocks.reduce((t, [, b]) => t * (1 - b), 1), 0.01, 0.92);
    return od;
  }
  resolveShot(pl) {
    const od = this.shotOdds(pl), gk = this.keeper(1 - pl.side);
    this.stats.shots[pl.side]++; this.hitStop = 0.1; this.impact = { t: this.rt || 0, kind: 'shot' };
    if (od.ab) { this.spend(pl, od.ab); this.fire2(pl, od.ab, gk); }
    if (pl.sss && !pl.sssUsed) { pl.sssUsed = true; this.log('sss', pl.side, pl, `${pl.p.name} awakens: SSS!`); }
    const assist = this.assist && this.assist.side === pl.side && this.assist !== pl ? this.assist : null;
    let result = 'goal', by = gk;
    for (const [o, q] of od.blocks) if (this.r() < q) { result = 'block'; by = o; break; }
    if (result === 'goal' && this.r() > od.on) result = 'miss';
    if (result === 'goal' && gk && this.r() < od.save) result = 'save';
    this.state = 'shot';
    this.hold = result === 'block' ? by : gk;
    // the result is decided now, but nothing is announced (score, commentary, callouts) until the ball gets there
    const onArrive = () => {
      if (result === 'block') this.log('block', by.side, by, this.say(`${by.p.name} throws himself in the way!`, `Blocked by ${by.p.name}!`));
      else if (result === 'miss') this.log('shot', pl.side, pl, this.say(`${pl.p.name} lets fly... wide.`, `Over the bar from ${pl.p.name}.`));
      else if (result === 'save') { this.log('save', gk.side, gk, this.say(`${gk.p.name} saves!`, `What a stop from ${gk.p.name}!`)); if (od.kab) { this.spend(gk, od.kab); this.fire2(gk, od.kab, pl); } }
      else {
        this.score[pl.side]++;
        for (const p of this.players) if (p.side === pl.side) this.gainSpirit(p, 8);
        this.scorers.push({ side: pl.side, id: pl.p.id, assist: assist ? assist.p.id : null, t: this.clock });
        this.log('goal', pl.side, pl, `GOAL! ${pl.p.name}${this.say(' — what a finish!', ' — clinical!', ' — the crowd erupts!', '')} — ${this.score[0]}-${this.score[1]}`, { score: [...this.score], assist: assist ? assist.p.id : null });
      }
      if (result !== 'goal') this.hitStop = 0.08;
    };
    if (this.instant) onArrive();
    this.queue({ k: 'shot', from: pl, result, by, onArrive: this.instant ? null : onArrive });
    if (result === 'goal') {
      const conceding = 1 - pl.side;
      this.queue({ k: 'call', fn: () => { this.applySubs(); this.kickoff(conceding, false); this.walkAll(); } });
      this.queue({ k: 'call', fn: () => this.nextPhase(true) });
    } else this.queue({ k: 'call', fn: () => this.endPlay(true) });
  }

  // ------------------------------------------------------------------ phase end
  endPlay(force = false) {
    if (this.state !== 'play' && !force) return;
    for (const p of this.players) p.boost = null;
    this.state = 'settle';
    // everyone settles onto the square he ended up in (the man on the ball first)
    for (const p of this.players) { p.c = p.r = -9; }
    const order = [...this.players].sort((a, b) => (b === this.hold) - (a === this.hold) || (b.gk ? 1 : 0) - (a.gk ? 1 : 0));
    for (const p of order) {
      let [c, r] = this.cellOf(p.x, p.y);
      if (p.gk && !this.inBox(p.side, c, r)) [c, r] = this.gkHome(p);
      if (!this.free(c, r)) [c, r] = this.nearestFree(c, r);
      this.place(p, c, r);
      p.order = null;
    }
    const b = this.ball;
    if (!b.owner && !b.fly) {                                        // a loose ball at the whistle: nearest man has it
      const n = [...this.players].sort((a, c) => hyp(a.x - b.x, a.y - b.y) - hyp(c.x - b.x, c.y - b.y))[0];
      this.give(n);
    } else if (b.owner) this.hold = b.owner;
    // no waiting for everyone to walk to his square: they drift there while you plan the next phase
    for (const p of this.players) { [p.tx, p.ty] = this.centre(p.c, p.r); p.urg = 0.7; }
    this.queue({ k: 'wait', wait: 0.25, fn: null });
    this.queue({ k: 'call', fn: () => this.nextPhase() });
  }
  nextPhase(afterGoal = false) {
    void afterGoal;
    this.phaseNo++;
    const per = this.phasesPerHalf();
    if (this.extra && this.score[0] !== this.score[1]) { this.log('goldengoal', 0, null, 'GOLDEN GOAL! It\'s over.'); this.finish(); return; }
    if (this.phaseNo >= per * 2) {
      if (!this.knockout || this.score[0] !== this.score[1]) { this.finish(); return; }
      // a knockout level at the end: golden goal for a few phases, then keeper against taker
      if (!this.extra) { this.extra = 1; this.log('overtime', 0, null, `${this.score[0]}-${this.score[1]}. Golden goal: next goal wins!`); this.applySubs(); this.kickoff(this.r() < 0.5 ? 0 : 1, false); this.walkAll(); this.queue({ k: 'call', fn: () => this.beginPlan() }); return; }
      if (this.phaseNo < per * 2 + this.K.GG_PHASES) { this.extra++; this.beginPlan(); return; }
      this.startShootout(); return;
    }
    if (this.phaseNo === per && this.half === 1) {
      this.half = 2; this.swap = true;
      this.log('halftime', 0, null, `Half-time: ${this.score[0]}-${this.score[1]}`);
      for (const p of this.players) p.stamina = Math.min(1, p.stamina + 0.12);
      this.applySubs(); this.kickoff(1, false); this.walkAll();
      this.queue({ k: 'call', fn: () => this.beginPlan() });
      return;
    }
    this.beginPlan();
  }

  // ------------------------------------------------------------------ shootout: keeper against taker
  // A coin flip decides who goes first. Each kick the taker picks a corner (Left / Centre / Right) and the keeper
  // picks where to go: guess right and he probably saves it; guess wrong and it's probably in. Five each, then
  // sudden death.
  startShootout() {
    this.state = 'pens'; this.extra = 0;
    const first = this.r() < 0.5 ? 0 : 1;
    this.so = { first, n: 0, score: [0, 0], taken: [0, 0], kicks: [[], []], order: [0, 1].map(sd => this.players.filter(p => p.side === sd && !p.gk).sort((a, b) => (b.s.shoot || 60) - (a.s.shoot || 60))) };
    this.log('shootout', first, null, `Penalties! The coin falls for ${this.teams[first].name}: they go first.`);
    this.nextKick();
  }
  nextKick() {
    const S = this.so, side = S.n % 2 === 0 ? S.first : 1 - S.first;
    const ord = S.order[side], taker = ord[S.taken[side] % ord.length], gk = this.keeper(1 - side);
    const gx = this.goalX(side), d = this.dirOf(side), spot = Math.min(11, LEN / 6);
    for (const p of this.players) { if (p === taker || p === gk) continue; p.tx = LEN / 2 + (p.side ? 1 : -1) * 2; p.ty = WID / 2 + ((this.players.indexOf(p) % 7) - 3) * 1.6; p.urg = 0.7; }
    taker.x = taker.tx = gx - d * (spot + 1.2); taker.y = taker.ty = WID / 2; taker.face = [d, 0];
    if (gk) { gk.x = gk.tx = gx - d * 0.6; gk.y = gk.ty = WID / 2; gk.face = [-d, 0]; }
    const b = this.ball; b.fly = null; b.owner = taker; b.last = taker; this.hold = taker; b.x = gx - d * spot; b.y = WID / 2;
    this.pen = { side, taker, gk, tPick: this.ctl(taker) ? null : PEN[Math.floor(this.r() * 3)], kPick: gk && this.ctl(gk) ? null : PEN[Math.floor(this.r() * 3)], t0: this.rt || 0 };
    this.state = 'pens';
    if (this.pen.tPick && this.pen.kPick) this.queue({ k: 'wait', wait: 0.9, fn: null }), this.queue({ k: 'call', fn: () => this.resolveKick() });
  }
  pickPen(tPick, kPick) {
    const P = this.pen; if (!P || P.done) return;
    if (!P.tPick && tPick) P.tPick = tPick; if (!P.kPick && kPick) P.kPick = kPick;
    if (P.tPick && P.kPick) this.resolveKick();
  }
  resolveKick() {
    const P = this.pen, S = this.so; if (!P || P.done) return; P.done = true;
    const sh = P.taker.s.shoot || 60, sv = P.gk ? (P.gk.s.save || 60) * 0.5 + (P.gk.s.reaction || 60) * 0.5 : 40;
    const right = P.tPick === P.kPick, ice = P.taker.p.persona === 'ice' ? 0.05 : 0;
    const pIn = right ? clamp(0.3 + (sh - sv) / 150 + ice, 0.1, 0.55) : clamp(0.9 + (sh - 70) / 300 + ice, 0.75, 0.97);
    const roll = this.r(), result = roll < pIn ? 'goal' : right ? 'save' : 'miss';
    S.taken[P.side]++; S.n++;
    P.result = result;
    const onArrive = () => {
      if (result === 'goal') S.score[P.side]++;
      S.kicks[P.side].push(result === 'goal');
      this.log(result === 'goal' ? 'pengoal' : 'pen', P.side, P.taker, result === 'goal' ? `${P.taker.p.name} scores. ${S.score[0]}-${S.score[1]} on penalties.` : result === 'save' ? `${P.gk.p.name} guesses right and SAVES from ${P.taker.p.name}!` : `${P.taker.p.name} misses!`, { pens: [...S.score] });
    };
    this.state = 'shot';
    if (this.instant) onArrive();
    this.queue({ k: 'shot', from: P.taker, result, by: P.gk, pen: true, onArrive: this.instant ? null : onArrive });
    this.queue({ k: 'wait', wait: 0.6, fn: null });
    this.queue({ k: 'call', fn: () => { this.pen = null; if (this.penDecided()) { this.pens = [...S.score]; const w = S.score[0] > S.score[1] ? 0 : 1; this.log('fulltime', w, null, `${this.teams[w].name} win ${Math.max(...S.score)}-${Math.min(...S.score)} on penalties!`); this.done = true; this.clock = 5400; } else this.nextKick(); } });
  }
  penDecided() {
    const S = this.so, [a, b] = S.taken, [ga, gb] = S.score;
    if (a <= 5 && b <= 5) { const leftA = 5 - a, leftB = 5 - b; return ga > gb + leftB || gb > ga + leftA || (a === 5 && b === 5 && ga !== gb); }
    return a === b && ga !== gb;
  }

  // ------------------------------------------------------------------ the frame
  step(dt) {
    if (this.hitStop > 0) { this.hitStop -= dt; return; }          // the beat of stillness on a big moment
    this.rt = (this.rt || 0) + dt;
    { const b = this.ball; if (b.last !== this._toucher) { this._toucher = b.last; b.touchT = this.rt; } }
    if (this.highlight) return;
    if (this.pendingGoal) { this.pendingGoal.t -= dt; if (this.pendingGoal.t <= 0) this.pendingGoal = null; }
    for (const pl of this.players) {
      if (pl.pendingKick) { const k = pl.pendingKick; k.t -= dt; if (k.t <= 0) { pl.pendingKick = null; k.fn(); } }
      if (pl.pendingTouch) { const q = pl.pendingTouch; q.t -= dt; if (q.t <= 0) { pl.pendingTouch = null; q.fn(); } }
      if (pl.pendingReact) { const q = pl.pendingReact; q.t -= dt; if (q.t <= 0) { pl.pendingReact = null; if (q.name) this.anim(pl, q.name); } }
      pl.cd -= dt; pl.stun -= dt; if (pl.plant > 0) pl.plant -= dt;
    }
    if (this.state === 'plan' && this.human >= 0 && this.planLeft() <= 0) this.submit();      // time's up: default jobs
    if (this.state === 'clash' && this.fo && !this.fo.resolved && (this.rt || 0) - this.fo.t0 > this.K.CLASH_T)   // no pick in time: a coin-flip guess
      this.pickClash(ATT_MOVES[Math.floor(this.r() * 3)], DEF_MOVES[Math.floor(this.r() * 3)]);
    const scripted = this.scripts.length > 0;
    if (this.state === 'play' && !scripted) this.playStep(dt);
    // the match clock runs through a phase (not in jumps between them)
    if (this.state === 'play' && this.clock0 != null && !this.extra) this.clock = this.clock0 + Math.min(1, (this.playT || 0) / this.K.PLAY) * (2700 / this.phasesPerHalf()) * 0.98;
    if (this.state === 'pens' && this.pen && !this.pen.done && (this.rt || 0) - this.pen.t0 > this.K.CLASH_T) this.pickPen(PEN[Math.floor(this.r() * 3)], PEN[Math.floor(this.r() * 3)]);
    if (this.state === 'play' || this.state === 'plan' || scripted || this.state === 'settle' || this.state === 'shot' || this.state === 'pens')
      for (const pl of this.players) {
        if (this.state === 'clash' && !scripted) continue;
        if (this.state === 'play' && pl.order && pl.order.kind && !scripted) this.drainStamina(pl, dt);
        this.move(pl, dt, pl.urg || 0.6);
      }
    this.separate(dt);
    this.scriptBall(dt);
    this.stepRecv(dt);
    this.runScript(dt);
  }
  // bodies don't stack: anyone closer than a body-width is eased apart (a tackle's lunge and a face-off excepted)
  separate(dt) {
    const P = this.players, R = 0.65, k = Math.min(1, dt * 10);
    for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
      const a = P[i], b = P[j];
      if (a.lunge || b.lunge || a.diveFly || b.diveFly) continue;
      const dx = b.x - a.x, dy = b.y - a.y, d = hyp(dx, dy);
      if (d >= R) continue;
      const ux = d > 1e-3 ? dx / d : (i % 2 ? 1 : -1), uy = d > 1e-3 ? dy / d : 0, push = (R - d) * 0.5 * k;
      // the man on the ball holds his line; the other steps round him
      const wa = this.ball.owner === a ? 0.1 : this.ball.owner === b ? 0.9 : 0.5, wb = 1 - wa;
      a.x -= ux * push * 2 * wa; a.y -= uy * push * 2 * wa; b.x += ux * push * 2 * wb; b.y += uy * push * 2 * wb;
    }
  }
  // the ball at a carrier's feet: led in the direction he is going, turned smoothly (no flicking side to side when
  // he slows or shuffles)
  scriptBall(dt) {
    const b = this.ball, o = b.owner;
    if (!o || b.fly) return super.scriptBall(dt);
    const sp = hyp(o.vx, o.vy);
    let fx, fy;
    if (sp > 1.2) { fx = o.vx / sp; fy = o.vy / sp; } else if (o.face && hyp(o.face[0], o.face[1]) > 0.01) { const f = hyp(o.face[0], o.face[1]); fx = o.face[0] / f; fy = o.face[1] / f; } else { fx = this.dirOf(o.side); fy = 0; }
    const k = Math.min(1, dt * 7);
    b.ldx = (b.ldx ?? fx) + (fx - (b.ldx ?? fx)) * k; b.ldy = (b.ldy ?? fy) + (fy - (b.ldy ?? fy)) * k;
    const L = hyp(b.ldx, b.ldy) || 1, lead = 0.45 + Math.min(sp, 8) * 0.05;
    const gx = o.x + b.ldx / L * lead, gy = o.y + b.ldy / L * lead;
    // a reset (kick-off, a restart) puts the ball on the spot at once -- never towed across the pitch
    const j = hyp(gx - b.x, gy - b.y) > 3 ? 1 : Math.min(1, dt * 16);
    b.x += (gx - b.x) * j; b.y += (gy - b.y) * j; b.z = 0; b.vx = o.vx; b.vy = o.vy; b.vz = 0;
  }
  drainStamina(pl, dt) { const v = hyp(pl.vx, pl.vy); pl.stamina = clamp(pl.stamina - (0.0006 + Math.max(0, v - 4) * 0.0009) * dt * (pl.flags && pl.flags.engine ? 0.6 : 1) * (pl.p.persona === 'workhorse' ? 0.7 : 1) * (1.15 - (pl.s.speed || 60) / 300), 0.1, 1); }
  begin(S) {
    if (S.k === 'wait') { S.wait = S.wait || 0.4; return; }
    if (S.k === 'loose') {
      const { att, def } = S, b = this.ball, a = Math.atan2(att.y - def.y, att.x - def.x) + (this.r() - 0.5) * 1.6, d = 2 + this.r() * 2.5;
      const tx = clamp(att.x + Math.cos(a) * d, 0.5, LEN - 0.5), ty = clamp(att.y + Math.sin(a) * d, 0.5, WID - 0.5);
      def.face = [att.x - def.x, att.y - def.y]; this.anim(def, 'poke'); this.anim(att, 'crossed_stumble');
      b.owner = null; this.hold = null; let done = false;
      for (const p of this.players) if (!p.gk && hyp(p.x - tx, p.y - ty) < 9) { p.tx = tx; p.ty = ty; p.urg = 1; }
      this.flyBall(tx, ty, clamp(d / 9, 0.3, 0.7), 0.3, () => {
        const n = this.players.filter(p => !p.gk || this.inBox(p.side, ...this.cellOf(tx, ty))).sort((p, q) => hyp(p.x - tx, p.y - ty) - hyp(q.x - tx, q.y - ty))[0];
        this.give(n); this.anim(n, 'trap');
        if (n.side === def.side) this.log('tackle', def.side, def, ''); else this.log('dribble', att.side, n, this.say(`It breaks for ${n.p.name}.`, `${n.p.name} picks up the loose ball.`));
        done = true;
      });
      S.until = () => done; S.max = 3;
      return;
    }
    super.begin(S);
  }
  // headless / skip: both sides AI, played to the end without a renderer
  finishInstant() {
    this.human = -1; this.highlight = null;
    if (this.state === 'plan') this.submit();
    if (this.state === 'clash' && this.fo) this.pickClash(this.aiPick(this.fo.att, ATT_MOVES, 'def'), this.aiPick(this.fo.def, DEF_MOVES, 'att'));
    let guard = 0;
    while (!this.done && guard++ < 200000) { if (this.highlight) this.highlight = null; if (this.pen && !this.pen.done && this.state === 'pens') this.pickPen(PEN[Math.floor(this.r() * 3)], PEN[Math.floor(this.r() * 3)]); this.step(1 / 20); }
    if (!this.done) this.finish();
  }
}

export function runWegoHeadless(home, away, seed, opts = {}) {
  const e = new WegoEngine(home, away, seed, { ...opts, human: -1 });
  e.finishInstant();
  return e;
}
