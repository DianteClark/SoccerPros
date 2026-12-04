// Arcade control: you are one player at a time. A stick moves him; three buttons do what the moment calls for.
//   On the ball:  A = pass (tap: to feet / hold: lofted over the top)   B = shoot (hold to charge, time slows: Focus)
//                 C = skill (take on the man in front of you; with nobody there, a little showboating)
//   Off the ball: A = tackle (tap) / contain (hold)   B = slide tackle   C = switch to the man nearest the ball
// The engine's AI plays everyone else, including your team-mates; the player you control is never driven by it.
import { LEN, WID, GOAL_W, BOX_D, BOX_HW } from './engine.js';

const hyp = Math.hypot, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const COSMETIC = new Set(['overtake', 'overtaken', 'press_close_down', 'block_lunge_pass', 'ball_chase_stretch', 'come_back_receive', 'jockey_pressure', 'faceoff_set_attack', 'faceoff_set_defend', 'whiff', 'trap', 'first_touch']);
export const SKILLS = ['stepover', 'crossover', 'drag_back', 'burst_cut', 'la_croqueta', 'roulette', 'elastico', 'cruyff', 'ball_roll', 'heel_chop', 'rainbow_flick', 'phantom_step'];

export class Pad {
  constructor(E, side, perks = {}) {
    this.E = E; this.side = side; this.perks = perks;
    this.stick = { x: 0, y: 0, m: 0 };
    this.cur = null; this.lastOwnerSide = null;
    this.focus = 1; this.charge = null; this.containing = false;
    this.skillCd = 0; this.switchT = 0; this.stats = { goals: 0, shots: 0, tackles: 0, skills: 0, passes: 0, assists: 0 };
    this.hero = perks.heroId != null ? perks.heroId : null;
    E.pad = this;
    if (perks.iron_lungs) for (const p of this.mine()) p.lungs = 0.6;
    this.half2 = false;
    this.pick(true);
  }
  // ---------------------------------------------------------------- who you are
  mine() { return this.E.players.filter(p => p.side === this.side); }
  live() { const E = this.E; return !E.done && !E.so && !E.restart && !E.pendingGoal && !E.highlight; }
  pick(force = false) {
    const E = this.E, b = E.ball, o = b.owner;
    if (o && o.side === this.side && !o.gk) { this.cur = o; return; }
    if (o && o.side === this.side && o.gk) { if (force || !this.cur || this.cur.gk) this.cur = this.nearest(); return; }
    // a pass of ours in flight: stay with the passer (give-and-go) until someone takes it
    if (!o && b.pass && b.pass.by && b.pass.by.side === this.side) { if (!this.cur) this.cur = b.pass.by; return; }
    // defending / loose ball: the man nearest the ball (with a little stickiness so it doesn't flicker)
    const n = this.nearest();
    if (force || !this.cur || this.cur.gk || !this.E.players.includes(this.cur)) { this.cur = n; return; }
    if (n !== this.cur && this.switchT <= 0 && this.stick.m < 0.3) {          // never yank him while you're steering
      const dc = hyp(this.cur.x - b.x, this.cur.y - b.y), dn = hyp(n.x - b.x, n.y - b.y);
      if (dn < dc - 5 || (o && o.side !== this.side && this.lastOwnerSide === this.side)) this.cur = n;
    }
  }
  nearest(excl = null) {
    const b = this.E.ball;
    return this.mine().filter(p => !p.gk && p !== excl && !p.injured).sort((a, c) => this.eta(a, b) - this.eta(c, b))[0] || this.mine()[0];
  }
  eta(p, b) { const t = hyp(p.x - b.x, p.y - b.y) / (p.vmax || 7); return hyp(p.x - (b.x + b.vx * t * 0.6), p.y - (b.y + b.vy * t * 0.6)); }
  // ---------------------------------------------------------------- every step
  update(dt) {
    const E = this.E, b = E.ball;
    this.skillCd -= dt; this.switchT -= dt;
    const os = b.owner ? b.owner.side : null;
    if (os !== null && os !== this.lastOwnerSide) { this.containing = false; this.pick(true); }
    else this.pick(false);
    if (os !== null) this.lastOwnerSide = os;
    if (!this.half2 && E.half === 2) { this.half2 = true; if (this.perks.second_wind) { for (const p of this.mine()) p.stamina = 1; this.focus = this.cap(); E.log('perk', this.side, null, 'Second Wind: your team is fresh again.'); } }
    if (this.perks.momentum && E.score[this.side] > (this.goalsSeen || 0)) {
      this.goalsSeen = E.score[this.side]; this.focus = this.cap();
      for (const p of this.mine()) for (const k of ['offense', 'defense', 'pass', 'shoot', 'dribble', 'speed']) if (p.s[k] != null) p.s[k] += 4;
    }
    // Focus: drains while you charge a shot (time is slowed), refills otherwise
    const cap = this.cap();
    if (this.charge) { this.charge.t += dt / (this.slowK || 1); this.focus = Math.max(0, this.focus - dt / (this.slowK || 1) * 0.5); }
    else this.focus = Math.min(cap, this.focus + dt * 0.12);
    if (this.otk && E.rt >= this.otk.t) { const { p, o } = this.otk; this.otk = null; if (b.owner === p && hyp(o.x - p.x, o.y - p.y) < 4) { E.anim(p, 'overtake'); E.anim(o, 'overtaken'); p.boost = { k: 1.3, t: 0.9 }; } }
    // charging but lost the ball: cancel
    if (this.charge && !this.charge.pen && b.owner !== this.cur) this.charge = null;
  }
  cap() { return 1 + (this.perks.focus_plus ? 0.5 : 0); }
  // the engine asks: is this player yours to move right now?
  drive(pl, dt) {
    if (pl !== this.cur || pl.gk || !this.live() || pl.injured) return false;
    const E = this.E, b = E.ball, st = this.stick, mine = b.owner === pl;
    // a flourish never steals your man: push the stick and you're back in charge
    if (pl.rootAct && COSMETIC.has(pl.act) && st.m > 0.3 && E.rt - (pl.actT0 || 0) > 0.15) pl.rootAct = null;
    if (pl.diveFly || pl.lunge || pl.rootAct) { E.move(pl, dt, 1); return true; }
    let tx = pl.x, ty = pl.y, u = 0.95;
    if (this.containing && b.owner && b.owner.side !== this.side) {
      // contain: goal-side of the carrier, a step off him, mirroring his moves; the stick nudges your angle
      const o = b.owner, gx = E.ownGoalX(this.side), dx = gx - o.x, dy = WID / 2 - o.y, d = hyp(dx, dy) || 1;
      tx = o.x + dx / d * 1.6 + o.vx * 0.25 + st.x * 1.2; ty = o.y + dy / d * 1.6 + o.vy * 0.25 + st.y * 1.2;
      pl.face = [o.x - pl.x, o.y - pl.y]; pl.jockey = true; u = 0.92;
      if (!this.containStart) { this.containStart = true; E.anim(pl, 'jockey_pressure'); }
    } else if (st.m > 0.12) {
      const sprint = st.m > 0.9 && pl.stamina > 0.35;
      const reach = (mine ? 3 : 4) * Math.min(1, st.m);
      tx = pl.x + st.x / st.m * reach; ty = pl.y + st.y / st.m * reach;
      u = sprint ? 1.0 : 0.9;
      if (sprint) { if (!pl.boost || pl.boost.k <= 1.1 || pl.boost.t <= dt * 2) pl.boost = { k: mine ? 1.04 : 1.1, t: dt * 2 }; pl.stamina = Math.max(0.3, pl.stamina - dt * 0.012 * (this.perks.engine ? 0.5 : 1)); }
      pl.face = [st.x, st.y];
      // closing down a carrier at a sprint: the press
      const o = b.owner;
      if (!mine && sprint && o && o.side !== this.side && hyp(o.x - pl.x, o.y - pl.y) < 5 && (!pl.pressT || E.rt - pl.pressT > 6)) { pl.pressT = E.rt; E.anim(pl, 'press_close_down'); }
    } else if (mine) {
      // no stick on the ball: he slows and sets himself over it
      tx = pl.x + pl.vx * 0.15; ty = pl.y + pl.vy * 0.15;
      const [o, od] = E.nearestOpp(pl);
      if (o && od < 3 && (!pl.setT || E.rt - pl.setT > 2.5) && hyp(pl.vx, pl.vy) < 1.5) { pl.setT = E.rt; E.anim(pl, 'faceoff_set_attack'); if (!o.gk && !(this.E.pad && this.E.pad.cur === o)) { o.face = [pl.x - o.x, pl.y - o.y]; E.anim(o, 'faceoff_set_defend'); } }
    }
    if (mine) { pl.dribble = st.m > 0.12 ? [st.x / st.m, st.y / st.m] : pl.dribble; pl.stallT = 0; }
    pl.tx = clamp(tx, -1, LEN + 1); pl.ty = clamp(ty, -1, WID + 1);
    if (this.charge && mine) { pl.tx = pl.x + (pl.tx - pl.x) * 0.3; pl.ty = pl.y + (pl.ty - pl.y) * 0.3; }   // setting himself for the strike
    const a0 = pl.acc; pl.acc = a0 * 1.8;                          // your man turns and stops on a sixpence
    E.move(pl, dt, u); pl.acc = a0;
    return true;
  }
  dirNow() {
    const p = this.cur, st = this.stick;
    if (st.m > 0.25) return [st.x / st.m, st.y / st.m];
    const v = hyp(p.vx, p.vy); if (v > 0.8) return [p.vx / v, p.vy / v];
    if (p.face && hyp(p.face[0], p.face[1]) > 0.01) { const f = hyp(p.face[0], p.face[1]); return [p.face[0] / f, p.face[1] / f]; }
    return [this.E.dirOf(this.side), 0];
  }
  canAct() { const p = this.cur, E = this.E; return p && E.ball.owner === p && !p.pendingKick && !p.pendingBurst && this.live(); }
  // ---------------------------------------------------------------- attacking
  // the team-mate you mean: the best one in the direction you point (a lane full of legs counts against him)
  passTarget(lofted, dir = this.dirNow()) {
    const E = this.E, p = this.cur;
    let best = null, bs = -1e9;
    for (const m of E.mates(p)) {
      if (m.injured) continue;
      const dx = m.x - p.x, dy = m.y - p.y, d = hyp(dx, dy) || 1, cos = (dx * dir[0] + dy * dir[1]) / d;
      if (cos < 0.45 || d < 3) continue;
      let lane = 0; if (!lofted) for (const o of E.opps(p)) { const t = clamp(((o.x - p.x) * dx + (o.y - p.y) * dy) / (d * d), 0, 1), q = hyp(p.x + dx * t - o.x, p.y + dy * t - o.y); if (t > 0.08 && t < 0.95 && q < 1.6) lane += 1; }
      const sc = cos * 2.2 - Math.abs(d - (lofted ? 26 : 13)) / 18 - lane * 0.9 + (m.gk ? -1.5 : 0);
      if (sc > bs) { bs = sc; best = m; }
    }
    return best;
  }
  pass(lofted = false) {
    if (!this.canAct()) return false;
    const E = this.E, p = this.cur, dir = this.dirNow(), m = this.passTarget(lofted, dir);
    if (m) {
      E.kickTo(p, m.x, m.y, lofted ? 'long' : 'ground', m);
      this.recv = m;
    } else {
      // nobody that way: into space for a runner
      const d = lofted ? 22 : 12, tx = clamp(p.x + dir[0] * d, 1, LEN - 1), ty = clamp(p.y + dir[1] * d, 1.5, WID - 1.5);
      E.kickTo(p, tx, ty, lofted ? 'long' : 'ground', null);
    }
    this.stats.passes++;
    if (this.perks.wall_pass) p.boost = { k: 1.25, t: 1.3 };
    return true;
  }
  beginShot() { if (!this.canAct()) return false; this.charge = { t: 0 }; return true; }
  // power builds over 0.8 s and overcooks after that (blazed over the bar if you hold on too long)
  power() { if (!this.charge) return 0; const t = this.charge.t; return t < 0.8 ? 0.25 + t / 0.8 * 0.7 : Math.min(1.2, 0.95 + (t - 0.8) * 0.45); }
  releaseShot() {
    if (!this.charge) return false;
    const pw = this.power(); this.charge = null;
    if (!this.canAct()) return false;
    const E = this.E, p = this.cur, st = this.stick;
    // aim: the stick's up/down picks the corner; no stick = the far post
    const farY = p.y < WID / 2 ? 1 : -1;
    const aimY = st.m > 0.3 ? clamp(st.y / Math.max(0.35, st.m) * 1.1, -1, 1) : farY * 0.8;
    const lat = st.m > 0.3 ? st.x * E.dirOf(this.side) : 1;
    p.userAim = { y: aimY, p: Math.min(1, pw) + (pw > 1 ? (pw - 1) : 0), curl: this.perks.curl_merchant ? -Math.sign(aimY || 1) * 1.4 : Math.abs(lat) < 0.5 ? -Math.sign(aimY || 1) * 0.6 : null, rocket: this.perks.rocket_boot ? 1.12 : 1, acc: this.shotAcc(p) };
    if (this.perks.long_ranger && !this.inBox(p)) p.userAim.rocket *= 1.08;
    E.shoot(p);
    this.stats.shots++;
    return true;
  }
  inBox(p) { const E = this.E, gx = E.goalX(this.side); return Math.abs(p.x - gx) < BOX_D && Math.abs(p.y - WID / 2) < BOX_HW; }
  shotAcc(p) {
    const P = this.perks; let a = 1; const box = this.inBox(p);
    if (P.poacher && box) a *= 0.7; if (P.long_ranger && !box) a *= 0.75; if (P.lucky_boots) a *= 0.85;
    return a;
  }
  skill() {
    if (!this.canAct() || this.skillCd > 0) return false;
    const E = this.E, p = this.cur, dir = this.dirNow();
    this.skillCd = 1.1; this.stats.skills++;
    // the man you are taking on: in front of you, close
    const v = E.opps(p).filter(o => !o.gk && o.stun <= 0).map(o => [o, hyp(o.x - p.x, o.y - p.y)]).filter(([o, d]) => d < 3.6 && ((o.x - p.x) * dir[0] + (o.y - p.y) * dir[1]) / d > -0.2).sort((a, c) => a[1] - c[1])[0];
    if (!v) {
      // showboat: a flick with nobody to beat (spirit for the crowd)
      const sk = SKILLS[Math.floor(E.r() * 5)];
      p.face = dir; E.anim(p, 'nes:' + sk); E.gainSpirit(p, this.perks.showboat ? 10 : 3);
      if (this.perks.showboat) this.focus = Math.min(1.5, this.focus + 0.15);
      return true;
    }
    const [o, d] = v;
    // timing: take him on as he commits (closing in fast, or lunging) and it's far likelier to come off
    const closing = -((o.vx * (o.x - p.x) + o.vy * (o.y - p.y)) / (d || 1));
    const timing = closing > 2.5 ? 0.14 : closing > 1 ? 0.07 : d > 2.6 ? -0.1 : 0;
    const pWin = clamp(0.48 + ((p.s.dribble || 60) - (o.s.defense || 60)) / 90 + timing + (this.perks.showboat ? 0.06 : 0) + (this.perks.nutmeg_king ? 0.08 : 0) + (this.perks.lucky_boots ? 0.04 : 0) + (o.flags && o.flags.unshakeable ? -0.1 : 0), 0.12, 0.9);
    const won = E.r() < pWin;
    p.face = dir;
    E.duel(o, p, d, !won, null, null);          // the engine's choreography: he commits, you do the skill (or he takes it off you)
    if (won) { this.skillWin = E.rt; if (this.perks.nutmeg_king) this.focus = Math.min(this.cap(), this.focus + 0.4); E.log('skillwin', this.side, p, '', { victim: o.p.id }); this.otk = { t: E.rt + 0.7, p, o }; }
    return true;
  }
  // ---------------------------------------------------------------- defending
  tackle() {
    const E = this.E, p = this.cur, b = E.ball, o = b.owner;
    if (!p || p.gk || !this.live() || p.cd > 0 || p.stun > 0 || (o && o.side === this.side)) return false;
    this.stats.tackles++;
    if (o && !o.gk) {
      const d = hyp(o.x - p.x, o.y - p.y);
      if (d < 1.8) {
        p.cd = 0.6;
        const behind = (o.vx * (o.x - p.x) + o.vy * (o.y - p.y)) > 0.6 * hyp(o.vx, o.vy) * d;
        if (behind && E.r() < (this.perks.hothead ? 0.3 : 0.15) && E.foulCheck(p, o, d, true)) return true;
        const pw = clamp(0.4 + ((p.s.defense || 60) - (o.s.dribble || 60)) / 100 + (this.containing ? 0.12 : 0) + (this.perks.wall ? 0.1 : 0) + (this.perks.hothead ? 0.15 : 0) - (d > 1.3 ? 0.1 : 0), 0.1, 0.9);
        E.duel(p, o, d, E.r() < pw, null, null);
        return true;
      }
    }
    // nothing to tackle: a poke at thin air costs you a beat
    p.face = this.dirNow(); E.anim(p, 'whiff'); p.cd = 0.5; p.stun = 0.25;
    return true;
  }
  slide() {
    const E = this.E, p = this.cur, b = E.ball, o = b.owner;
    if (!p || p.gk || !this.live() || p.cd > 0 || p.stun > 0 || (o && o.side === this.side)) return false;
    const dir = this.dirNow(), L = 3.4;
    p.face = dir; p.cd = 1.2; this.stats.tackles++;
    const tx = clamp(p.x + dir[0] * L, 0, LEN), ty = clamp(p.y + dir[1] * L, 0, WID);
    p.lunge = { t0: E.rt || 0, dur: 0.38, fx: p.x, fy: p.y, tx, ty };
    E.anim(p, 'slide_tackle');
    p.pendingTouch = { t: 0.3, fn: () => {
      const c = E.ball.owner, bb = E.ball;
      p.stun = 0.7;
      if (c && c.side !== this.side && !c.gk) {
        const d = hyp(c.x - p.x, c.y - p.y);
        if (d < 1.6) {
          const behind = (c.vx * (c.x - p.x) + c.vy * (c.y - p.y)) > 0.5 * hyp(c.vx, c.vy) * d;
          if (behind && E.r() < (this.perks.hothead ? 0.8 : 0.55)) { E.foulCheck(p, c, d, true); return; }
          if (E.r() < clamp(0.62 + ((p.s.defense || 60) - (c.s.dribble || 60)) / 110 + (this.perks.wall ? 0.08 : 0) + (this.perks.hothead ? 0.12 : 0), 0.2, 0.94)) {
            bb.owner = null; bb.last = p; const a = Math.atan2(dir[1], dir[0]) + E.r.norm(0, 0.5); bb.vx = Math.cos(a) * 7; bb.vy = Math.sin(a) * 7; bb.pass = null;
            c.stun = 1.2; E.anim(c, 'fall'); E.log('tackle', p.side, p, E.say(`${p.p.name} slides in and takes it!`, `Clean as you like from ${p.p.name}!`));
          } else { c.face = [c.vx, c.vy]; E.log('dribble', c.side, c, `${c.p.name} hurdles the challenge.`); }
        }
      } else if (!c && hyp(bb.x - p.x, bb.y - p.y) < 1.4 && bb.z < 0.5) {
        const a = Math.atan2(dir[1], dir[0]); bb.vx = Math.cos(a) * 9; bb.vy = Math.sin(a) * 9; bb.last = p; bb.pass = null;
      }
    } };
    return true;
  }
  // penalties: 'shoot' when it's your kick, 'save' when it's theirs (you guess for your keeper)
  penMode() {
    const S = this.E.so; if (!S || S.state !== 'setup' || !S.taker) return null;
    if (S.taker.side === this.side) return this.penShot ? null : 'shoot';
    return this.penGuess === undefined ? 'save' : null;
  }
  penBegin() { if (this.penMode() === 'shoot') this.charge = { t: 0, pen: true }; }
  penRelease() {
    const m = this.penMode(), st = this.stick;
    if (m === 'shoot' && this.charge) { const pw = this.power(); this.charge = null; this.penShot = { y: st.m > 0.3 ? clamp(st.y / Math.max(0.35, st.m) * 1.1, -1, 1) : 0, p: Math.min(1.15, pw) }; this.stats.shots++; }
    else if (m === 'save') this.penGuess = st.m > 0.3 && Math.abs(st.y) > 0.3 * st.m ? Math.sign(st.y) : 0;
  }
  contain(on) { this.containing = !!on && this.E.ball.owner && this.E.ball.owner.side !== this.side; if (!this.containing) this.containStart = false; }
  switchMan() {
    if (!this.live()) return false;
    const b = this.E.ball; if (b.owner && b.owner.side === this.side) return false;
    const n = this.nearest(this.cur); if (n) { this.cur = n; this.switchT = 1.2; }
    return true;
  }
  attacking() { const b = this.E.ball; return !!(b.owner && b.owner.side === this.side); }
}
void GOAL_W;
