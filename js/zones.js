// Zones: the pitch is a set of circles with dead space between them. Anyone can be in a zone, several at once.
// A defender in a zone attacks whatever comes into it -- a carrier (a face-off; two of them is a double team) or a
// ball passing through (if he can get to it in time). Dead space belongs to nobody: a pass threaded through the
// gaps is safe from zone defenders. The ball is a real flight: pace, bend (spin), wind; a pass is solid (straight
// to him), short (he has to come back for it) or overhit (he has to chase it), and whoever gets there first has it.
import { WegoEngine, KNOBS } from './wego.js';
import { LEN, WID } from './engine.js';

const hyp = Math.hypot, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const G = 9.8;

export const ZKNOBS = {
  ROLL_DECEL: 2.6,      // m/s^2: a ground pass slowing on the grass
  BEND: 3.2,            // m/s^2 sideways for a bent pass
  WIND_AIR: 0.7,        // wind's push on a ball in the air, per unit of wind
  WIND_GROUND: 0.12,
  CONTROL_R: 1.05,      // metres: a player can take a ball this close
  ATTACK_R: 1.1,        // metres: a zone defender's reach at a passing ball (+ speed)
  DOUBLE_TEAM: 0.12,    // the carrier's odds against a double team
};

export class ZoneEngine extends WegoEngine {
  constructor(home, away, seed, opts = {}) {
    super(home, away, seed, opts);
  }
  get ZK() { return this._zk || (this._zk = { ...ZKNOBS, ...((this.opts && this.opts.zknobs) || {}) }); }
  // zones are built on first use (the super constructor already started the first plan)
  get zones() {
    if (this._zones && this._zl === LEN) return this._zones;
    const cols = Math.max(3, Math.round(LEN / 13.4)), rows = Math.max(2, Math.round(WID / 14.3));
    const sx = LEN / cols, sy = WID / rows, R = Math.min(sx, sy) * 0.4, out = [];
    for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) out.push({ id: c * rows + r, c, r, x: sx * (c + 0.5), y: sy * (r + 0.5), R });
    this._zl = LEN; this.zcols = cols; this.zrows = rows;
    return (this._zones = out);
  }
  zoneAt(x, y) { let best = null, bd = 1e9; for (const z of this.zones) { const d = hyp(x - z.x, y - z.y); if (d <= z.R && d < bd) { bd = d; best = z; } } return best; }
  zoneOf(pl) { return this.zoneAt(pl.x, pl.y); }
  zoneById(id) { return this.zones[id]; }
  inZone(pl, z) { return z && hyp(pl.x - z.x, pl.y - z.y) <= z.R; }
  // how far a man gets in a phase (Speed; tired men less), and the zones he can reach
  runRange(pl, carrying = false) {
    const sp = pl.s.speed || 60, m = 9 + (sp - 50) * 0.3 - (pl.stamina < 0.4 ? 4 : 0);
    return Math.max(6, m * (carrying ? 0.85 : 1));
  }
  reachZones(pl, carrying = false) { const m = this.runRange(pl, carrying); return this.zones.filter(z => hyp(z.x - pl.x, z.y - pl.y) <= m + z.R * 0.6); }
  // where in a zone a man goes: its centre, eased toward where he comes from, and spread if team-mates share it
  zonePoint(z, pl, slot = 0) {
    const dx = pl.x - z.x, dy = pl.y - z.y, d = hyp(dx, dy) || 1, k = Math.min(0.35 * z.R, d) / d;
    const a = slot * 2.1;
    return [z.x + dx * k + Math.cos(a) * (slot ? z.R * 0.45 : 0), z.y + dy * k + Math.sin(a) * (slot ? z.R * 0.45 : 0)];
  }
  zoneOrder(kind, pl, z, extra = {}) {
    const [x, y] = this.zonePoint(z, pl, extra.slot || 0), [c, r] = this.cellOf(x, y);
    return { kind, z: z.id, x, y, c, r, ...extra };
  }
  // the opponents standing in a zone (they attack what comes into it)
  defendersIn(z, side) { return this.players.filter(p => p.side !== side && !p.gk && this.inZone(p, z)); }
  // wind for this match: from the weather (none under a dome)
  get wind() {
    if (this._wind) return this._wind;
    const W = this.weather || {}, r = () => this.r();
    const s = W.dome ? 0 : W.rain || W.snow ? 1 + r() * 1.3 : W.fog ? r() * 0.5 : r() * 1.2;
    const a = r() * Math.PI * 2;
    return (this._wind = { x: Math.cos(a) * s, y: Math.sin(a) * s, s });
  }

  // ------------------------------------------------------------------ ball flight (shared by play and previews)
  // integrate one step of a free ball: roll, flight, bounce, bend, wind
  ballStep(B, dt) {
    const ZK = this.ZK, w = this.wind;
    if (B.z > 0 || B.vz > 0) {
      B.vz -= G * dt; B.z += B.vz * dt;
      if (B.z <= 0) { B.z = 0; if (B.vz < -2.5) { B.vz = -B.vz * 0.35; B.vx *= 0.62; B.vy *= 0.62; } else B.vz = 0; }
    }
    const sp = hyp(B.vx, B.vy);
    if (sp > 0.01) {
      // bend: sideways, fading as the ball slows
      if (B.spin) { const k = B.spin * Math.min(1, sp / 12) * dt; B.vx += -B.vy / sp * k; B.vy += B.vx / sp * k; B.spin *= Math.exp(-dt * 0.9); }
      // wind
      const ww = B.z > 0.3 ? ZK.WIND_AIR : ZK.WIND_GROUND; B.vx += w.x * ww * dt; B.vy += w.y * ww * dt;
      // grass
      if (B.z <= 0.05) { const s2 = hyp(B.vx, B.vy), nd = Math.max(0, s2 - ZK.ROLL_DECEL * dt); if (s2 > 0) { B.vx *= nd / s2; B.vy *= nd / s2; } }
    }
    B.x += B.vx * dt; B.y += B.vy * dt;
  }
  // the whole path of a strike, for aiming and for the preview
  simFlight(x, y, vx, vy, vz, spin, maxT = 4) {
    const B = { x, y, z: 0.05, vx, vy, vz, spin }, out = [{ t: 0, x, y, z: 0 }], dt = 1 / 20;
    for (let t = dt; t <= maxT; t += dt) {
      this.ballStep(B, dt);
      out.push({ t, x: B.x, y: B.y, z: B.z, v: hyp(B.vx, B.vy) });
      if (B.z <= 0 && hyp(B.vx, B.vy) < 0.35) break;
      if (B.x < -2 || B.x > LEN + 2 || B.y < -2 || B.y > WID + 2) break;
    }
    return out;
  }
  // aim a strike at a point (bend and wind allowed for): the launch that passes closest to it, at the right pace
  aimAt(pl, tx, ty, lofted, bend = 0, arriveSpeed = 4) {
    const D = Math.max(2, hyp(tx - pl.x, ty - pl.y)), base = Math.atan2(ty - pl.y, tx - pl.x), ZK = this.ZK;
    let v, vz = 0, T = 0;
    if (lofted) { T = clamp(0.55 + D / 24, 0.7, 2.2); vz = G * T / 2; v = D / T; }
    else v = Math.min(26, Math.sqrt(arriveSpeed * arriveSpeed + 2 * ZK.ROLL_DECEL * D));
    const spin = bend * ZK.BEND * (lofted ? 1.2 : 1);
    let best = null;
    const tryA = a => { const path = this.simFlight(pl.x, pl.y, Math.cos(a) * v, Math.sin(a) * v, vz, spin, lofted ? T + 1.5 : 3.5);
      let md = 1e9, at = null; for (const q of path) { const d = hyp(q.x - tx, q.y - ty); if (d < md) { md = d; at = q; } }
      if (!best || md < best.md) best = { md, a, path, at }; };
    const steps = spin ? [-0.48, -0.32, -0.16, 0, 0.16, 0.32, 0.48] : [-0.08, 0, 0.08];
    for (const k of steps) tryA(base + k);
    for (const h of [0.06, 0.03, 0.012]) { const a0 = best.a; tryA(a0 - h); tryA(a0 + h); }
    return { vx: Math.cos(best.a) * v, vy: Math.sin(best.a) * v, vz, spin, path: best.path, at: best.at, miss: best.md };
  }
  // who can attack a ball on this path: zone defenders it passes through (or anyone it passes right by) who can get
  // to it before it's gone -- each one a chance to cut it out
  laneRisk(pl, path, side = pl.side) {
    const risks = [];
    for (const o of this.players) {
      if (o.side === side || o.gk) continue;
      const oz = this.zoneOf(o); let best = null;
      for (const q of path) {
        if (q.t < 0.15 || q.z > 2.1) continue;
        const inMyZone = oz && hyp(q.x - oz.x, q.y - oz.y) <= oz.R, near = hyp(q.x - o.x, q.y - o.y);
        if (!inMyZone && near > 1.6) continue;
        const need = Math.max(0, near - this.attackR(o)) / ((o.vmax || 7) * 0.85) + 0.15;
        if (need <= q.t) { best = q; break; }
      }
      if (best) risks.push({ o, at: best, p: this.cutChance(o, pl, best) });
    }
    return risks;
  }
  attackR(o) { return this.ZK.ATTACK_R + ((o.s.speed || 60) - 60) / 120 + (o.order && o.order.kind === 'guard' ? 0.3 : 0) + (this.sssOf(o) === 'domain' ? 1 : 0); }
  cutChance(o, passer, q) {
    const fast = (q.v || 10) > 16 ? 0.1 : (q.v || 10) < 6 ? -0.12 : 0;
    return clamp(0.32 + ((o.s.defense || 60) - (passer.s.pass || 60)) / 150 + (o.order && o.order.kind === 'guard' ? 0.12 : 0) - fast, 0.05, 0.85);
  }
  // pass quality: solid (straight to him), short (he comes back for it), overhit (he chases it)
  passQuality(pl, to, lofted, bend = 0) {
    const D = hyp(to.x - pl.x, to.y - pl.y), pressure = this.opps(pl).filter(o => hyp(o.x - pl.x, o.y - pl.y) < 3).length;
    const solid = clamp(0.5 + ((pl.s.pass || 60) - 60) / 70 - D / (lofted ? 110 : 70) - pressure * 0.08 - Math.abs(bend) * 0.05 - (lofted ? this.wind.s * 0.04 : 0), 0.15, 0.94);
    return { solid, short: (1 - solid) * 0.55, over: (1 - solid) * 0.45 };
  }
  // the pass as the player sees it before he plays it: chance it arrives clean (quality x nobody cutting it out)
  passOdds(pl, to, lofted, bend = 0) {
    const tgt = this.runPoint(to), aim = this.aimAt(pl, tgt[0], tgt[1], lofted, bend);
    const q = this.passQuality(pl, { x: tgt[0], y: tgt[1] }, lofted, bend), risks = this.laneRisk(pl, aim.path);
    const clean = risks.reduce((t, r) => t * (1 - r.p), 1);
    const chem = (this.chem || [100, 100])[pl.side];
    return { p: clamp((q.solid + q.short * 0.6 + q.over * 0.45) * clean * (0.9 + chem / 1000), 0.02, 0.98), quality: q, risks, path: aim.path, ab: null };
  }
  inPassRange(pl, to, lofted) { const D = hyp(to.x - pl.x, to.y - pl.y), r = 12 + (pl.s.pass || 60) * 0.25; return lofted ? D >= 10 && D <= r + 22 : D <= r; }
  // where a receiver will be: the end of his run if he has one, else where he stands
  runPoint(to) { const o = to.order; return o && (o.kind === 'move' || o.kind === 'call') && o.x != null ? [o.x, o.y] : [to.x, to.y]; }

  // ------------------------------------------------------------------ orders
  validOrder(pl, o) {
    const carrier = this.hold === pl;
    switch (o.kind) {
      case 'move': case 'dribble': case 'call': {
        if (o.ego && !(carrier && (this.egoAvail(pl) || this.sssOf(pl) === 'flow'))) return false;
        if (o.then && !['pass', 'long', 'shoot'].includes(o.then.kind)) return false;
        if (o.kind === 'call' && (carrier || !this.hold || this.hold.side !== pl.side)) return false;
        if ((o.kind === 'dribble') !== carrier) return false;
        const z = this.zoneById(o.z); return !!z && this.reachZones(pl, carrier).includes(z);
      }
      case 'guard': return !carrier && !pl.gk && this.zoneById(o.z) != null;
      case 'pass': case 'long': return carrier && o.to && o.to.side === pl.side && o.to !== pl && this.inPassRange(pl, o.to, o.kind === 'long');
    }
    return super.validOrder(pl, o);
  }
  // a carry's risk: who is standing in the zone he carries into (each a face-off; two is a double team)
  threatsZ(pl, z) { return this.defendersIn(z, pl.side).length; }
  dribbleRisk(pl, path) {
    const end = path && path.length ? path[path.length - 1] : [pl.c, pl.r], [x, y] = this.centre(end[0], end[1]), z = this.zoneAt(x, y);
    const ds = z ? this.defendersIn(z, pl.side) : [];
    let keep = 1; ds.slice(0, 2).forEach((o, i) => { keep *= 1 - (1 - this.clashWin(pl, o)) * (i ? 0.5 : 0.85); });
    return { keep, duels: ds.map(o => [o]), likely: ds.length };
  }
  clashWin(att, def) { let p = 0; for (const a of ['dribble', 'shield', 'release']) for (const d of ['tackle', 'jockey', 'block']) p += this.clashOdds(att, def, a, d).p; return p / 9; }
  elite(pl) { const ab = this.abBonus(pl, 'dribble'); return (pl.s.dribble || 0) >= 85 || (ab && (ab.tier === 'S' || ab.tier === 'A')) || this.sssOf(pl) === 'flow'; }

  // ------------------------------------------------------------------ AI (and everyone's default job)
  aiOrders(side) {
    const out = new Map(), H = this.hold, mine = this.players.filter(p => p.side === side), dir = this.dirOf(side);
    const used = new Map(), useZ = z => used.set(z.id, (used.get(z.id) || 0) + 1), slotOf = z => used.get(z.id) || 0;
    const fwd = x => (dir > 0 ? x : LEN - x) / LEN;
    const valZ = z => { const [c, r] = this.cellOf(z.x, z.y); return this.value(side, c, r); };
    const ment = (this.ment && this.ment[side]) || 0;
    if (H && H.side === side) {
      const others = mine.filter(p => p !== H && !p.gk).sort((a, b) => fwd(b.x) - fwd(a.x));
      const runners = 2 + ment; const hz = this.zoneOf(H); if (hz) useZ(hz);
      others.forEach((p, i) => {
        const opts = this.reachZones(p).map(z => {
          const dd = hyp(z.x - H.x, z.y - H.y), defs = this.defendersIn(z, side).length;
          const sc = (i < runners ? fwd(z.x) * 3 : fwd(z.x) * 1.2 - Math.abs(dd - 15) / 12) - defs * 0.9 - slotOf(z) * 1.1 + this.r() * 0.25;
          return { z, sc };
        }).sort((a, b) => b.sc - a.sc);
        const pick = opts[0];
        if (pick) { out.set(p, this.zoneOrder('move', p, pick.z, { slot: slotOf(pick.z) })); useZ(pick.z); } else out.set(p, { kind: 'hold' });
      });
      // the man on the ball: shoot, pass (into a run, with the bend that finds the gap) or carry it into a zone
      const so = this.shotOdds(H), cur = valZ(hz || { x: H.x, y: H.y }), P = this.pers(H) || { shoot: 1, pass: 0, dribble: 0 };
      const dg = 0.45 + this.danger(side, ...this.cellOf(H.x, H.y));
      let best = { ev: so.p * 2.1 * P.shoot * (1 + 0.15 * ment) - (1 - so.p) * 0.1 - (so.p < 0.11 ? 1 : 0), o: { kind: 'shoot' } };
      for (const m of this.mates(H)) for (const lofted of [false, true]) {
        if (!this.inPassRange(H, m, lofted)) continue;
        const run = out.get(m), saved = m.order; m.order = run;
        for (const bend of [0, -1, 1]) {
          if (bend && lofted) continue;
          const od = this.passOdds(H, m, lofted, bend), [rx, ry] = this.runPoint(m), rz = this.zoneAt(rx, ry);
          const v = (rz ? valZ(rz) : this.value(side, ...this.cellOf(rx, ry))) - cur;
          const ev = od.p * (v + (lofted ? 0.06 : 0.2) + P.pass + this.shotOdds({ ...m, ...Object.fromEntries([['c', this.cellOf(rx, ry)[0]], ['r', this.cellOf(rx, ry)[1]]]) }).p * 0.3) - (1 - od.p) * dg;
          if (ev > best.ev) best = { ev, o: { kind: lofted ? 'long' : 'pass', to: m, bend } };
        }
        m.order = saved;
      }
      for (const z of this.reachZones(H, true)) {
        if (hz && z.id === hz.id) continue;
        const rk = this.dribbleRisk(H, [this.cellOf(z.x, z.y)]), v = valZ(z) - cur;
        const ev = rk.keep * v - (1 - rk.keep) * dg + this.shotOdds({ ...H, c: this.cellOf(z.x, z.y)[0], r: this.cellOf(z.x, z.y)[1] }).p * 0.3 + P.dribble + 0.02;
        if (ev > best.ev) best = { ev, o: this.zoneOrder('dribble', H, z) };
      }
      if (best.o.kind === 'dribble' && (this.egoAvail(H) || this.sssOf(H) === 'flow')) {
        const [c, r] = this.cellOf(best.o.x, best.o.y), sp = this.shotOdds({ ...H, c, r }).p;
        if (sp >= 0.12 && (this.sssOf(H) === 'flow' || this.r() < 0.85 || this.bigMoment(H))) best.o = { ...best.o, ego: true, then: { kind: 'shoot' } };
      }
      out.set(H, best.o);
      for (const m of this.mates(H)) {
        if (!this.canOvertake(m) || this.ctl(m) || (side === this.human && !this.only)) continue;
        if (this.shotOdds(m).p > this.shotOdds(H).p + 0.06 && this.r() < 0.45) { out.set(m, { kind: 'overtake' }); break; }
      }
    } else if (H) {
      // out of possession: one (two, attacking) hunts the ball; the rest guard the zones that matter and mark the
      // most dangerous men near goal
      const ds = mine.filter(p => !p.gk).sort((a, b) => hyp(a.x - H.x, a.y - H.y) - hyp(b.x - H.x, b.y - H.y));
      if (ds[0]) out.set(ds[0], { kind: 'press' });
      if (ds[1] && (ment > 0 || ['hothead', 'workhorse'].includes(ds[1].p.persona)) && hyp(ds[1].x - H.x, ds[1].y - H.y) < 14) out.set(ds[1], { kind: 'press' });
      const ownGoalX = this.goalX(H.side), danger = z => 1 - Math.abs(z.x - ownGoalX) / LEN + (this.players.some(p => p.side !== side && !p.gk && this.inZone(p, z)) ? 0.35 : 0) + (hyp(z.x - H.x, z.y - H.y) < 16 ? 0.3 : 0);
      const zs = this.zones.slice().sort((a, b) => danger(b) - danger(a));
      const threats = this.players.filter(o => o.side !== side && !o.gk && o !== H && Math.abs(o.x - ownGoalX) < LEN * 0.33);
      for (const d of ds) {
        if (out.has(d)) continue;
        const t = threats.find(o => ![...out.values()].some(q => q.kind === 'mark' && q.who === o) && hyp(o.x - d.x, o.y - d.y) < 14);
        if (t && this.r() < 0.6) { out.set(d, { kind: 'mark', who: t }); continue; }
        const reach = this.reachZones(d), z = zs.find(q => reach.includes(q) && slotOf(q) < 1) || reach[0];
        if (z) { out.set(d, this.zoneOrder('guard', d, z)); useZ(z); } else out.set(d, { kind: 'hold' });
      }
    } else for (const p of mine) out.set(p, { kind: 'hold' });
    const gk = mine.find(p => p.gk);
    if (gk && !out.has(gk)) {
      const thr = H && H.side !== side ? Math.abs(H.x - this.goalX(H.side)) : 99;
      const through = thr < 18 && !this.opps(H).some(o => !o.gk && Math.abs(o.x - this.goalX(H.side)) < thr);
      out.set(gk, { kind: through && (gk.s.block || 60) >= 65 ? 'come' : thr < LEN / 3 ? 'narrow' : 'hold' });
    }
    return out;
  }

  // ------------------------------------------------------------------ play
  target(pl) {
    const o = pl.order, b = this.ball;
    // a free ball: the intended man runs onto it; anyone whose zone it is in, or who is closest, goes for it
    if (this.bf || (!b.owner && !b.fly && this.state === 'play')) {
      const B = this.bf || b, F = this.bf;
      if (F && F.to === pl && F.catchAt) return F.catchAt;
      if (F && F.chasers && F.chasers.has(pl)) return F.chaseAt.get(pl);
      if (!F && this.looseChasers && this.looseChasers.has(pl)) return [B.x, B.y];
    }
    if (!o) return [pl.x, pl.y];
    switch (o.kind) {
      case 'hold': return [pl.x, pl.y];
      case 'move': case 'dribble': case 'call': return [o.x, o.y];
      case 'guard': {
        const z = this.zoneById(o.z), H = b.owner;
        if (H && H.side !== pl.side && this.inZone(H, z)) return [H.x + H.vx * 0.25, H.y + H.vy * 0.25];   // he came into my zone
        const [gx, gy] = this.zonePoint(z, pl); return [gx, gy];
      }
      case 'zone': return super.target(pl);
    }
    return super.target(pl);
  }
  startPlay() {
    for (const side of [0, 1]) for (const [p, o] of this.plans[side]) if (o.z != null && o.x == null) { const z = this.zoneById(o.z); Object.assign(o, this.zoneOrder(o.kind, p, z)); }
    super.startPlay();
    // pace a run so he gets to his zone in the phase
    for (const p of this.players) {
      p.boost = null; const o = p.order;
      if (o && o.x != null && (o.kind === 'move' || o.kind === 'dribble' || o.kind === 'call')) {
        const need = hyp(o.x - p.x, o.y - p.y) / (this.K.PLAY * 0.85), v = p.vmax * (o.kind === 'dribble' ? 0.86 : 1);
        if (need > v) p.boost = { k: Math.min(1.6, need / v), t: 99 };
      }
    }
    if (this.setPiece) { for (const o of this.players) if (o.side !== this.setPiece.side) o.stun = Math.max(o.stun, 0.9); this.setPiece = null; }
    this.looseChasers = null;
  }
  playStep(dt) {
    const b = this.ball, K = this.K;
    this.playT += dt;
    for (const pl of this.players) pl.c = this.cellOf(pl.x, pl.y)[0], pl.r = this.cellOf(pl.x, pl.y)[1];
    for (const pl of this.players) {
      const [tx, ty] = this.target(pl);
      pl.tx = clamp(tx, 0.5, LEN - 0.5); pl.ty = clamp(ty, 0.5, WID - 0.5);
      const ok = pl.order && pl.order.kind;
      pl.urg = ok === 'press' || ok === 'guard' || ok === 'come' ? 1 : ok === 'mark' ? 0.95 : ok === 'dribble' ? 0.9 : 0.85;
      if (this.bf && (this.bf.to === pl || (this.bf.chasers && this.bf.chasers.has(pl)))) pl.urg = 1;
    }
    // Ego / Flow: the second action once the carry is done
    { const H = b.owner, o = H && H.order;
      if (o && o.then && !this.act && !this.bf && (hyp(H.x - H.tx, H.y - H.ty) < 0.8 || this.playT > K.PLAY * 0.7)) { this.act = { t: this.playT + 0.05, pl: H, o: o.then }; o.then = null; } }
    if (this.act && b.owner !== this.act.pl) this.act = null;
    if (this.act && this.playT >= this.act.t) { const a = this.act; this.act = null; this.launch(a.pl, a.o); return; }
    // a loose ball (not in flight): the nearest two of each side go for it; first there has it
    if (!b.owner && !b.fly && !this.bf) {
      if (!this.looseChasers) { this.looseChasers = new Set(); for (const s of [0, 1]) this.players.filter(p => p.side === s && !p.gk).sort((a, c) => hyp(a.x - b.x, a.y - b.y) - hyp(c.x - b.x, c.y - b.y)).slice(0, 2).forEach(p => this.looseChasers.add(p)); }
      const n = this.players.filter(p => !p.gk || Math.abs(b.x - this.goalX(1 - p.side)) < 16).sort((a, c) => hyp(a.x - b.x, a.y - b.y) - hyp(c.x - b.x, c.y - b.y))[0];
      if (n && hyp(n.x - b.x, n.y - b.y) < 0.75) { this.looseChasers = null; this.give(n); this.anim(n, 'trap'); if (n.side !== (b.last && b.last.side)) this.log('intercept', n.side, n, this.say(`${n.p.name} wins the loose ball.`, `${n.p.name} pounces on it.`)); }
    } else this.looseChasers = null;
    // the carrier meets a defender: a face-off -- two in his zone is a double team
    const H = b.owner;
    // progress, called out: into the box, in behind the last man
    if (H && this.boxed !== this.phaseNo && this.inBox(1 - H.side, ...this.cellOf(H.x, H.y))) { this.boxed = this.phaseNo; this.log('box', H.side, H, this.say(`${H.p.name} is into the box!`, `${H.p.name} gets in the area!`)); }
    else if (H && this.behind !== this.phaseNo && !this.opps(H).some(o => !o.gk && this.fwd(H.side, this.cellOf(o.x, o.y)[0]) >= this.fwd(H.side, this.cellOf(H.x, H.y)[0]))) { this.behind = this.phaseNo; this.log('behind', H.side, H, this.say(`${H.p.name} is in behind!`, `Nobody left but the keeper for ${H.p.name}!`)); }
    if (H && this.sssOf(H) === 'flow' && H.flowSkip !== this.phaseNo) {
      const o = this.opps(H).find(q => !q.gk && hyp(q.x - H.x, q.y - H.y) < K.CLASH_R);
      if (o) { H.flowSkip = this.phaseNo; o.stun = 1.2; this.anim(o, 'whiff'); this.log('dribble', H.side, H, `${H.p.name} flows straight past ${o.p.name}.`); }
    }
    if (H && !this.bf && this.clashN < K.MAX_CLASH && H.clashed !== this.phaseNo && !this.act) {
      const o = this.opps(H).filter(q => (!q.gk || this.inBox(q.side, ...this.cellOf(H.x, H.y))) && q.clashed !== this.phaseNo && q.stun <= 0)
        .sort((a, c) => hyp(a.x - H.x, a.y - H.y) - hyp(c.x - H.x, c.y - H.y))[0];
      if (o && hyp(o.x - H.x, o.y - H.y) < K.CLASH_R) { this.startClash(H, o); return; }
    }
    if (this.playT >= K.PLAY && !b.fly && !this.bf && !this.recv && !this.scripts.length && !this.act && !(b.owner && b.owner.order && b.owner.order.then) && (b.owner || this.playT > K.PLAY * 1.8)) this.endPlay();
    if (this.playT >= K.PLAY * 2.6 && !this.scripts.length) { this.act = null; this.bf = null; if (!b.fly) this.endPlay(); }   // never hang a phase
  }
  // a double team: the second man in the zone makes the carrier's odds worse; an elite dribbler can split it
  startClash(att, def) {
    const z = this.zoneOf(att);
    const second = this.opps(att).filter(o => o !== def && !o.gk && o.stun <= 0 && ((z && this.inZone(o, z)) || hyp(o.x - att.x, o.y - att.y) < 3.2))[0] || null;
    this.doubleTeam = second;
    super.startClash(att, def);
    if (this.fo) this.fo.second = second;
  }
  clashOdds(att, def, aPick, dPick) {
    const od = super.clashOdds(att, def, aPick, dPick);
    if (this.fo && this.fo.second && this.fo.att === att) od.p = clamp(od.p - this.ZK.DOUBLE_TEAM, 0.08, 0.92);
    return od;
  }
  resolveClash() {
    const C = this.fo;
    super.resolveClash();
    if (C && C.won && C.second && C.aPick === 'dribble') {
      if (this.elite(C.att)) {
        C.second.stun = 1.2; C.second.clashed = this.phaseNo; this.anim(C.second, 'whiff');
        this.log('dribble', C.att.side, C.att, this.say(`${C.att.p.name} splits the double team!`, `Through two of them! ${C.att.p.name}!`), { split: true });
      }
    }
    // fouls: a mistimed tackle
    if (C && C.dPick === 'tackle') {
      const hot = C.def.p.persona === 'hothead' ? 0.08 : 0, pf = C.won ? 0.32 + hot : 0.06 + hot;
      if (this.r() < pf) this.foul(C.def, C.att);
    }
  }
  foul(def, att) {
    this.stats.fouls[def.side]++;
    this.log('foul', def.side, def, this.say(`Foul by ${def.p.name}.`, `${def.p.name} goes through the back of him. Free kick.`));
    const rc = this.r(), yellowP = 0.3 + (def.p.persona === 'hothead' ? 0.1 : 0);
    if (rc < 0.03) this.card(def, 'red'); else if (rc < yellowP) this.card(def, 'yellow');
    // the free kick: the fouled side keeps it where it happened; the defence must give him room
    this.hold = att; this.ball.owner = att; this.ball.last = att; this.recv = null; this.bf = null;
    this.setPiece = { side: att.side, x: att.x, y: att.y };
    for (const o of this.opps(att)) { const d = hyp(o.x - att.x, o.y - att.y); if (d < 5) { const k = 5 / (d || 1); o.tx = att.x + (o.x - att.x) * k; o.ty = att.y + (o.y - att.y) * k; } }
    att.stun = 0; att.pendingReact = { t: 0.2, name: 'fall' };
    this.queue({ k: 'call', fn: () => { if (this.state === 'play' || this.state === 'clash') this.endPlay(true); } });
  }

  // a pass or long ball: struck with real pace, bend and wind; solid / short / overhit decided by the striker's skill
  launch(pl, o) {
    const b = this.ball;
    if (o.kind === 'shoot') { this.resolveShot(pl); return; }
    const to = o.to, lofted = o.kind === 'long', bend = o.bend || 0;
    if (!to || !this.players.includes(to)) return;
    const od = this.passOdds(pl, to, lofted, bend);
    if (od.ab) { this.spend(pl, od.ab); this.fire2(pl, od.ab, to); }
    this.stats.passes[pl.side]++;
    const [rx, ry] = this.runPoint(to), dx = rx - pl.x, dy = ry - pl.y, D = hyp(dx, dy) || 1, ux = dx / D, uy = dy / D;
    const q = this.passQuality(pl, { x: rx, y: ry }, lofted, bend), roll = this.r();
    const kind = roll < q.solid ? 'solid' : roll < q.solid + q.short ? 'short' : 'over';
    const off = kind === 'short' ? -(3 + this.r() * 3) : kind === 'over' ? 4 + this.r() * 4 : 0;
    const tx = clamp(rx + ux * off, 0.5, LEN - 0.5), ty = clamp(ry + uy * off, 0.5, WID - 0.5);
    const aim = this.aimAt(pl, tx, ty, lofted, bend, kind === 'short' ? 0.6 : kind === 'over' ? 7 : 4);
    pl.face = [dx, dy];
    const an = this.kickAnimName(pl, lofted ? 'cross' : 'ground', tx, ty);
    const lead = (this.contactT && this.contactT[an]) || 0.25;
    pl.actLead = lead; this.anim(pl, an); this.assist = pl;
    pl.kickAim = [tx, ty];
    pl.pendingKick = { t: lead, t0: lead, fn: () => {
      if (b.owner !== pl) return;
      b.owner = null; b.last = pl; this.hold = null;
      this.bf = { x: pl.x + ux * 0.4, y: pl.y + uy * 0.4, z: 0.05, vx: aim.vx, vy: aim.vy, vz: aim.vz, spin: aim.spin, from: pl, to, kind, lofted, t: 0, tried: new Set() };
      // where the receiver meets it: the first point on its path he can reach in time
      const path = aim.path; let meet = path[path.length - 1];
      for (const pt of path) { if (pt.z > 1.8) continue; if (hyp(pt.x - to.x, pt.y - to.y) / ((to.vmax || 7) * 0.9) <= pt.t + 0.1) { meet = pt; break; } }
      this.bf.catchAt = [meet.x, meet.y];
      // zone defenders the ball passes through go for it
      this.bf.chasers = new Map(); this.bf.chaseAt = new Map();
      for (const r of this.laneRisk(pl, path)) { this.bf.chasers.set(r.o, true); this.bf.chaseAt.set(r.o, [r.at.x, r.at.y]); }
      this.log('pass_out', pl.side, pl, '', { quality: kind });
    } };
  }
  // the free ball, frame by frame: anyone who can take it does (receiver controls; defenders cut it out)
  scriptBall(dt) {
    const F = this.bf, b = this.ball;
    if (!F) return super.scriptBall(dt);
    F.t += dt; this.ballStep(F, dt);
    b.x = F.x; b.y = F.y; b.z = F.z; b.vx = F.vx; b.vy = F.vy; b.vz = F.vz; b.owner = null;
    const sp = hyp(F.vx, F.vy);
    // out of play
    if (F.x < 0 || F.x > LEN || F.y < 0 || F.y > WID) { this.bf = null; this.outOfPlay(F); return; }
    const ZK = this.ZK;
    for (const p of this.players) {
      if (F.t < 0.12 && p === F.from) continue;
      if (F.z > (p.gk ? 2.6 : 2.0)) continue;
      const d = hyp(p.x - F.x, p.y - F.y);
      if (p.side === F.from.side) {
        if (d > ZK.CONTROL_R) continue;
        // a team-mate takes it: a first touch -- harder on a fast or awkward ball
        const touch = ((p.s.dribble || 60) + (p.s.offense || 60)) / 2, hard = Math.max(0, sp - 12) * 0.025 + (F.z > 0.8 ? 0.08 : 0);
        if (p !== F.to && sp > 9 && this.r() < 0.5) continue;           // a fast ball runs past a man it wasn't meant for
        if (this.r() < clamp(0.82 + (touch - 60) / 120 - hard, 0.45, 0.98)) { this.receive(p, F); return; }
        // heavy touch: it squirts away
        F.vx *= 0.45; F.vy *= 0.45; F.vx += (this.r() - 0.5) * 3; F.vy += (this.r() - 0.5) * 3; F.from = p; F.tried.add(p);
        this.log('heavy', p.side, p, this.say(`Heavy touch from ${p.p.name}.`, `${p.p.name} can't kill it.`)); return;
      }
      if (F.tried.has(p) || p.stun > 0) continue;
      const oz = this.zoneOf(p), inZone = oz && hyp(F.x - oz.x, F.y - oz.y) <= oz.R;
      if (d > (inZone ? this.attackR(p) : 0.8)) continue;
      F.tried.add(p);
      if (this.r() < this.cutChance(p, F.from, { v: sp })) {
        this.bf = null; this.give(p); p.face = [F.from.x - p.x, F.from.y - p.y];
        this.anim(p, F.z > 0.9 ? 'header_defend' : 'intercept');
        this.log('intercept', p.side, p, this.say(`${p.p.name} steps in and cuts it out!`, `Read it! ${p.p.name} intercepts.`)); this.gainSpirit(p, 8);
        return;
      }
      this.anim(p, 'whiff'); p.stun = 0.35;
    }
    if (F.z <= 0 && sp < 0.35) { this.bf = null; b.vx = b.vy = 0; }      // it stops: a loose ball, whoever gets there
  }
  receive(p, F) {
    this.bf = null; this.give(p);
    this.anim(p, F.z > 1 ? 'chest' : 'trap'); p.face = [F.vx || 1, F.vy || 0];
    p.order = { kind: 'hold' };
    // a striker's instinct: a clean chance off the pass is hit first time
    [p.c, p.r] = this.cellOf(p.x, p.y);
    if (F.to === p && !this.act && this.playT < this.K.PLAY * 0.9 && F.kind !== 'over' && this.shotOdds(p).p >= 0.26) { this.act = { t: this.playT + 0.12, pl: p, o: { kind: 'shoot' } }; this.log('firsttime', p.side, p, this.say(`${p.p.name} hits it first time!`, `Straight at goal from ${p.p.name}!`)); }
    if (F.to === p) { this.log('pass', p.side, F.from, F.kind === 'solid' ? '' : F.kind === 'short' ? this.say(`${p.p.name} comes back for it.`, '') : this.say(`${p.p.name} chases it down.`, ''), { to: p.p.id }); this.gainSpirit(F.from, 3); this.gainSpirit(p, 4); }
    else this.log('pass', p.side, F.from, '', { to: p.p.id });
  }
  outOfPlay(F) {
    const b = this.ball, side = 1 - (F.from ? F.from.side : 0);
    // over the line: the other side restarts -- a goal kick for the keeper, or a throw from the nearest man
    const overGoalLine = F.x < 0 || F.x > LEN, gk = this.keeper(side);
    b.vx = b.vy = 0;
    if (overGoalLine && gk) { this.goalKick(gk); return; }
    const n = this.players.filter(p => p.side === side && !p.gk).sort((a, c) => hyp(a.x - F.x, a.y - F.y) - hyp(c.x - F.x, c.y - F.y))[0];
    if (n) { b.x = clamp(F.x, 0.5, LEN - 0.5); b.y = clamp(F.y, 0.3, WID - 0.3); this.recv = null; this.hold = n; b.last = n; b.owner = null; this.log('out', side, n, this.say('Out of play.', 'It runs out.')); this.looseChasers = new Set([n]); }
  }
  // a goal kick: the ball is put down on the six-yard line and the keeper walks to it (no snapping)
  goalKick(gk) {
    const b = this.ball, d = this.dirOf(gk.side), gx = this.goalX(1 - gk.side);
    this.bf = null; b.owner = null; this.hold = gk; b.last = gk;
    this.queue({ k: 'goalkick', gk, spot: [gx + d * 5.5, WID / 2 + (this.r() - 0.5) * 6] });
  }
  begin(S) {
    if (S.k === 'goalkick') {
      const b = this.ball, { gk, spot } = S;
      b.hidden = true; let placed = false, done = false;
      S.wait = 0.45;                                                    // the ball boy: out of sight for a moment
      S.end = () => { b.hidden = false; };
      S.until = () => {
        if (!placed) { placed = true; b.x = spot[0]; b.y = spot[1]; b.z = 0; b.vx = b.vy = 0; b.hidden = false; gk.tx = spot[0] - this.dirOf(gk.side) * 0.4; gk.ty = spot[1]; gk.urg = 0.8; this.anim(gk, 'gk_place_ball'); }
        if (!done && hyp(gk.x - spot[0], gk.y - spot[1]) < 0.9) { done = true; b.owner = gk; this.hold = gk; this.log('goalkick', gk.side, gk, 'Goal kick.'); }
        return done;
      };
      S.max = 4;
      return;
    }
    super.begin(S);
  }
  // a shot that goes wide is a goal kick too (no snap into the keeper's hands)
  resolveShot(pl) {
    super.resolveShot(pl);
    const i = this.scripts.findIndex(s => s.k === 'call' && s.fn && String(s.fn).includes('endPlay(true)'));
    const S = this.scripts.find(s => s.k === 'shot');
    if (S && S.result === 'miss' && i >= 0) {
      const gk = this.keeper(1 - pl.side), old = this.scripts[i].fn;
      this.scripts[i].fn = () => { if (gk) this.goalKick(gk); this.queue({ k: 'call', fn: old }); };
    }
  }
  endPlay(force = false) {
    if (this.state !== 'play' && !force) return;
    for (const p of this.players) p.boost = null;
    this.state = 'settle';
    this.bf = null;
    for (const p of this.players) { [p.c, p.r] = this.cellOf(p.x, p.y); p.order = null; p.tx = p.x; p.ty = p.y; }
    const b = this.ball;
    if (!b.owner && !b.fly) {
      const n = [...this.players].sort((a, c) => hyp(a.x - b.x, a.y - b.y) - hyp(c.x - b.x, c.y - b.y))[0];
      this.give(n);
    } else if (b.owner) this.hold = b.owner;
    this.queue({ k: 'wait', wait: 0.2, fn: null });
    this.queue({ k: 'call', fn: () => this.nextPhase() });
  }
  // nothing in this model needs a man on a particular square
  free() { return true; }
}

export function runZoneHeadless(home, away, seed, opts = {}) {
  const e = new ZoneEngine(home, away, seed, { ...opts, human: -1 });
  e.finishInstant();
  return e;
}
void KNOBS;
