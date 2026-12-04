// Turn-based tactics: the pitch is a grid, the sides take turns, every order is rolled from the Blue Lock stats,
// abilities and Ego, and then acted out by the live engine's bodies, ball and art (the renderer draws it as before).
// Rules run on cells (logical state); playback moves the real bodies to match. Headless / instant mode skips playback.
import { Engine, LEN, WID, GOAL_W } from './engine.js';
import { TIERS } from './abilities.js';

const hyp = Math.hypot, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const G = 9.81;
export const TURNS_PER_HALF = 16;                       // turns for each side in each half

export class TacticsEngine extends Engine {
  constructor(home, away, seed, opts = {}) {
    super(home, away, seed, opts);
    this.tactics = true;
    this.instant = !!opts.instant;
    this.C = Math.max(6, Math.round(LEN / 7)); this.R = Math.max(4, Math.round(WID / 7));
    this.cw = LEN / this.C; this.ch = WID / this.R;
    this.turnsPerHalf = opts.turnsPerHalf || TURNS_PER_HALF;
    this.turnNo = 0;                                   // turns played (both sides)
    this.scripts = [];                                 // playback queue
    this.restart = null;
    this.onTurn = opts.onTurn || null;                 // the UI's hook: called when it is the human side's turn
    this.kickoff(0, true);
    this.startTurn(0);
  }

  // ------------------------------------------------------------------ grid
  cellOf(x, y) { return [clamp(Math.floor(x / this.cw), 0, this.C - 1), clamp(Math.floor(y / this.ch), 0, this.R - 1)]; }
  centre(c, r) { return [(c + 0.5) * this.cw, (r + 0.5) * this.ch]; }
  at(c, r) { return this.players.find(p => p.c === c && p.r === r) || null; }
  free(c, r) { return c >= 0 && r >= 0 && c < this.C && r < this.R && !this.at(c, r); }
  cdist(a, b) { return Math.max(Math.abs(a.c - b.c), Math.abs(a.r - b.r)); }
  goalCell(side) { return [this.east(side) ? this.C : -1, (this.R - 1) / 2]; }          // just beyond the goal line
  // cells (in cells, fractional) from a cell to the goal this side attacks
  toGoal(side, c, r) { const [gc, gr] = this.goalCell(side); return hyp(gc - c, (gr - r) * this.ch / this.cw); }
  fwd(side, c) { return this.east(side) ? c : this.C - 1 - c; }                         // how far up the pitch
  inBox(side, c, r) {                                                                       // the box this side defends
    const depth = this.east(side) ? c : this.C - 1 - c;
    return depth <= 1 && Math.abs(r - (this.R - 1) / 2) <= this.R * 0.3;
  }
  moveRange(pl) {
    if (pl.gk) return 1;
    const sp = pl.s.speed || 60, tired = pl.stamina < 0.45 ? 1 : 0;
    return Math.max(1, 1 + (sp >= 66 ? 1 : 0) + (sp >= 84 ? 1 : 0) - tired);
  }
  reach(pl, range = this.moveRange(pl)) {                  // free cells a player can move to
    const out = [];
    for (let dc = -range; dc <= range; dc++) for (let dr = -range; dr <= range; dr++) {
      const c = pl.c + dc, r = pl.r + dr; if (!dc && !dr) continue;
      if (!this.free(c, r)) continue;
      if (pl.gk && !this.inBox(pl.side, c, r)) continue;      // keepers stay in their box
      out.push([c, r]);
    }
    return out;
  }
  holder() { return this.hold || null; }
  myTurn(side) { return this.turn && this.turn.side === side && !this.busy() && !this.done; }
  busy() { return this.scripts.length > 0 || !!this.pendingGoal || !!this.highlight; }

  // ------------------------------------------------------------------ placement
  place(pl, c, r, snap = false) {
    pl.c = c; pl.r = r;
    const [x, y] = this.centre(c, r);
    pl.tx = x; pl.ty = y;
    if (snap || this.instant) { pl.x = x; pl.y = y; pl.vx = pl.vy = 0; }
  }
  nearestFree(c, r, side = null) {
    for (let k = 0; k < 6; k++) for (let dc = -k; dc <= k; dc++) for (let dr = -k; dr <= k; dr++) {
      if (Math.max(Math.abs(dc), Math.abs(dr)) !== k) continue;
      const cc = c + dc, rr = r + dr;
      if (side != null && (this.east(side) ? cc >= this.C / 2 : cc < this.C / 2)) continue;   // own half only (kick-offs)
      if (this.free(cc, rr)) return [cc, rr];
    }
    return [c, r];
  }
  kickoff(side, snap) {
    for (const p of this.players) { p.c = p.r = -9; }
    const kicker = this.players.filter(p => p.side === side && !p.gk).sort((a, b) => b.fy - a.fy || a.p.id - b.p.id)[0];
    const order = [kicker, ...this.players.filter(p => p !== kicker).sort((a, b) => (b.gk ? 1 : 0) - (a.gk ? 1 : 0))];
    for (const p of order) {
      let c, r;
      if (p === kicker) [c, r] = this.cellOf(LEN / 2 - this.dirOf(side) * this.cw * 0.5, WID / 2);
      else { const [x, y] = this.kickoffSpot(p, side); [c, r] = this.cellOf(x, y); }
      if (!this.free(c, r)) [c, r] = this.nearestFree(c, r, p === kicker ? null : p.side);
      this.place(p, c, r, snap);
    }
    const b = this.ball;
    Object.assign(b, { z: 0, vx: 0, vy: 0, vz: 0, shot: null, pass: null, dead: false, inNet: null, fly: null });
    this.hold = kicker; this.assist = null;
    if (snap || this.instant) { b.owner = kicker; b.last = kicker; b.x = kicker.x + this.dirOf(side) * 0.5; b.y = kicker.y; }
    else this.queue({ k: 'call', fn: () => { b.owner = kicker; b.last = kicker; } });
    this.restart = null;
  }

  // ------------------------------------------------------------------ turns
  startTurn(side) {
    if (this.done) return;
    this.turn = { side, passes: 0, ended: false };
    for (const p of this.players) { p.moved = false; p.acted = false; }
    for (const p of this.players) if (p.side === side) p.spirit = Math.min(100, p.spirit + 5);
    if (this.hold) this.stats.poss[this.hold.side] += 1;
    const k = this.turnNo % (this.turnsPerHalf * 2);
    this.clock = (this.half === 1 ? 0 : 2700) + k * (2700 / (this.turnsPerHalf * 2));
    if (side === this.human && !this.instant) { if (this.onTurn) this.onTurn(side); return; }
    this.aiTurn(side);
  }
  endTurn() {
    if (this.done || this.turn.ended) return;
    this.turn.ended = true;
    const side = this.turn.side;
    this.autoShape(side);                              // anyone without orders keeps the shape
    this.nextTurn(1 - side);
  }
  // the next turn (after a turn ends or a goal): half-time and full-time come round on the turn count
  nextTurn(side) {
    this.turnNo++;
    const perHalf = this.turnsPerHalf * 2;
    if (this.turnNo >= perHalf * 2) { this.queue({ k: 'call', fn: () => this.finish() }); return; }
    if (this.turnNo === perHalf && this.half === 1) {
      this.queue({ k: 'call', fn: () => {
        this.half = 2; this.swap = true;
        this.log('halftime', 0, null, `Half-time: ${this.score[0]}-${this.score[1]}`);
        for (const p of this.players) p.stamina = Math.min(1, p.stamina + 0.12);
        this.applySubs(); this.kickoff(1, false); this.walkAll(); this.queue({ k: 'call', fn: () => this.startTurn(1) });
      } });
      return;
    }
    this.queue({ k: 'call', fn: () => this.startTurn(side) });
  }
  finish() {
    if (this.done) return;
    this.clock = 5400; this.done = true;
    for (const p of this.players) { p.vx = p.vy = 0; }
    this.log('fulltime', 0, null, `Full-time: ${this.score[0]}-${this.score[1]}`);
  }
  turnover(to) {                                       // possession changes: the turn passes at once
    this.hold = to; this.assist = null;
    if (this.turn.side !== to.side) this.endTurn();
  }

  // ------------------------------------------------------------------ odds (shown to the player before he commits)
  abBonus(pl, cat) {
    if (!pl.ab) return null;
    const a = pl.ab.find(x => x.cat === cat); if (!a) return null;
    if (pl.spirit < TIERS[a.tier].cost) return null;
    return a;
  }
  passOdds(pl, to, lofted = false) {
    const d = hyp(to.c - pl.c, (to.r - pl.r) * this.ch / this.cw), ps = pl.s.pass || 60;
    let p = lofted ? 0.9 - 0.035 * d + (ps - 65) / 220 : 0.98 - 0.035 * d + (ps - 65) / 260;
    const risks = [];
    for (const o of this.opps(pl)) {
      if (o.gk && !this.inBox(o.side, to.c, to.r)) continue;
      const near = this.cdist(o, to);
      let q = 0;
      if (lofted) { if (near <= 1) q = 0.18 + ((o.s.defense || 60) - (to.s.offense || 60)) / 260 - (near ? 0.06 : 0); }
      else {
        const lineD = segDist(o.c, o.r, pl.c, pl.r, to.c, to.r);
        if (lineD <= 0.75 && this.cdist(o, pl) >= 1) q = 0.26 + ((o.s.defense || 60) - ps) / 240 - lineD * 0.18;
        if (near <= 1) q = Math.max(q, 0.16 + ((o.s.defense || 60) - (to.s.dribble || 60)) / 280 - (near ? 0.05 : 0));
      }
      if (q > 0.02) risks.push([o, clamp(q, 0.03, 0.6)]);
    }
    const ab = this.abBonus(pl, 'pass'); if (ab) p += 0.05 * TIERS[ab.tier].val;
    let ok = clamp(p, 0.05, 0.98);
    for (const [, q] of risks) ok *= 1 - q * (ab ? 0.7 : 1);
    return { p: clamp(ok, 0.02, 0.98), risks, ab, d };
  }
  shotOdds(pl) {
    const d = this.toGoal(pl.side, pl.c, pl.r) * this.cw;      // metres
    const sh = pl.s.shoot || 55, gk = this.keeper(1 - pl.side);
    const angle = Math.abs(pl.r - (this.R - 1) / 2) * this.ch;
    let on = clamp(0.92 - d / 70 - angle / 90 + (sh - 65) / 160, 0.12, 0.95);
    const blocks = [];
    const [gc, gr] = this.goalCell(pl.side);
    for (const o of this.opps(pl)) {
      if (o.gk) continue;
      const lineD = segDist(o.c, o.r, pl.c, pl.r, gc, gr);
      if (lineD <= 0.6 && this.cdist(o, pl) >= 1 && this.toGoal(pl.side, o.c, o.r) < this.toGoal(pl.side, pl.c, pl.r)) blocks.push([o, clamp(0.2 + ((o.s.defense || 60) - sh) / 300, 0.08, 0.4)]);
    }
    const sv = gk ? (gk.s.save || 60) * 0.6 + (gk.s.reaction || 60) * 0.4 : 30;
    const out = gk ? Math.max(0, this.cdist(gk, { c: gc - this.dirOf(pl.side), r: Math.round(gr) }) - 1) : 3;   // keeper off his spot
    let save = clamp(0.24 + (sv - sh) / 140 + d / 75 - out * 0.12, 0.08, 0.9);
    const ab = this.abBonus(pl, 'shot'); if (ab) { on = Math.min(0.97, on + 0.05 * TIERS[ab.tier].val); save = Math.max(0.05, save - 0.07 * TIERS[ab.tier].val); }
    const kab = gk && this.abBonus(gk, 'keeper'); if (kab) save = Math.min(0.94, save + 0.06 * TIERS[kab.tier].val);
    if (pl.sss && !pl.sssUsed) { on = Math.min(0.98, on + 0.1); save = Math.max(0.05, save - 0.15); }
    let p = on * (1 - save); for (const [, q] of blocks) p *= 1 - q;
    return { p: clamp(p, 0.01, 0.92), on, save, blocks, ab, kab, d };
  }
  duelOdds(att, def, tackle = false) {
    const a = (att.s.dribble || 60) + (att.s.speed || 60) * 0.25, d = (def.s.defense || 60) + (def.s.speed || 60) * 0.15;
    let keep = clamp(0.6 + (a - d) / 110 - (tackle ? 0.06 : 0), 0.12, 0.92);
    const aab = this.abBonus(att, 'dribble'), dab = this.abBonus(def, 'defend');
    if (aab) keep = Math.min(0.95, keep + 0.05 * TIERS[aab.tier].val);
    if (dab) keep = Math.max(0.06, keep - 0.05 * TIERS[dab.tier].val);
    return { keep, aab, dab };
  }
  // challengers on a dribble path: each opponent next to a cell he passes through gets one go (at most two)
  dribbleRisk(pl, path) {
    const seen = new Set(), duels = [];
    for (const [c, r] of path) for (const o of this.opps(pl)) {
      if (o.gk && !this.inBox(o.side, c, r)) continue;
      if (seen.has(o) || Math.max(Math.abs(o.c - c), Math.abs(o.r - r)) > 1 || o.stunT > this.turnNo) continue;
      seen.add(o); duels.push([o, c, r]);
    }
    const d2 = duels.sort((a, b) => (b[0].s.defense || 60) - (a[0].s.defense || 60)).slice(0, 1);   // the best-placed man has a go
    let keep = 1; for (const [o] of d2) keep *= this.duelOdds(pl, o).keep;
    return { keep, duels: d2 };
  }
  pathTo(pl, c, r) {                                    // straight-ish king-move path
    const out = []; let cc = pl.c, rr = pl.r;
    while (cc !== c || rr !== r) { cc += Math.sign(c - cc); rr += Math.sign(r - rr); out.push([cc, rr]); }
    return out;
  }

  // ------------------------------------------------------------------ orders (validated; return false if illegal)
  canMove(pl) { return pl.side === this.turn.side && !this.turn.ended && !pl.moved && !pl.acted; }
  orderMove(pl, c, r) {
    if (!this.canMove(pl) || !this.reach(pl).some(q => q[0] === c && q[1] === r)) return false;
    if (this.hold === pl) return this.orderDribble(pl, c, r);
    pl.moved = true;
    this.place(pl, c, r); this.queue({ k: 'run', moves: [pl] });
    // a defender who ends next to the carrier may still put a foot in this turn
    return true;
  }
  orderDribble(pl, c, r) {
    if (this.hold !== pl || pl.moved || pl.acted || this.turn.ended) return false;
    const path = this.pathTo(pl, c, r), risk = this.dribbleRisk(pl, path);
    pl.moved = true;
    let stop = null;
    for (const [o, dc, dr] of risk.duels) {
      const od = this.duelOdds(pl, o), won = this.r() < od.keep;
      if (od.aab) { this.spend(pl, od.aab); this.fire2(pl, od.aab, o); }
      if (od.dab) { this.spend(o, od.dab); }
      if (!won) { stop = [o, dc, dr, od]; break; }
      o.stunT = this.turnNo + 1;                        // beaten: out of the next turn's picture
      this.log('dribble', pl.side, pl, this.say(`${pl.p.name} skips past ${o.p.name}!`, `${pl.p.name} leaves ${o.p.name} for dead!`));
      this.queue({ k: 'beat', att: pl, def: o, to: [dc, dr] });
    }
    if (stop) {
      const [o, dc, dr] = stop;
      const [sc, sr] = this.free(dc, dr) ? [dc, dr] : [pl.c, pl.r];
      this.place(pl, sc, sr); this.queue({ k: 'run', moves: [pl] });
      this.log('tackle', o.side, o, this.say(`${o.p.name} reads it and wins the ball!`, `Brilliant challenge from ${o.p.name}!`));
      this.queue({ k: 'tackle', att: pl, def: o });
      this.turnover(o);
      return true;
    }
    this.place(pl, c, r); this.queue({ k: 'run', moves: [pl], dribble: true });
    return true;
  }
  orderPass(pl, to, lofted = false) {
    if (this.hold !== pl || pl.acted || to.side !== pl.side || to === pl || this.turn.ended) return false;
    const od = this.passOdds(pl, to, lofted);
    pl.acted = true; this.turn.passes++; this.stats.passes[pl.side]++;
    if (od.ab) { this.spend(pl, od.ab); this.fire2(pl, od.ab, to); }
    // who (if anyone) cuts it out: the risks are rolled in order along the ball's path
    let cut = null;
    const base = od.p / od.risks.reduce((m, [, q]) => m * (1 - q * (od.ab ? 0.7 : 1)), 1);
    if (this.r() > base) cut = 'loose';
    else for (const [o, q] of od.risks.sort((a, b) => this.cdist(a[0], pl) - this.cdist(b[0], pl))) if (this.r() < q * (od.ab ? 0.7 : 1)) { cut = o; break; }
    if (!cut) {
      this.log('pass', pl.side, pl, '', { to: to.p.id });
      this.queue({ k: 'kick', from: pl, to, lofted, recv: to });
      this.hold = to; this.assist = pl;
      to.acted = false;                                 // the receiver can play it on (combinations), once per pass chain
      return true;
    }
    if (cut === 'loose') {                              // overhit / misplaced: the nearest opponent to the target picks it up
      const o = this.opps(pl).filter(x => !x.gk).sort((a, b) => this.cdist(a, to) - this.cdist(b, to))[0];
      this.log('intercept', o.side, o, this.say(`${pl.p.name}'s pass runs away from ${to.p.name}; ${o.p.name} mops up.`, `Loose from ${pl.p.name}, and ${o.p.name} collects.`));
      this.queue({ k: 'kick', from: pl, to: o, lofted, recv: o, intercept: true, aim: to });
      this.turnover(o); return true;
    }
    this.log('intercept', cut.side, cut, this.say(`${cut.p.name} cuts it out!`, `Intercepted by ${cut.p.name}!`, `${cut.p.name} reads the pass.`));
    this.queue({ k: 'kick', from: pl, to: cut, lofted, recv: cut, intercept: true, aim: to });
    this.turnover(cut); return true;
  }
  orderShoot(pl) {
    if (this.hold !== pl || pl.acted || this.turn.ended) return false;
    const od = this.shotOdds(pl), gk = this.keeper(1 - pl.side);
    pl.acted = true; this.stats.shots[pl.side]++;
    if (od.ab) { this.spend(pl, od.ab); this.fire2(pl, od.ab, gk); }
    if (pl.sss && !pl.sssUsed) { pl.sssUsed = true; this.log('sss', pl.side, pl, `${pl.p.name} awakens: SSS!`); }
    const assist = this.assist && this.assist.side === pl.side ? this.assist : null;
    // blocked on the way?
    for (const [o, q] of od.blocks) if (this.r() < q) {
      this.log('block', o.side, o, this.say(`${o.p.name} throws himself in the way!`, `Blocked by ${o.p.name}!`));
      this.queue({ k: 'shot', from: pl, result: 'block', by: o }); this.turnover(o); return true;
    }
    if (this.r() > od.on) {
      this.log('shot', pl.side, pl, this.say(`${pl.p.name} lets fly... wide.`, `${pl.p.name} drags it past the post.`, `Over the bar from ${pl.p.name}.`));
      this.queue({ k: 'shot', from: pl, result: 'miss' }); if (gk) { this.place(gk, ...this.gkHome(gk)); } this.turnover(gk || this.opps(pl)[0]); return true;
    }
    if (gk && this.r() < od.save) {
      if (od.kab) { this.spend(gk, od.kab); this.fire2(gk, od.kab, pl); }
      this.log('save', gk.side, gk, this.say(`${gk.p.name} saves!`, `What a stop from ${gk.p.name}!`, `${gk.p.name} gets down to keep it out.`));
      this.queue({ k: 'shot', from: pl, result: 'save', by: gk }); this.turnover(gk); return true;
    }
    // goal
    this.score[pl.side]++;
    for (const p of this.players) if (p.side === pl.side) this.gainSpirit(p, 8);
    this.scorers.push({ side: pl.side, id: pl.p.id, assist: assist ? assist.p.id : null, t: this.clock });
    this.log('goal', pl.side, pl, `GOAL! ${pl.p.name}${this.say(' — what a finish!', ' — clinical!', ' — the crowd erupts!', '')} — ${this.score[0]}-${this.score[1]}`, { score: [...this.score], assist: assist ? assist.p.id : null });
    this.queue({ k: 'shot', from: pl, result: 'goal', by: gk });
    const conceding = 1 - pl.side;
    this.turn.ended = true; this.hold = null;
    this.queue({ k: 'call', fn: () => { this.applySubs(); this.kickoff(conceding, false); this.walkAll(); } });
    this.nextTurn(conceding);
    return true;
  }
  orderTackle(pl) {
    const h = this.hold;
    if (!h || h.side === pl.side || pl.acted || pl.side !== this.turn.side || this.turn.ended || this.cdist(pl, h) > 1) return false;
    pl.acted = true; pl.moved = true;
    const od = this.duelOdds(h, pl, true);
    if (od.dab) { this.spend(pl, od.dab); this.fire2(pl, od.dab, h); }
    if (this.r() > od.keep) {
      this.log('tackle', pl.side, pl, this.say(`${pl.p.name} wins it back!`, `Superb tackle by ${pl.p.name}!`));
      this.queue({ k: 'tackle', att: h, def: pl, won: true });
      this.hold = pl; this.assist = null;
      return true;
    }
    const foul = this.r() < 0.22;
    if (foul) {
      this.stats.fouls[pl.side]++;
      this.log('foul', pl.side, pl, `Foul by ${pl.p.name}.`);
      if (this.r() < 0.25) { pl.yellow = (pl.yellow || 0) + 1; this.stats.yellows[pl.side]++; this.cards.push({ id: pl.p.id, team: pl.side, kind: 'yellow', t: this.clock }); this.log('yellow', pl.side, pl, `Yellow card for ${pl.p.name}.`); }
    } else this.log('dribble', h.side, h, this.say(`${h.p.name} rides the challenge.`, `${h.p.name} shrugs off ${pl.p.name}.`));
    pl.stunT = this.turnNo + 1;
    this.queue({ k: 'tackle', att: h, def: pl, won: false, foul });
    return true;
  }
  fire2(pl, a, other) {                                // an ability's moment: logged, and a close-up if it is A/S tier
    this.useAb(pl, a);
    this.log('ability', pl.side, pl, `${pl.p.name}: ${a.name}!`, { ability: a.id, tier: a.tier, abType: a.type, evo: a.evo || 0 });
    // a close-up for the big ones: every S, an A the first time that player uses it this match (no cut-in fatigue)
    pl.cutSeen = pl.cutSeen || new Set();
    if (!this.instant && a.move && (a.tier === 'S' || (a.tier === 'A' && !pl.cutSeen.has(a.id) && (this.cutsA || 0) < 3))) { pl.cutSeen.add(a.id); if (a.tier === 'A') this.cutsA = (this.cutsA || 0) + 1; this.queue({ k: 'cut', pl, a, other }); }
  }
  spend(pl, a) { pl.spirit = Math.max(0, pl.spirit - TIERS[a.tier].cost); pl.abT = this.clock; }

  // ------------------------------------------------------------------ AI
  aiTurn(side) {
    const h = this.hold;
    if (h && h.side === side) this.aiAttack(side);
    else this.aiDefend(side);
    if (!this.turn.ended && !this.done) this.endTurn();
  }
  aiAttack(side) {
    for (let guard = 0; guard < 6; guard++) {
      const h = this.hold;
      if (!h || h.side !== side || this.turn.ended || this.done) return;
      if (h.acted) break;
      // shoot?
      const so = this.shotOdds(h);
      if (so.p >= 0.12 || (so.p >= 0.08 && this.toGoal(side, h.c, h.r) <= 2.2)) { this.orderShoot(h); return; }
      // options: passes (ground / lofted), dribble forward, or move up then decide
      let best = null;
      const curV = this.value(side, h.c, h.r);
      for (const m of this.mates(h)) {
        if ((m.gk && this.turn.passes > 0) || m === this.assist || this.turn.passes >= 3) continue;   // no ping-pong
        for (const lofted of [false, true]) {
          if (lofted && this.cdist(h, m) < 3) continue;
          const od = this.passOdds(h, m, lofted); if (od.p < 0.45) continue;
          const v = this.value(side, m.c, m.r) - curV + (this.turn.passes >= 3 ? -0.3 : 0);
          const ev = od.p * (v + 0.05) - (1 - od.p) * (0.5 + this.danger(side, h.c, h.r));
          if (!best || ev > best.ev) best = { ev, kind: lofted ? 'long' : 'pass', m };
        }
      }
      if (!h.moved) for (const [c, r] of this.reach(h)) {
        const rk = this.dribbleRisk(h, this.pathTo(h, c, r)), v = this.value(side, c, r) - curV;
        const ev = rk.keep * v - (1 - rk.keep) * (0.5 + this.danger(side, h.c, h.r)) + (this.shotOdds({ ...h, c, r }).p * 0.4);
        if (!best || ev > best.ev) best = { ev, kind: 'drib', c, r };
      }
      if (!best || best.ev < 0.01) {
        if (so.p >= 0.08) { this.orderShoot(h); return; }
        if (best && best.kind !== 'drib') { this.orderPass(h, best.m, best.kind === 'long'); continue; }
        break;
      }
      if (best.kind === 'drib') { this.orderDribble(h, best.c, best.r); continue; }
      this.orderPass(h, best.m, best.kind === 'long');
    }
  }
  aiDefend(side) {
    const h = this.hold;
    if (!h) return;
    // the nearest two close the carrier down; whoever is already beside him puts a foot in
    const ds = this.players.filter(p => p.side === side && !p.gk && !(p.stunT > this.turnNo)).sort((a, b) => this.cdist(a, h) - this.cdist(b, h));
    for (const [i, d] of ds.slice(0, 2).entries()) {
      if (this.hold !== h || this.turn.side !== side || this.turn.ended) return;
      if (this.cdist(d, h) > 1) {
        const cells = this.reach(d).filter(([c, r]) => Math.max(Math.abs(c - h.c), Math.abs(r - h.r)) <= 1)
          .sort((a, b) => this.fwd(side, a[0]) - this.fwd(side, b[0]));          // goal-side of him
        if (cells.length) this.orderMove(d, ...cells[0]);
        else { const tg = this.reach(d).sort((a, b) => Math.max(Math.abs(a[0] - h.c), Math.abs(a[1] - h.r)) - Math.max(Math.abs(b[0] - h.c), Math.abs(b[1] - h.r)))[0]; if (tg) this.orderMove(d, ...tg); continue; }
      }
      if (i === 0 && this.cdist(d, h) <= 1 && !d.acted) { d.moved = false; if (this.orderTackle(d)) { if (this.hold !== h) return; } }   // the second man covers
    }
  }
  // how good a cell is for the side attacking from it (0..1, higher nearer goal and in the middle), minus pressure
  value(side, c, r) {
    const g = 1 - this.toGoal(side, c, r) / (this.C + 1);
    const press = this.opps({ side }).filter(o => Math.max(Math.abs(o.c - c), Math.abs(o.r - r)) <= 1).length;
    return g - press * 0.06;
  }
  danger(side, c, r) { return Math.max(0, 0.4 - this.toGoal(1 - side, c, r) / (this.C * 1.2)); }   // losing it near our goal is worse
  gkHome(gk) {
    const [gc] = this.goalCell(1 - gk.side); void gc;
    const c = this.east(gk.side) ? 0 : this.C - 1; return [c, Math.floor((this.R - 1) / 2)];
  }
  // everyone of this side without orders drifts to his place in the shape (attackers find space, defenders mark)
  autoShape(side) {
    const H = this.hold, att = H && H.side === side;
    const [bx, by] = H ? this.centre(H.c, H.r) : [this.ball.x, this.ball.y];
    const movers = this.players.filter(p => p.side === side && !p.moved && !p.acted && p !== H);
    const moved = [];
    // markers first: each opposing attacker in our half gets the nearest free defender goal-side of him
    if (!att) {
      const threats = this.players.filter(o => o.side !== side && !o.gk && o !== H).sort((a, c) => this.toGoal(a.side, a.c, a.r) - this.toGoal(c.side, c.c, c.r));
      for (const t of threats) {
        if (this.toGoal(t.side, t.c, t.r) > this.C * 0.6) continue;
        const d = movers.filter(p => !p.gk && !moved.includes(p)).sort((a, c) => this.cdist(a, t) - this.cdist(c, t))[0];
        if (!d) break;
        const tc = t.c - this.dirOf(t.side), tr = t.r;
        const cells = this.reach(d).sort((a, c) => hyp(a[0] - tc, a[1] - tr) - hyp(c[0] - tc, c[1] - tr));
        if (cells[0] && hyp(cells[0][0] - tc, cells[0][1] - tr) < hyp(d.c - tc, d.r - tr)) { this.place(d, ...cells[0]); moved.push(d); }
        else moved.push(d);
      }
    }
    // in possession the two most advanced runners attack the box (between the markers)
    if (att) {
      const runners = movers.filter(p => !p.gk && !moved.includes(p)).sort((a, c) => this.fwd(side, c.c) - this.fwd(side, a.c)).slice(0, 2);
      for (const p of runners) {
        const cells = this.reach(p).filter(([c, r]) => this.toGoal(side, c, r) <= 3.2)
          .map(([c, r]) => [c, r, this.toGoal(side, c, r) + this.opps(p).filter(o => Math.max(Math.abs(o.c - c), Math.abs(o.r - r)) <= 1).length * 1.2])
          .sort((a, c) => a[2] - c[2]);
        const fwdCells = cells.length ? cells : this.reach(p).map(([c, r]) => [c, r, -this.fwd(side, c)]).sort((a, c) => a[2] - c[2]);
        if (fwdCells[0] && this.fwd(side, fwdCells[0][0]) >= this.fwd(side, p.c)) { this.place(p, fwdCells[0][0], fwdCells[0][1]); moved.push(p); }
      }
    }
    for (const p of movers) {
      if (moved.includes(p)) continue;
      let [x, y] = this.shape(p, bx, by, att);
      if (p.gk) [x, y] = this.centre(...this.gkCell(p, bx, by));
      const [tc, tr] = this.cellOf(x, y);
      let cells = this.reach(p).concat([[p.c, p.r]]);
      // attackers prefer cells nobody is marking
      const score = ([c, r]) => hyp(c - tc, r - tr) + (att ? this.opps(p).filter(o => Math.max(Math.abs(o.c - c), Math.abs(o.r - r)) <= 1).length * 0.8 : 0);
      cells.sort((a, c) => score(a) - score(c));
      const [c, r] = cells[0];
      if (c !== p.c || r !== p.r) { this.place(p, c, r); moved.push(p); }
    }
    if (moved.length) this.queue({ k: 'run', moves: moved, calm: true });
  }
  gkCell(gk, bx, by) {
    const home = this.gkHome(gk), [bc, br] = this.cellOf(bx, by);
    const r = clamp(Math.round(home[1] + (br - home[1]) * 0.35), 1, this.R - 2);
    const out = this.cdist({ c: bc, r: br }, { c: home[0], r: home[1] }) <= 3 ? 0 : 0;
    return [home[0] + this.dirOf(gk.side) * out, r];
  }
  walkAll() { this.queue({ k: 'run', moves: this.players.slice(), calm: true, walk: true }); }

  // ------------------------------------------------------------------ playback
  queue(s) {
    if (this.instant) { if (s.k === 'call') (this.calls = this.calls || []).push(s.fn); else this.applyInstant(s); return; }
    this.scripts.push(s);
  }
  applyInstant(s) {
    if (s.k === 'run') for (const p of s.moves) { [p.x, p.y] = this.centre(p.c, p.r); }
    const o = this.hold; this.ball.owner = o || null; if (o) { this.ball.x = o.x; this.ball.y = o.y; }
  }
  // the scripted step: bodies, ball and the art play out whatever the rules decided; nothing decides by itself
  step(dt) {
    this.rt = (this.rt || 0) + dt;
    { const b = this.ball; if (b.last !== this._toucher) { this._toucher = b.last; b.touchT = this.rt; } }
    if (this.highlight) return;
    const b = this.ball;
    if (this.pendingGoal) { this.pendingGoal.t -= dt; if (this.pendingGoal.t <= 0) this.pendingGoal = null; }
    for (const pl of this.players) {
      if (pl.pendingKick) { const k = pl.pendingKick; k.t -= dt; if (k.t <= 0) { pl.pendingKick = null; k.fn(); } }
      if (pl.pendingTouch) { const q = pl.pendingTouch; q.t -= dt; if (q.t <= 0) { pl.pendingTouch = null; q.fn(); } }
      if (pl.pendingReact) { const q = pl.pendingReact; q.t -= dt; if (q.t <= 0) { pl.pendingReact = null; if (q.name) this.anim(pl, q.name); } }
      pl.cd -= dt; pl.stun -= dt; if (pl.plant > 0) pl.plant -= dt;
      const urg = pl.urg || 0.6;
      this.move(pl, dt, urg);
    }
    this.scriptBall(dt);
    this.runScript(dt);
  }
  scriptBall(dt) {
    const b = this.ball;
    if (b.fly) {                                        // a scripted flight: lands exactly where the rules said
      const F = b.fly; F.t += dt;
      const u = clamp(F.t / F.T, 0, 1);
      b.x = F.x0 + (F.x1 - F.x0) * u; b.y = F.y0 + (F.y1 - F.y0) * u;
      b.z = Math.max(0, F.z0 + (F.z1 - F.z0) * u + F.arc * 4 * u * (1 - u));
      b.vx = (F.x1 - F.x0) / F.T; b.vy = (F.y1 - F.y0) / F.T; b.vz = 0;
      if (u >= 1) { const fn = F.done; b.fly = null; b.vx *= 0.3; b.vy *= 0.3; if (fn) fn(); }
      return;
    }
    if (b.owner) {
      const o = b.owner, sp = hyp(o.vx, o.vy);
      const fx = sp > 0.3 ? o.vx / sp : this.dirOf(o.side), fy = sp > 0.3 ? o.vy / sp : 0, lead = 0.5 + sp * 0.05;
      b.x += (o.x + fx * lead - b.x) * Math.min(1, dt * 14); b.y += (o.y + fy * lead - b.y) * Math.min(1, dt * 14);
      b.z = 0; b.vx = o.vx; b.vy = o.vy; b.vz = 0;
      return;
    }
    // loose (deflections, after a goal): plain roll
    b.x += b.vx * dt; b.y += b.vy * dt; const k = Math.max(0, 1 - dt * 2); b.vx *= k; b.vy *= k;
    if (b.z > 0 || b.vz) { b.vz -= G * dt; b.z = Math.max(0, b.z + b.vz * dt); if (b.z === 0) b.vz = 0; }
  }
  flyBall(x1, y1, T, arc, done, z1 = 0) {
    const b = this.ball; b.owner = null;
    b.fly = { x0: b.x, y0: b.y, z0: b.z, x1, y1, z1, T, t: 0, arc, done };
  }
  runScript(dt) {
    const S = this.scripts[0]; if (!S) return;
    S.t = (S.t || 0) + dt;
    if (!S.started) { S.started = true; this.begin(S); }
    if (S.wait != null) { S.wait -= dt; if (S.wait > 0) return; }
    if (S.until && !S.until() && S.t < (S.max || 6)) return;
    if (S.bail) S.bail();
    if (S.end) S.end();
    this.scripts.shift();
  }
  begin(S) {
    const b = this.ball;
    switch (S.k) {
      case 'call': S.fn(); S.wait = 0; break;
      case 'run': {
        for (const p of S.moves) { p.urg = S.walk ? 0.55 : S.calm ? 0.75 : 1; }
        S.until = () => S.moves.every(p => hyp(p.x - p.tx, p.y - p.ty) < 0.4) && !b.fly;
        S.max = S.walk ? 7 : 4;
        S.end = () => { for (const p of S.moves) { p.urg = 0.6; if (!S.noSnap && hyp(p.x - p.tx, p.y - p.ty) > 0.4) { p.x = p.tx; p.y = p.ty; } } };
        break;
      }
      case 'kick': {
        const P = S.from, R = S.recv, aim = S.aim || R;
        // the target: where the ball is met (an interceptor meets it on the way)
        const [tx, ty] = S.intercept && R !== aim ? this.interceptPoint(P, aim, R) : [R.tx, R.ty];
        if (S.intercept) { R.tx = tx; R.ty = ty; R.urg = 1; }
        P.face = [tx - P.x, ty - P.y];
        const d = hyp(tx - P.x, ty - P.y), T = S.lofted ? clamp(0.6 + d / 22, 0.7, 2.0) : clamp(d / 17, 0.35, 1.6);
        const an = this.kickAnimName ? this.kickAnimName(P, S.lofted ? 'cross' : 'ground', tx, ty) : 'pass';
        let done = false;
        const lead = (this.contactT && this.contactT[an]) || 0.3;
        P.actLead = lead; this.anim(P, an);
        P.pendingKick = { t: lead, t0: lead, fn: () => {
          this.flyBall(tx, ty, T, S.lofted ? Math.min(6, d * 0.22) : 0.05, () => {
            b.owner = R; b.last = R; R.face = [P.x - R.x, P.y - R.y];
            this.anim(R, S.intercept ? (S.lofted ? 'header_defend' : 'intercept') : S.lofted && b.z > 1 ? 'chest' : 'trap');
            R.tx = R.x; R.ty = R.y; [R.tx, R.ty] = this.centre(R.c, R.r); R.urg = 0.6;
            done = true;
          }, S.lofted ? 1.0 : 0);
        } };
        S.until = () => done; S.max = 5;
        break;
      }
      case 'beat': {
        const { att, def } = S;
        att.face = [att.tx - att.x, att.ty - att.y];
        const sk = ['stepover', 'la_croqueta', 'elastico', 'cruyff', 'roulette', 'nutmeg', 'heel_chop'][Math.floor(this.tr() * 7)];
        this.anim(att, 'nes:' + sk);
        def.face = [att.x - def.x, att.y - def.y]; this.anim(def, 'whiff');
        def.pendingReact = { t: 0.35, name: ['crossed', 'ankle_break', 'nutmegged', 'spun'][Math.floor(this.tr() * 4)] };
        S.wait = 0.7;
        break;
      }
      case 'tackle': {
        const { att, def, won } = S;
        def.face = [att.x - def.x, att.y - def.y];
        const [lx, ly] = [att.x - Math.sign(att.x - def.x) * 0.7, att.y - Math.sign(att.y - def.y) * 0.5];
        def.lunge = { t0: this.rt, dur: 0.28, fx: def.x, fy: def.y, tx: lx, ty: ly };
        this.anim(def, won ? (this.tr() < 0.5 ? 'slide_tackle' : 'poke') : 'whiff');
        if (won) { att.pendingReact = { t: 0.3, name: 'tackled' }; att.stun = 0.8; def.pendingTouch = { t: 0.28, fn: () => { b.owner = def; b.last = def; } }; }
        else if (S.foul) att.pendingReact = { t: 0.3, name: 'fall' };
        S.wait = 0.9;
        S.end = () => { def.lunge = null; [def.tx, def.ty] = this.centre(def.c, def.r); };
        break;
      }
      case 'cut': {
        this.highlight = { kind: 'ability', player: S.pl, move: S.a.move, ability: S.a, other: S.other };
        S.wait = 0.1;
        break;
      }
      case 'shot': {
        const P = S.from, gk = this.keeper(1 - P.side), gx = this.goalX(P.side), d = this.dirOf(P.side);
        const wide = S.result === 'miss', gy = WID / 2 + (wide ? (this.tr() < 0.5 ? -1 : 1) * (GOAL_W / 2 + 1 + this.tr() * 3) : (this.tr() - 0.5) * (GOAL_W - 1.2));
        let [tx, ty] = [gx + d * 0.8, gy];
        if (S.result === 'block') { tx = S.by.x; ty = S.by.y; }
        if (S.result === 'save') { tx = gk.x; ty = gy; }
        const an = (this.shotStyle && this.shotStyle(P, hyp(gx - P.x, WID / 2 - P.y))) || 'shot';
        P.face = [gx - P.x, WID / 2 - P.y];
        const lead = (this.contactT && this.contactT[an]) || 0.35;
        P.actLead = lead; this.anim(P, an);
        let done = false;
        const dist = hyp(tx - P.x, ty - P.y), T = clamp(dist / 26, 0.3, 1.3);
        if (gk && S.result !== 'block') {                     // the keeper goes for it: right way for a save, beaten for a goal
          const dy = S.result === 'save' ? gy - gk.y : (gy - gk.y) * 0.45 + (this.tr() < 0.4 ? 0 : (gy > gk.y ? -1 : 1) * 0.6);
          gk.diveDir = Math.sign(dy) || 1; gk.diveHigh = this.tr() < 0.4; gk.flying = Math.abs(dy) > 2;
          const arrive = (this.rt || 0) + lead + T * 0.92;
          if (Math.abs(dy) > 0.8) gk.pendingDive = { at: arrive - 0.42, arrive, tx: gk.x, ty: gk.y + dy };
        }
        P.pendingKick = { t: lead, t0: lead, fn: () => {
          b.shot = { by: P }; b.last = P;
          const end = () => {
            if (S.onArrive) { const f = S.onArrive; S.onArrive = null; f(); }   // the moment it gets there: announce it
            if (S.result === 'goal') {
              // into the net: the celebration (no scoring here: the rules already counted it)
              b.fly = null; b.vx = d * 2.4; b.vy = 0; b.z = 0.5; b.vz = 0; b.dead = true; b.inNet = P.side; b.shot = null;   // it dies in the net, not behind it
              if (!S.pen) {                                   // a penalty in a shootout: no full celebration every kick
                this.pendingGoal = { side: P.side, t: 3.8, t0: 3.8, scorer: P };
                if (!this.instant) this.highlight = this.highlight || { kind: 'celebrate', player: P };
              }
            } else if (S.result === 'save' || S.result === 'block') {
              const who = S.by; b.owner = who; b.last = who; b.shot = null;
              who.face = [P.x - who.x, P.y - who.y];
              this.anim(who, who.gk ? (this.tr() < 0.5 ? 'catch_chest' : 'catch_low') : 'block');
            } else { b.shot = null; b.vx = d * 4; b.vy = 0; if (gk) { b.owner = null; } }
            done = true;
          };
          this.flyBall(tx, ty, T, S.result === 'miss' ? 1.2 : 0.4, end, S.result === 'goal' ? 0.6 + this.tr() * 1.4 : 0.9);
        } };
        S.until = () => done && (S.result !== 'goal' || !this.pendingGoal);
        S.max = 8;
        S.bail = () => { if (S.onArrive) { const f = S.onArrive; S.onArrive = null; f(); } };
        S.end = () => {
          if (S.result === 'miss' && gk) { b.owner = gk; b.last = gk; }
          b.dead = false; b.inNet = null;
        };
        break;
      }
      default: S.wait = 0;
    }
  }
  interceptPoint(P, aim, R) {                            // the spot on the pass line nearest the interceptor
    const ax = P.x, ay = P.y, bx = aim.tx, by = aim.ty, dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy || 1;
    const u = clamp(((R.x - ax) * dx + (R.y - ay) * dy) / L, 0.25, 1);
    return [ax + dx * u, ay + dy * u];
  }
  // skip to the end: the rest of the match is played out by the AI on both sides without playback
  finishInstant() {
    this.instant = true; this.highlight = null; this.pendingGoal = null;
    const pend = this.scripts; this.scripts = [];
    for (const s of pend) { if (s.k === 'call') (this.calls = this.calls || []).push(s.fn); else this.applyInstant(s); }
    this.human = -1;
    let guard = 0;
    while (!this.done && guard++ < 5000) {
      if (this.calls && this.calls.length) { this.calls.shift()(); continue; }
      if (!this.turn.ended) this.aiTurn(this.turn.side); else break;
    }
    this.finish();
  }
  // nothing in the live engine's restarts / goals logic applies: the rules own the score and the ball
  checkBounds() {}
  setRestart() {}
}

// distance (in cells) from point (px, py) to the segment (ax, ay)-(bx, by)
function segDist(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy;
  const u = L ? clamp(((px - ax) * dx + (py - ay) * dy) / L, 0, 1) : 0;
  return hyp(px - (ax + dx * u), py - (ay + dy * u));
}

// a whole match, AI on both sides, no playback (quick results, the skip button, tuning)
export function runTacticsHeadless(home, away, seed, opts = {}) {
  const e = new TacticsEngine(home, away, seed, { ...opts, instant: true, human: -1 });
  let guard = 0;
  while (!e.done && guard++ < 5000 && e.calls && e.calls.length) e.calls.shift()();
  return e;
}
