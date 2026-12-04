// Live match engine: real ball physics + team AI. Pure simulation (no DOM) so it can run headless.
// Units: metres, seconds. Pitch grows with the format (3v3 44 x 28 .. 11v11 105 x 68), no offside. Home (side 0) attacks +x, away attacks -x.
import { RNG, FORMATIONS, formationRoles, unlockedMoves, prettyMove, ROLE_GROUP, overall } from './data.js';
import { abilitiesOf, TIERS, clashPower, typeEdge } from './abilities.js';
import { nesMoveFor } from './nes3.js';
import { TRAITS } from './builds.js';
import { EGO, SSS, egoKind } from './ego.js';

export const GOAL_W = 7.32, GOAL_H = 2.44;
// pitch size follows the format: 3v3 is a cage, 8v8 is the full small-sided pitch (live bindings: importers see the change)
// arenas: surface + climate. roll < 1 = faster ball (less friction), err > 1 = less accurate touches
export const ARENAS = {
  stadium: { name: 'Stadium', surface: 'grass', climate: 'temperate', roll: 1, err: 1, desc: 'Premium striped grass. Rain, fog and winter cold come and go.' },
  park: { name: 'Park Ground', surface: 'worn', climate: 'temperate', roll: 1.12, err: 1.1, desc: 'Patchy grass, muddy goalmouths: bobbles, slips, a slower ball.' },
  turf: { name: '4G Turf', surface: 'turf', climate: 'temperate', roll: 0.86, err: 0.95, desc: 'Artificial turf: fast, true roll; one-touch football flies.' },
  desert: { name: 'Desert Bowl', surface: 'dry', climate: 'hot', roll: 0.93, err: 1, desc: 'Dry, hard and hot: the ball runs on, legs go early.' },
  alpine: { name: 'Alpine Ground', surface: 'grass', climate: 'alpine', roll: 1.05, err: 1.05, desc: 'High and cold: snow, frozen pitches and breath in the air.' },
  dome: { name: 'The Dome', surface: 'grass', climate: 'indoor', indoor: true, roll: 1, err: 0.97, desc: 'Indoors: no weather, perfect conditions every time.' },
};
export const arenaFor = t => t && t.arena && ARENAS[t.arena] ? t.arena : ['stadium', 'stadium', 'park', 'turf', 'desert', 'alpine', 'dome', 'stadium'][((t && t.id) || 0) % 8];
export const PITCH_SIZES = { 2: [40, 26], 3: [44, 28], 4: [50, 32], 5: [56, 36], 6: [61, 39], 7: [67, 43], 8: [72, 46], 9: [84, 54], 10: [95, 61], 11: [105, 68] };
export let LEN = 72, WID = 46, BOX_D = 12, BOX_HW = 13.5, SIX_D = 4, SIX_HW = 7, PEN_D = 8.5, CIRCLE_R = 7;
let SC = LEN / 105;                       // tactical distances were tuned on a 105 m pitch
export function setPitch(n = 8) {
  const [l, w] = PITCH_SIZES[Math.max(2, Math.min(11, n))];
  const k = l / 72, kw = w / 46;
  // small-sided pitches scale down from 8v8; 9v9 and up grow toward the real 105 x 68 markings
  LEN = l; WID = w; BOX_D = Math.min(16.5, 12 * k); BOX_HW = Math.min(20.16, Math.max(GOAL_W / 2 + 4, 13.5 * kw)); SIX_D = Math.min(5.5, Math.max(3, 4 * k)); SIX_HW = Math.min(9.16, Math.max(GOAL_W / 2 + 1.5, 7 * kw));
  PEN_D = Math.min(11, Math.max(6.5, 8.5 * k)); CIRCLE_R = Math.min(9.15, Math.max(4.5, 7 * k)); SC = LEN / 105;
}
export const sizeOf = (home, away) => Math.max(home.lineup.length, away.lineup.length, 2);
const G = 9.81, ROLL = 2.6, DRAG = 0.06, BOUNCE = 0.5;
export const TIME_SCALE = 12;           // match seconds per real second (90 min ~ 7.5 real minutes at 1x)

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const hyp = Math.hypot;

function xiOf(t) {
  const roles = formationRoles(t.formation);
  return t.lineup.map((id, i) => ({ p: t.players.find(p => p.id === id), slot: i, role: roles[i] }));
}

// seconds a player stays planted, and the fraction of pace he keeps, while the action animation plays
// (numbers: [secs, 0.1]; down states keep nothing so bodies on the turf never slide)
const PLANT = { half_turn: [0.05, 1], outside_run: [0.05, 1], set_hop: [0.05, 1], block_tackle: [0.6, 0], header_back: [0.45, 0.1], aerial_side_win: [0.8, 0.08], aerial_side_lose: [0.9, 0], long_throw: [0.9, 0], gk_roll_sprint: [0.35, 1], nutmegged: [1.3, 0], sombreroed: [1.3, 0], elastico_fall: [1.8, 0], gk_chipped: [1.6, 0], shirt_tugged: [0.8, 0.2], shirt_tug: [0.8, 0.3], int_dive: [0.9, 0], gk_sweep: [0.9, 0.3], gk_scramble: [1.0, 0], awe: [1.25, 0], ego_steal: [0.75, 0.3], sss_brace: [0.6, 0.1], sss_hold: [1.0, 0], blown_back: [2.4, 0], flash_ball: [0.75, 1], awaken_run: [0.45, 1], ego_awaken: [1.1, 0], metavision: [0.9, 0.1], spun: [1.6, 0], left_behind: [1.1, 0.15], flash_step: [0.7, 0.6], poke: 0.5, block: 0.55, star_block: 0.6, whiff: 0.6, header_attack: 0.45, header_defend: 0.45, chest: [0.7, 0.12], trap: [0.4, 0], intercept: 0.4, shoulder: 0.4,
  catch_low: 0.6, catch_chest: 0.6, catch_high: 0.7, punch: 0.6, smother: 0.7, throw: 0.7, roll_out: 0.7, throw_overarm: 0.8, feint: 0.3,
  diving_header: [0.9, 0.3], diving_clear: [0.9, 0.3], flying_intercept: [0.8, 0.35], scan: 0.75, fake_shot: 0.6, zone_awaken: 0.9,
  scorpion_clear: [1.6, 0.2], flip_throw: 1.0, aerial_win: [0.8, 0.08], aerial_lose: [1.0, 0.1], miss_hands: [1.2, 0.05], wall_jump: [0.7, 0], kneel: [9, 0], cramp: [3.2, 0], turn_touch: [0.5, 0.1], slide_block: [0.9, 0.3], flick_on: 0.5, sim_dive: [1.6, 0], call: 0.7, fall: [1.9, 0], crossed: [1.1, 0.06], ankle_break: [1.6, 0], dive: [2.2, 0], parry: [2.0, 0] };
const SKILL_NAME = { la_croqueta: 'la croqueta', heel_chop: 'heel chop', ball_roll: 'sole roll', scoop_turn: 'scoop turn', sombrero_flick: 'sombrero flick', burst_cut_R: 'burst of pace', crossover: 'crossover', stepover: 'step-over', elastico: 'elastico', nutmeg: 'nutmeg', drag_back: 'drag-back', cruyff: 'Cruyff turn', burst_cut: 'burst of pace', roulette: 'roulette', rainbow_flick: 'rainbow flick', fake_shot: 'dummy shot', phantom_step: 'phantom double-touch' };

export class Engine {
  constructor(home, away, seed, opts = {}) {
    this.size = opts.size || sizeOf(home, away); setPitch(this.size);
    this.smallK = Math.max(0, 8 - this.size);          // 0 for 8v8 .. 6 for 2v2
    this.bigK = Math.max(0, this.size - 8);            // 0 for 8v8 .. 3 for 11v11 (crowded boxes need braver shooting)
    this.r = RNG(seed || 1);
    this.tr = RNG((seed || 1) * 13 + 1);                 // commentary wording only (keeps play deterministic)
    // matchday conditions (deterministic per fixture): rain makes the ball skid on
    const wr = RNG(((opts.weatherSeed ?? seed) || 1) * 7 + 3), w1 = wr(), w2 = wr(), w3 = wr();
    const winter = opts.week != null && opts.week >= 11 && opts.week <= 19;
    // the arena decides the surface and what weather is possible (a dome is always perfect)
    const arena = ARENAS[opts.arena] ? opts.arena : arenaFor(home);
    const A = ARENAS[arena];
    let wx = opts.wx || null;
    if (!wx) {
      if (A.indoor) wx = 'dome';
      else if (A.climate === 'hot') wx = w2 < 0.65 ? 'heat' : 'clear';
      else if (A.climate === 'alpine') wx = w2 < (winter ? 0.6 : 0.3) ? 'snow' : w2 < 0.75 ? 'cold' : 'clear';
      else wx = winter && w2 < 0.3 ? 'snow' : w2 < 0.2 ? 'rain' : w2 < 0.27 ? 'fog' : winter && w2 < 0.45 ? 'cold' : 'clear';
    }
    const snow = wx === 'snow';
    this.arena = arena;
    this.weather = { kind: wx, arena, surface: A.surface, night: !A.indoor && w1 < 0.3, rain: wx === 'rain', overcast: snow || wx === 'rain' || wx === 'fog' || (!A.indoor && w3 < 0.25), snow, heat: wx === 'heat', cold: wx === 'cold' || snow, fog: wx === 'fog', dome: !!A.indoor };
    // the surface and the weather change how the ball runs and how players tire
    this.roll = ROLL * (wx === 'rain' ? 0.72 : snow ? 1.45 : 1) * A.roll;
    this.passErr = (wx === 'rain' ? 1.15 : snow ? 1.2 : wx === 'fog' ? 1.08 : 1) * A.err;
    this.tire = wx === 'heat' ? 1.35 : wx === 'cold' ? 0.92 : 1;
    this.slip = wx === 'rain' ? 0.04 : snow ? 0.05 : A.surface === 'worn' ? 0.02 : 0;
    this.teams = [home, away];
    this.clock = 0;                      // match seconds
    this.score = [0, 0];
    this.scorers = [];
    this.events = [];
    this.stats = { shots: [0, 0], onTarget: [0, 0], poss: [0, 0], passes: [0, 0], corners: [0, 0], fouls: [0, 0], yellows: [0, 0], reds: [0, 0] };
    this.ment = [home, away].map(t => ({ defensive: -1, balanced: 0, attacking: 1 })[t.mentality] || 0);
    this.cards = [];
    this.injuries = [];
    this.players = [];
    for (const side of [0, 1]) {
      const t = this.teams[side], F = FORMATIONS[t.formation];
      for (const s of xiOf(t)) this.players.push(this.makePl(s.p, t, side, s.role, F[s.slot][0], F[s.slot][1]));
      if (this.players.some(q => q.side === side && q.gk && q.flags.organiser))
        for (const q of this.players) if (q.side === side && !q.gk && ROLE_GROUP[q.role] === 'DF') q.s.defense = Math.min(110, q.s.defense + 3);
    }
    this.appeared = new Set(this.players.map(p => p.p.id));
    // each side's ace: the best outfielder on the pitch
    for (const side of [0, 1]) { const a = this.players.filter(p => p.side === side && !p.gk).sort((x, y) => overall(y.p) - overall(x.p))[0]; if (a) a.ace = true; }
    this.zoneCount = [0, 0]; this.egoCount = [0, 0]; this.rival = !!opts.rival;
    this.subQueue = []; this.subsUsed = [0, 0]; this.human = opts.human ?? -1; this.knockout = !!opts.knockout;
    this.deferCuts = !!opts.deferCuts; this.ts = opts.timeScale || null;
    this.ball = { x: LEN / 2, y: WID / 2, z: 0, vx: 0, vy: 0, vz: 0, owner: null, last: null, shot: null, pass: null, lastSide: 0 };
    this.restart = null;                 // pending set piece
    this.highlight = null;               // {kind, player, move, other, ...} consumed by the viewer
    this.hlCooldown = 0;
    this.half = 1;
    this.pendingGoal = null;
    this.setKickoff(0, true);
    this.log('kickoff', 0, null, `Kick-off! ${home.name} vs ${away.name}`);
  }

  makePl(p, t, side, role, fx, fy) {
    const gk = role === 'GK';
    // an outfielder pressed into goal: weak keeper numbers made from what he has
    const raw = gk && p.stats.save == null ? { ...p.stats, save: (p.stats.defense || 50) * 0.5, block: (p.stats.defense || 50) * 0.6, catch: 35, position: 35, reaction: (p.stats.speed || 50) * 0.5, coaching: 30 } : p.stats;
    // every engine player gets a full stat block; keepers get outfield stand-ins derived from GK stats
    const st = gk ? { ...raw, speed: (raw.reaction || 60) * 0.8, offense: 20, defense: raw.block || 60, pass: raw.coaching || 60,
      shoot: 30, dribble: 35 } : { ...raw };
    // passive traits in the player's loadout: in-match stat edges plus behaviour flags
    const flags = {};
    for (const x of (p.loadout && p.loadout.passive) || []) {
      const T = x && x.startsWith('t:') && TRAITS[x.slice(2)]; if (!T) continue;
      for (const [k, v] of Object.entries(T.boost || {})) st[k] = Math.min(110, (st[k] ?? 60) + v);
      if (T.flag) flags[T.flag] = true;
    }
    return { flags, ego: egoKind(p), sss: p.sss && SSS[p.sss] ? p.sss : null,
      p, s: st, team: t, side, role, fx, fy, gk,
      x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0,
      vmax: gk ? 6.6 + (st.reaction || 60) / 60 : 6.4 + (st.speed / 100) * 3.2,
      acc: gk ? 9 : 7 + (st.speed / 100) * 5,
      cd: 0, stun: 0, think: this.r() * 0.3, act: null, actN: 0, stamina: (p.fitness ?? 100) / 100, yellow: 0,
      ab: abilitiesOf(p), spirit: 25 + this.r() * 25, abT: -999,
    };
  }

  // ---------------------------------------------------------------- substitutions (applied at the next stoppage)
  bench(side) {
    const t = this.teams[side], on = new Set([...this.appeared]);
    return t.players.filter(p => !on.has(p.id) && !t.lineup.includes(p.id) && !(p.injured > 0));
  }
  requestSub(side, outId, inId) {
    if (this.subsUsed[side] + this.subQueue.filter(q => q.side === side).length >= 5) return false;
    if (this.subQueue.some(q => q.outId === outId || q.inId === inId)) return false;
    this.subQueue.push({ side, outId, inId });
    return true;
  }
  applySubs() {
    if (this.formQueue && this.formQueue.length) this.applyFormations();
    const q = this.subQueue; this.subQueue = [];
    for (const { side, outId, inId } of q) {
      const out = this.players.find(p => p.p.id === outId && p.side === side);
      const inP = this.teams[side].players.find(p => p.id === inId);
      if (!out || !inP || this.appeared.has(inId) || this.subsUsed[side] >= 5) continue;
      const pl = this.makePl(inP, this.teams[side], side, out.role, out.fx, out.fy);
      pl.x = LEN / 2 + (side ? 1.5 : -1.5); pl.y = WID + 0.6; pl.cd = 0.5;
      if (this.ball.owner === out) this.ball.owner = null;
      if (this.restart && this.restart.taker === out) this.restart.taker = pl;
      if (this.restart && this.restart.wall) for (const w of this.restart.wall) if (w.p === out) w.p = pl;
      this.players[this.players.indexOf(out)] = pl;
      this.offPitch = (this.offPitch || []).concat(out);
      out.leaveY = out.y < WID / 2 ? -1.8 : WID + 1.8; out.stun = 0; (this.leaving = this.leaving || []).push(out);
      this.appeared.add(inId); this.subsUsed[side]++;
      this.log('sub', side, pl, `Substitution ${this.teams[side].short}: ${inP.name} replaces ${out.p.name}.`, { out: outId });
    }
  }
  // ---------------------------------------------------------------- live formation changes (applied at the next stoppage)
  setFormation(side, f) {
    if (!FORMATIONS[f]) return false;
    this.formQueue = (this.formQueue || []).filter(q => q.side !== side).concat({ side, f });
    if (this.restart || this.pendingGoal || this.ball.dead) this.applyFormations();
    return true;
  }
  applyFormations() {
    const q = this.formQueue || []; this.formQueue = [];
    for (const { side, f } of q) {
      const F = FORMATIONS[f], roles = formationRoles(f);
      const slots = F.map((pos, i) => ({ pos, role: roles[i] })).filter(x => x.role !== 'GK').sort((a, c) => a.pos[1] - c.pos[1] || a.pos[0] - c.pos[0]);
      const outf = this.players.filter(p => p.side === side && !p.gk).sort((a, c) => a.fy - c.fy || a.fx - c.fx);
      outf.forEach((pl, i) => { const sl = slots[Math.min(i, slots.length - 1)]; pl.fx = sl.pos[0]; pl.fy = sl.pos[1]; pl.role = sl.role; pl.space = null; pl.spaceT = 0; });
      (this.forms = this.forms || [null, null])[side] = f;
      this.log('tactic', side, null, `${this.teams[side].short} switch to a ${f}.`, { formation: f });
    }
  }
  formationOf(side) { return (this.forms && this.forms[side]) || this.teams[side].formation; }

  // the computer manager reads the score: chase the game late on, or shut up shop
  aiTactics() {
    const m = this.clock / 60;
    for (const side of [0, 1]) {
      if (side === this.human || m < 60) continue;
      const diff = this.score[side] - this.score[1 - side];
      const base = ({ defensive: -1, balanced: 0, attacking: 1 })[this.teams[side].mentality] || 0;
      const want = diff < 0 && m >= 65 ? 1 : diff > 0 && m >= 75 ? -1 : base;
      if (want !== this.ment[side]) {
        this.ment[side] = want;
        if (want !== base) this.log('tactic', side, null, want > 0 ? `${this.teams[side].short} throw bodies forward chasing the game!` : `${this.teams[side].short} drop deep to protect the lead.`);
        // and the shape follows: an extra forward when chasing, an extra defender when protecting a lead
        const cur = this.formationOf(side), n = this.players.filter(p => p.side === side).length;
        const opts = Object.keys(FORMATIONS).filter(f => FORMATIONS[f].length === n && f !== cur);
        const fwd = f => formationRoles(f).filter(r => r === 'ST' || r === 'W').length;
        if (opts.length && want !== 0) { const best = opts.sort((a, c) => (fwd(c) - fwd(a)) * want)[0]; if ((fwd(best) - fwd(cur)) * want > 0) this.setFormation(side, best); }
      }
    }
  }

  // the computer manager: tired or booked players come off from the hour mark
  aiSubs() {
    for (const side of [0, 1]) {
      if (side === this.human) continue;
      const hurt = this.players.find(p => p.side === side && p.injured && !this.subQueue.some(q => q.outId === p.p.id));
      if (hurt && this.subsUsed[side] < 5) {
        const opts = this.bench(side).filter(p => (p.role === 'GK') === hurt.gk && !this.subQueue.some(q => q.inId === p.id));
        const pick = opts.filter(p => ROLE_GROUP[p.role] === ROLE_GROUP[hurt.role]).sort((a, c) => overall(c) - overall(a))[0] || opts[0];
        if (pick) { this.requestSub(side, hurt.p.id, pick.id); continue; }
      }
      if (this.subsUsed[side] >= 3 || this.clock < 3600) continue;
      const due = Math.floor((this.clock - 3600) / 600) + 1;            // up to one per 10 minutes
      if (this.subsUsed[side] + this.subQueue.filter(q => q.side === side).length >= Math.min(3, due)) continue;
      const tired = this.players.filter(p => p.side === side && !p.gk && !this.subQueue.some(q => q.outId === p.p.id))
        .sort((a, c) => (a.stamina - a.yellow * 0.15) - (c.stamina - c.yellow * 0.15))[0];
      if (!tired || tired.stamina > 0.8) continue;
      const grp = ROLE_GROUP[tired.role];
      const opts = this.bench(side).filter(p => p.role !== 'GK' && !this.subQueue.some(q => q.inId === p.id));
      const pick = opts.filter(p => ROLE_GROUP[p.role] === grp).sort((a, c) => overall(c) - overall(a))[0] || opts[0];
      if (pick) this.requestSub(side, tired.p.id, pick.id);
    }
  }

  // ---------------------------------------------------------------- helpers
  say(...opts) { return opts[Math.floor(this.tr() * opts.length)]; }
  log(type, side, player, text, extra = {}) {
    if (type === 'save' && player && player.flags && player.flags.second_wind && (player.swN = (player.swN || 0) + 1) <= 4) player.s.save = Math.min(110, player.s.save + 2);
    this.events.push({ t: this.clock, min: Math.min(90, Math.floor(this.clock / 60)), type, team: side, player: player ? player.p.id : null, text, ...(this.so ? { so: true } : {}), ...extra });
  }
  // in a shootout both sides shoot at the right-hand goal
  // ends swap at half-time: 'east' = this side attacks +x right now
  east(side) { return (side === 0) !== !!this.swap; }
  dirOf(side) { return this.so ? 1 : this.east(side) ? 1 : -1; }
  goalX(side) { return this.so ? LEN : this.east(side) ? LEN : 0; }            // goal this side attacks
  ownGoalX(side) { return this.so ? LEN : this.east(side) ? 0 : LEN; }
  mates(pl) { return this.players.filter(o => o.side === pl.side && o !== pl); }
  opps(pl) { return this.players.filter(o => o.side !== pl.side); }
  keeper(side) { return this.players.find(o => o.side === side && o.gk); }
  nearestOpp(pl, x = pl.x, y = pl.y) {
    let best = null, bd = 1e9;
    for (const o of this.players) if (o.side !== pl.side) { const d = hyp(o.x - x, o.y - y); if (d < bd) { bd = d; best = o; } }
    return [best, bd];
  }
  unlocked(pl, cat) { return unlockedMoves(pl.p, cat); }
  anim(pl, name) {
    pl.rootAct = null;
    // a Domain tackle plays the aura lunge instead of the ordinary challenge
    if (pl.egoSteal === this.clock && ['poke', 'shoulder', 'slide_tackle', 'block'].includes(name)) name = pl.hunterT === this.clock ? 'hunter_lunge' : 'ego_steal';
    pl.act = name; pl.actT0 = this.rt; pl.actN++; pl.fromStartN = pl.fromStart ? pl.actN : -1; pl.fromStart = false; pl.actRate = pl.skillRate || 1; pl.skillRate = null;
    const RM = this.rootM && this.rootM[name];
    if (RM && !pl.lunge && !pl.diveFly) {
      // facing: where he is looking (face), else running, else toward the ball -- snapped to the art's 8 rows
      const v = pl.face && (pl.face[0] || pl.face[1]) ? pl.face : hyp(pl.vx, pl.vy) > 0.4 ? [pl.vx, pl.vy] : [this.ball.x - pl.x, this.ball.y - pl.y];
      const ang = Math.round(Math.atan2(v[1] * 12 / 16, v[0]) / (Math.PI / 4)) * (Math.PI / 4);
      const lead = pl.pendingKick ? pl.pendingKick.t : pl.actLead || 0;
      let f0 = 0, rate = pl.actRate || 1;
      if (lead && RM.cf) { const toC = RM.d.slice(0, RM.cf).reduce((x, y) => x + y, 0) / 1000; rate = Math.max(0.8, Math.min(1.35, toC / Math.max(0.05, lead))); }
      else if (RM.cf && pl.fromStartN !== pl.actN) f0 = Math.max(0, RM.cf - 2);
      pl.rootAct = { RM, f: f0, ft: 0, rate, c: Math.cos(ang), s: Math.sin(ang) };
    }
    const p = PLANT[name] ?? (this.actT && this.actT[name] ? [this.actT[name], 0.12] : null); if (p == null) return;
    const [t, k] = Array.isArray(p) ? p : [p, 0.1];
    if (t > (pl.plant || 0) || k < (pl.plantK ?? 1)) { pl.plant = Math.max(pl.plant || 0, t); pl.plantK = k; }
  }

  kickoffSpot(pl, side) {
    const kicker = this.players.filter(p => p.side === side && !p.gk).sort((a, b) => b.fy - a.fy || a.p.id - b.p.id)[0];
    if (pl === kicker) return [LEN / 2 - this.dirOf(side) * 0.6, WID / 2];
    const [x, y] = this.shape(pl, LEN / 2, WID / 2, false, true);
    const lim = pl.side === side ? 1 : CIRCLE_R + 0.5;                // the defending side stays outside the centre circle
    let px = this.east(pl.side) ? Math.min(x, LEN / 2 - lim) : Math.max(x, LEN / 2 + lim);
    return [px, y];
  }
  setKickoff(side, snap = true) {
    if (snap) for (const pl of this.players) {
      [pl.x, pl.y] = this.kickoffSpot(pl, side); pl.vx = pl.vy = 0; pl.cd = 0.4; pl.stun = 0;
    }
    const b = this.ball;
    Object.assign(b, { x: LEN / 2, y: WID / 2, z: 0, vx: 0, vy: 0, vz: 0, owner: null, shot: null, pass: null, dead: true });
    this.restart = { kind: 'kickoff', side, t: snap ? 0.8 : 1.6, taker: null };
  }

  // ---------------------------------------------------------------- team shape
  shape(pl, bx, by, attacking, kickoff = false) {
    const d = this.dirOf(pl.side);
    const rel = this.east(pl.side) ? bx : LEN - bx;          // ball distance from own goal
    let depth;
    if (pl.gk) {
      const gx = this.ownGoalX(pl.side), dist = hyp(bx - gx, by - WID / 2);
      // near his line while the ball is within shooting range (so a dive can reach either post); sweeping higher only when play is far away
      const k = dist < 35 ? 1.0 + dist * 0.035 : clamp(2.2 + (dist - 35) * 0.12, 2.2, 7);
      const ang = Math.atan2(by - WID / 2, (bx - gx) * d);
      return [gx + d * Math.cos(ang) * k, WID / 2 + Math.sin(ang) * k * 0.9];
    }
    const mt = this.ment ? this.ment[pl.side] : 0;
    if (kickoff) depth = (4 + pl.fy * 44) * SC;
    else if (attacking) depth = (8 + pl.fy * 72) * SC + (rel - LEN * 0.476) * 0.42 + mt * 4;
    else depth = (6 + pl.fy * 56) * SC + (rel - LEN * 0.476) * 0.5 + mt * 4;
    depth = clamp(depth, 3, LEN - 4);
    // use the width: attacking shapes stretch the pitch, defending shapes shift but don't collapse onto the ball
    // in possession the shape stretches the pitch (wide men on the touchline), out of it the block stays compact and shifts
    const width = attacking ? 1.38 : 0.72;
    let y = WID / 2 + (pl.fx - 0.5) * (WID - 4) * width + (by - WID / 2) * (attacking ? 0.08 : 0.24);
    return [this.ownGoalX(pl.side) + d * depth, clamp(y, attacking ? 2.5 : 3, attacking ? WID - 2.5 : WID - 3)];
  }

  // ---------------------------------------------------------------- ball physics
  stepBall(dt) {
    const b = this.ball;
    if (b.dead && !b.owner) {                              // out of play: let it roll to a stop off the pitch
      b.vz -= G * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.z = Math.max(0, b.z + b.vz * dt); if (b.z === 0) b.vz = 0;
      const k = Math.max(0, 1 - dt * 2.5); b.vx *= k; b.vy *= k;
      return;
    }
    if (b.owner && (b.owner.throwing || (b.owner.setTaker && b.owner.pendingKick))) {
      // a set piece being taken: in his hands over his head on the touchline, or still on the spot as he strikes it --
      // it stays in play until it leaves him
      const o = b.owner; if (o.throwing) { b.x = o.x; b.y = clamp(o.y, 0.05, WID - 0.05); } b.z = 0; b.vx = b.vy = b.vz = 0; b.spin = 0;
      if (!o.pendingKick) o.throwing = false;
      return;
    }
    if (b.owner && b.owner.setTaker && !b.owner.pendingKick) b.owner.setTaker = false;
    if (b.owner) {
      const o = b.owner, sp = hyp(o.vx, o.vy);
      const fx = sp > 0.3 ? o.vx / sp : this.dirOf(o.side), fy = sp > 0.3 ? o.vy / sp : 0;
      const lead = 0.55 + sp * 0.06;
      b.x += (o.x + fx * lead - b.x) * Math.min(1, dt * 14); b.y += (o.y + fy * lead - b.y) * Math.min(1, dt * 14);
      b.z = 0; b.vx = o.vx; b.vy = o.vy; b.vz = 0; b.spin = 0;
      if (!this.restart && (b.y < -0.1 || b.y > WID + 0.1 || b.x < -0.1 || b.x > LEN + 0.1)) { b.owner = null; this.checkBounds(); }
      return;
    }
    b.vz -= G * dt * (b.z > 0 || b.vz > 0 ? 1 : 0);
    // knuckleball: no spin, so the air makes it wobble and dip late
    if (b.knuckle && b.shot && !b.owner && b.z > 0.2) { const k = (this.clock - b.knuckle) * 7; b.vy += Math.sin(k) * 2.4 * dt; b.vz -= (Math.cos(k * 0.7) > 0.6 ? 2.5 : 0) * dt; } else if (b.knuckle && !b.shot) b.knuckle = 0;
    if (b.spin) {                                       // sidespin: Magnus curl perpendicular to the flight
      const sp = hyp(b.vx, b.vy);
      if (sp > 3) { b.vx += -b.vy / sp * b.spin * dt; b.vy += b.vx / sp * b.spin * dt; }
      b.spin *= Math.max(0, 1 - dt * (b.z > 0.05 ? 0.35 : 3));
      if (Math.abs(b.spin) < 0.05) b.spin = 0;
    }
    b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt;
    if (b.z <= 0) {
      b.z = 0;
      if (b.vz < -2) { b.vz = -b.vz * BOUNCE; b.vx *= 0.82; b.vy *= 0.82; }
      else {
        b.vz = 0;
        const s = hyp(b.vx, b.vy);
        if (s > 0) { const ns = Math.max(0, s - this.roll * dt); b.vx *= ns / s; b.vy *= ns / s; }
      }
    }
    const dr = 1 - DRAG * dt; b.vx *= dr; b.vy *= dr;
    this.checkBounds();
  }

  checkBounds() {
    const b = this.ball;
    if (this.restart || this.pendingGoal || b.dead) return;
    for (const side of [0, 1]) {
      const gx = this.goalX(side), d = this.dirOf(side);
      const crossed = gx === LEN ? b.x >= LEN : b.x <= 0;
      if (!crossed) continue;
      // posts / crossbar
      const dy = Math.abs(b.y - WID / 2);
      if (Math.abs(dy - GOAL_W / 2) < 0.18 && b.z < GOAL_H) { b.vx = -b.vx * 0.6; b.x = gx - d * 0.05; this.log('post', side, b.last, this.say('Off the post!', 'It cannons back off the post!', 'Woodwork! So close!')); return; }
      if (dy < GOAL_W / 2 && Math.abs(b.z - GOAL_H) < 0.15) { b.vz = -Math.abs(b.vz) * 0.5 - 1; b.vx = -b.vx * 0.5; b.x = gx - d * 0.05; this.log('bar', side, b.last, 'Off the crossbar!'); return; }
      if (dy < GOAL_W / 2 && b.z < GOAL_H) { this.goal(side); return; }
      if (b.owner) b.owner = null;
      if (this.so) { this.penResult(false); return; }
      // out over the goal line
      const lastAtt = b.last && b.last.side === side;
      if (lastAtt && b.shot && b.shot.by && Math.abs(b.y - WID / 2) < GOAL_W / 2 + 3) this.anim(b.shot.by, 'miss_hands');      // so close
      if (lastAtt) this.setRestart('goalkick', 1 - side, b.y);
      else { this.setRestart('corner', side, b.y); this.stats.corners[side]++; }
      return;
    }
    if (b.y < 0 || b.y > WID) {
      const side = b.last ? 1 - b.last.side : 0;
      this.setRestart('throw', side, clamp(b.x, 1, LEN - 1), b.y < 0 ? 0 : WID);
    }
  }

  goal(side) {
    if (this.so) { this.penResult(true); return; }
    const b = this.ball, scorer = b.shot ? b.shot.by : b.last;
    this.score[side]++;
    const own = scorer && scorer.side !== side;
    const assist = b.shot && b.shot.assist && b.shot.assist.side === side ? b.shot.assist : null;
    for (const p of this.players) if (p.side === side) this.gainSpirit(p, 8);
    if (b.shot && b.shot.ab && scorer && scorer.side === side) this.useAb(scorer, b.shot.ab, 3);     // special goals grow the move fastest
    this.scorers.push({ side, id: scorer && !own ? scorer.p.id : null, assist: assist ? assist.p.id : null, t: this.clock });
    const flair = own ? ' (own goal)' : scorer ? this.say('', ' — what a finish!', ' — clinical!', ' — the crowd erupts!', ' — unstoppable!') : '';
    this.log('goal', side, scorer, `GOAL! ${scorer ? scorer.p.name : 'Own goal'}${flair} — ${this.score[0]}-${this.score[1]}`,
      { score: [...this.score], assist: assist ? assist.p.id : null });
    this.pendingGoal = { side, t: 3.8, t0: 3.8, scorer };
    b.vx *= 0.15; b.vy *= 0.15; b.vz = Math.min(b.vz, 0); b.owner = null; b.shot = null; b.dead = true; b.inNet = side;
    if (scorer && !own && this.hlCooldown <= 0) this.highlight = { kind: 'celebrate', player: scorer };
  }

  setRestart(kind, side, x, y = null) {
    const b = this.ball;
    if (kind !== 'penalty') this.applySubs();
    b.owner = null; b.shot = null; b.pass = null; b.dead = true;
    let px, py;
    if (kind === 'throw') { px = x; py = y === 0 ? 0.15 : WID - 0.15; }
    else if (kind === 'freekick') { px = clamp(x, 1, LEN - 1); py = clamp(y, 1, WID - 1); }
    else if (kind === 'penalty') { px = this.goalX(side) - this.dirOf(side) * PEN_D; py = WID / 2; }
    else if (kind === 'goalkick') { px = this.ownGoalX(side) + this.dirOf(side) * SIX_D; py = WID / 2 + (x > WID / 2 ? 4 : -4); }
    else { px = this.goalX(side) - this.dirOf(side) * 0.4; py = x > WID / 2 ? WID - 0.4 : 0.4; }
    const outf = this.players.filter(p => p.side === side && !p.gk);
    let taker = (kind === 'goalkick' ? this.keeper(side) : outf.sort((a, c) => hyp(a.x - px, a.y - py) - hyp(c.x - px, c.y - py))[0]) || outf[0] || this.keeper(side);
    const gd = hyp(this.goalX(side) - px, WID / 2 - py);
    if (kind === 'penalty' || (kind === 'freekick' && gd < 24)) taker = outf.slice().sort((a, c) => c.s.shoot - a.s.shoot)[0] || taker;
    // defensive wall for free kicks in shooting range
    let wall = null;
    if (kind === 'freekick' && gd < 24) {
      const gx = this.goalX(side), n = gd < 17 ? 3 : 2;
      const ux = (gx - px) / gd, uy = (WID / 2 - py) / gd;
      wall = this.players.filter(p => p.side !== side && !p.gk).sort((a, c) => hyp(a.x - px, a.y - py) - hyp(c.x - px, c.y - py)).slice(0, n)
        .map((p, i) => ({ p, x: px + ux * CIRCLE_R - uy * (i - (n - 1) / 2) * 0.75, y: py + uy * CIRCLE_R + ux * (i - (n - 1) / 2) * 0.75 }));
    }
    this.restart = { kind, side, taker, spot: [px, py], t: { corner: 2.2, penalty: 3.2, freekick: wall ? 3 : 1.4 }[kind] || 1.4, wait: 0, wall, direct: kind === 'penalty' || (wall && this.r() < 0.75) };
    const names = { throw: 'Throw-in', goalkick: 'Goal kick', corner: 'Corner', freekick: 'Free kick', penalty: 'PENALTY' };
    this.log(kind, side, taker, kind === 'penalty' ? `PENALTY to ${this.teams[side].short}! ${taker.p.name} steps up.` : `${names[kind]} to ${this.teams[side].short}${wall ? ' — in shooting range' : ''}.`);
  }

  takerSpot(R) {
    const [px, py] = R.spot;
    if (R.kind === 'throw') return [px, py < 1 ? -0.35 : WID + 0.35];
    return [px - this.dirOf(R.side) * 0.55, py];
  }
  doRestart() {
    const R = this.restart, b = this.ball, tk = R.taker;
    if (R.kind === 'kickoff') {
      this.restart = null; b.dead = false; b.inNet = null;
      const k = this.players.filter(p => p.side === R.side && !p.gk).sort((a, c) => c.fy - a.fy || a.p.id - c.p.id)[0] || this.keeper(R.side);
      Object.assign(b, { x: LEN / 2, y: WID / 2, z: 0, vx: 0, vy: 0, vz: 0 });
      b.owner = k; b.last = k; k.cd = 0.3;
      return;
    }
    this.restart = null; b.dead = false;
    Object.assign(b, { x: R.spot[0], y: R.spot[1], z: 0, vx: 0, vy: 0, vz: 0 });
    tk.vx = tk.vy = 0;
    b.owner = tk; b.last = tk; tk.cd = 0; tk.setTaker = true;
    // the kick itself animates through its wind-up when he plays it; only the throw-in starts here
    if (R.kind === 'penalty' || (R.kind === 'freekick' && R.direct)) {
      if (R.wall) for (const w of R.wall) if (w.p) this.anim(w.p, 'wall_jump');
      if (R.kind === 'penalty' && !this.so) { this.anim(tk, 'pen_runup'); tk.pendingKick = { t: (this.actT && this.actT.pen_runup) || 0.9, t0: 0.9, fn: () => this.shoot(tk, 'penalty') }; tk.cd = 1.2; return; }   // the stutter, then the strike
      this.shoot(tk, R.kind);
      return;
    }
    if (R.kind === 'corner') {
      const targets = this.mates(tk).filter(m => !m.gk).sort((a, c) => hyp(a.x - this.goalX(tk.side), a.y - WID / 2) - hyp(c.x - this.goalX(tk.side), c.y - WID / 2));
      const t = targets.filter(m => m !== tk)[Math.floor(this.r() * Math.min(3, targets.length - 1))];
      if (t) this.kickTo(tk, t.x, t.y + (this.r() - 0.5) * 3, 'cross', t);
      else this.kickTo(tk, this.goalX(tk.side) - this.dirOf(tk.side) * PEN_D, WID / 2, 'cross', null);
      if (this.hlCooldown <= 0 && this.r() < 0.4) this.queueHighlight('pass', tk, 'whipped_cross');
    } else if (R.kind === 'freekick') {
      const t = this.mates(tk).filter(m => !m.gk && hyp(m.x - tk.x, m.y - tk.y) > 5).sort((a, c) => (a.x - c.x) * -this.dirOf(tk.side) + (this.r() - 0.5) * 12)[0];
      if (t) this.kickTo(tk, t.x, t.y, hyp(t.x - tk.x, t.y - tk.y) > 25 ? 'long' : 'ground', t);
      else b.owner = tk;
    } else if (R.kind === 'goalkick') {
      const t = this.mates(tk).filter(m => !m.gk).sort((a, c) => (c.fy - a.fy) + (this.r() - 0.5) * 0.6)[0];
      if (t) this.kickTo(tk, t.x, t.y, 'long', t); else b.owner = tk;
    } else if (R.kind === 'throw' && Math.abs(tk.x - this.goalX(tk.side)) < 26 && tk.s.speed + tk.s.defense > 140 && this.r() < 0.5) {
      // a long throw into the box: launched like a cross
      const box = this.mates(tk).filter(m => !m.gk && Math.abs(m.x - this.goalX(tk.side)) < BOX_D).sort(() => this.r() - 0.5)[0];
      const tx = this.goalX(tk.side) - this.dirOf(tk.side) * (6 + this.r() * 5), ty = WID / 2 + (this.r() - 0.5) * 8;
      this.anim(tk, 'long_throw'); tk.throwing = true; tk.pendingKick = { t: (this.contactT && this.contactT.long_throw) || 0.7, t0: 0.7, fn: () => this.kickNow(tk, box ? box.x : tx, box ? box.y : ty, 'cross', box || null) }; tk.cd = 1.0;
      this.log('throw', tk.side, tk, `${tk.p.name} launches a long throw into the box!`);
    } else {
      const ms = this.mates(tk).filter(m => m !== tk).sort((a, c) => (a.gk - c.gk) || hyp(a.x - tk.x, a.y - tk.y) - hyp(c.x - tk.x, c.y - tk.y));
      const t = ms[this.r() < 0.6 || ms.length < 2 ? 0 : 1];
      if (t) {
        // the ball leaves his hands on the art's release frame (showmen flip it in first)
        const flip = tk.s.dribble > 78 && this.r() < 0.25, an = flip ? 'flip_throw' : 'throw', ct = (this.contactT && this.contactT[an]) || (flip ? 0.75 : 0.5);
        tk.pendingKick = { t: ct, t0: ct, fn: () => this.kickNow(tk, t.x, t.y, 'throw', t) }; tk.cd = ct + 0.2; tk.throwing = true;
        this.anim(tk, an);
      }
      else { b.owner = tk; tk.x = clamp(tk.x, 0.5, LEN - 0.5); tk.y = clamp(tk.y, 0.5, WID - 0.5); }   // nobody to throw to: he takes it himself
    }
  }

  // ---------------------------------------------------------------- kicking
  // wind-up: the ball stays at the kicker's feet until the strike, so the full kick plays out (and can be blocked)
  windup(pl, secs, anim, fn) {
    const b = this.ball;
    if (this.noWindup || b.owner !== pl || b.z > 0.4 || !secs) return fn();
    pl.pendingKick = { t: secs, t0: secs, fn }; pl.cd = secs + 0.1; pl.plant = Math.max(pl.plant || 0, (this.actT && this.actT[anim]) || secs + 0.35); pl.plantK = 0.04;
    if (anim) { this.anim(pl, anim); pl.preAnim = true; }
  }
  kickAnimName(pl, kind, tx, ty, abx) {
    const d = hyp(tx - this.ball.x, ty - this.ball.y);
    if (pl.clearNext) { pl.clearNext = false; return 'clear'; }
    if (kind === 'cross' && pl.s.dribble > 80 && this.r() < 0.25) return 'rabona';
    if (kind === 'cross' && pl.s.pass > 76 && this.r() < 0.2) return 'trivela_pass';
    if (!pl.gk && (kind === 'ground' || kind == null || kind === 'through') && d < 20) {
      const r = this.r(), fwd = (tx - pl.x) * this.dirOf(pl.side);
      if (fwd < -2 && d < 9 && pl.s.dribble > 70 && r < 0.18) return 'backheel';                 // flicked back behind him
      if (pl.s.pass > 80 && r < 0.1) return 'no_look';                                           // looks one way, plays the other
      if (pl.s.pass > 74 && Math.abs(ty - pl.y) > 6 && r < 0.12) return 'trivela_pass';          // outside of the boot
    }
    return kind === 'cross' ? 'cross' : kind === 'long' ? (pl.gk ? (this.restart ? 'goal_kick' : this.r() < 0.4 ? 'gk_volley' : 'punt') : 'lofted') : abx && abx.ab.fx.through ? 'through' : d > 22 ? 'lofted' : 'pass';
  }
  // every shot winds up in the art's own time; the kicker faces the goal through it
  shotWindup(pl, fn) {
    const b = this.ball; if (b.owner !== pl) return fn();
    const gd = hyp(this.goalX(pl.side) - pl.x, WID / 2 - pl.y), an = b.z > 0.45 ? null : this.shotStyle(pl, gd);
    pl.kickAim = [this.goalX(pl.side), WID / 2];
    pl.shotStyle = an;
    if (an && b.owner === pl) { pl.vx *= 0.5; pl.vy *= 0.5; }   // he sets himself for the strike
    this.windup(pl, an ? ((this.contactT && this.contactT[an]) || ({ toe_poke: 0.22, curler: 0.38, trivela: 0.4, knuckle: 0.45 }[an]) || (gd < 12 ? 0.36 : 0.53)) : 0, an, fn);
  }
  // which strike the art shows (and how the ball flies): the shooter's tools decide
  shotStyle(pl, gd) {
    const st = pl.s, r = this.r(), [, od] = this.nearestOpp(pl);
    const ang = Math.abs(Math.atan2(WID / 2 - pl.y, Math.abs(this.goalX(pl.side) - pl.x)));
    if (gd < 9 && od < 1.6 && r < 0.45) return 'toe_poke';                                     // no time: toe it
    if (gd > 20 && st.shoot >= 78 && r < 0.3) return 'knuckle';                                // dipping, wobbling missile
    if (ang > 0.5 && st.dribble >= 75 && r < 0.25) return 'trivela';                           // outside of the boot from the angle
    if (gd < 22 && (st.dribble + st.shoot) / 2 >= 72 && r < 0.4) return 'curler';              // bend it round the keeper
    return gd < 12 ? 'shot_placed' : 'shot_power';
  }
  kickTo(pl, tx, ty, kind, target = null, abx = null) {
    pl.kickAim = [tx, ty];
    if (kind === 'throw' || pl.pendingKick) return this.kickNow(pl, tx, ty, kind, target, abx);
    const an = this.kickAnimName(pl, kind, tx, ty, abx);
    const secs = (this.contactT && this.contactT[an]) || { gk_volley: 0.35, backheel: 0.3, no_look: 0.3, trivela_pass: 0.3, rabona: 0.45, pass: 0.34, through: 0.25, lofted: 0.47, cross: 0.46, goal_kick: 0.47, punt: 0.45, clear: 0.45 }[an] || 0.3;
    const plantPass = this.ball.owner === pl && secs && !this.noWindup;
    if (plantPass) { pl.vx *= 0.55; pl.vy *= 0.55; }   // he plants his standing foot to pass
    this.windup(pl, secs, an, () => this.kickNow(pl, tx, ty, kind, target, abx));
    if (plantPass && pl.pendingKick) pl.plantK = 0.03;   // ...and stops on it
  }
  kickNow(pl, tx, ty, kind, target = null, abx = null) {
    const b = this.ball, st = pl.s, fx = abx ? abx.ab.fx : {};
    pl.throwing = false; pl.setTaker = false;
    if (b.owner && b.owner !== pl) return;                       // dispossessed during the wind-up
    const pass = (st.pass || st.coaching || 60) / 100;
    // lead a moving team-mate: play it where he will be, not where he is
    if (target && (kind === 'ground' || kind === 'long') && hyp(target.vx, target.vy) > 1) {
      const d0 = hyp(tx - b.x, ty - b.y), T = kind === 'long' ? 0.7 + d0 / 26 : d0 / 13;
      tx = clamp(tx + target.vx * T * 0.85, 1, LEN - 1); ty = clamp(ty + target.vy * T * 0.85, 1.5, WID - 1.5);
    }
    const dx = tx - b.x, dy = ty - b.y, d = Math.max(0.5, hyp(dx, dy));
    const err = (1 - pass) * (kind === 'long' || kind === 'cross' ? 0.13 : 0.07) * this.r.norm(0, 1) * (fx.acc || 1) * (this.passErr || 1);
    let spin = 0;
    if ((kind === 'cross' || kind === 'long') && d > 14) spin = (this.r() < 0.5 ? -1 : 1) * (1.2 + pass * 2.2);
    let ang = Math.atan2(dy, dx) + err;
    let speed, vz = 0;
    if (kind === 'ground' || kind === 'throw') {
      speed = Math.sqrt(2 * this.roll * d) + (kind === 'throw' ? 2.2 : 3.6 + pass * 2.2);          // crisp: arrives at ~5-6 m/s
      if (kind === 'throw') { const T = 0.55 + d / 30; speed = d / T; vz = (G * T * T / 2 - 1.75) / T; }   // released overhead at 1.75 m
    } else {
      const T = 0.7 + d / 26;
      speed = d / T * 0.92; vz = G * T / 2;
    }
    if (fx.pace) speed *= fx.pace;
    if (fx.curve && !spin && d > 10) spin = (this.r() < 0.5 ? -1 : 1) * 1.8 * fx.curve;
    if (spin) { const T = d / speed; ang -= Math.atan2(0.5 * spin * T * T * 0.8, d); }
    b.owner = null; b.vx = Math.cos(ang) * speed; b.vy = Math.sin(ang) * speed; b.vz = vz; b.z = kind === 'throw' ? 1.75 : 0.05; b.spin = spin;
    b.last = pl; b.lastSide = pl.side; b.shot = null; b.pass = { by: pl, to: target, t: this.clock, offside: null };   // 8v8: no offside
    if (kind === 'through' || kind === 'long') this.keeperCommit(1 - pl.side, tx, ty, target);
    if (kind === 'ground' && !pl.gk && target && (target.x - pl.x) * this.dirOf(pl.side) > -6 && this.r() < 0.55 + (st.offense || 60) / 400) {
      const dd = this.dirOf(pl.side), lat = Math.sign(pl.y - target.y) || (pl.y < WID / 2 ? 1 : -1);
      pl.moveOn = { until: this.clock + 26, tx: clamp(target.x + dd * 9, 3, LEN - 3), ty: clamp(pl.y + lat * 3, 3, WID - 3) };   // go past the receiver for the return
    }
    if (abx) { b.pass.untouchable = !!fx.untouchable || abx.result === 'break'; b.pass.lockBy = abx.result === 'lock' ? abx.by : null; }
    pl.cd = 0.5;
    if (!pl.preAnim) { pl.plant = Math.max(pl.plant || 0, kind === 'throw' ? 0.6 : 0.45); pl.plantK = Math.min(pl.plantK ?? 1, 0.18); }
    if (kind !== 'throw' && !pl.preAnim) this.anim(pl, kind === 'cross' ? 'cross' : kind === 'long' ? (pl.gk ? 'goal_kick' : 'lofted') : abx && abx.ab.fx.through ? 'through' : d > 22 ? 'lofted' : 'pass');
    pl.preAnim = false;
    this.stats.passes[pl.side]++;
  }

  shoot(pl, setPiece = null) {
    // pick the special move first: with a viewer attached, the cut-in plays before the ball leaves the boot
    const s0 = pl.s.shoot / 100;
    const moves = this.unlocked(pl, 'shots').filter(m => !['header_power', 'diving_header', 'fake_shot', 'fake_volley'].includes(m));
    const move = setPiece ? null : moves.length && this.r() < 0.35 + s0 * 0.4 ? moves[moves.length - 1 - Math.floor(this.r() * Math.min(3, moves.length))] : null;
    // abilities: the shooter's, against the keeper's or a blocking defender's
    const sAb = setPiece === 'penalty' ? null : this.ready(pl, 'shot');
    if (sAb && this.r() < (sAb.tier === 'B' ? 0.4 : 0.7)) {
      const gk = this.keeper(1 - pl.side);
      const blocker = this.opps(pl).filter(o => !o.gk && hyp(o.x - pl.x, o.y - pl.y) < 3 && (o.x - pl.x) * this.dirOf(pl.side) > 0)[0];
      const kAb = gk && this.ready(gk, 'keeper'), bAb = blocker && this.ready(blocker, 'defend');
      const def = kAb && this.r() < 0.5 ? gk : bAb && this.r() < 0.4 ? blocker : null, dAb = def === gk ? kAb : def ? bAb : null;
      if (def) {
        const result = this.clash(pl, sAb, def, dAb);
        this.fireClash(pl, sAb, def, dAb, result, () => this.shotWindup(pl, () => this.launchShot(pl, setPiece, null, { ab: sAb, result, by: def })));
        return;
      }
      this.spend(pl, sAb);
      this.fire(pl, sAb, () => this.shotWindup(pl, () => this.launchShot(pl, setPiece, null, { ab: sAb })));
      return;
    }
    const cutMove = setPiece ? (this.hlCooldown <= 60 ? 'set_piece_kick' : null) : null;
    if (cutMove && this.deferCuts) {
      this.highlight = { kind: 'shot', player: pl, move: cutMove, pending: () => this.shotWindup(pl, () => this.launchShot(pl, setPiece, move)) };
      this.hlCooldown = 300; pl.cd = 9;
      return;
    }
    if (cutMove) this.queueHighlight('shot', pl, cutMove);
    {
      const gd = hyp(this.goalX(pl.side) - pl.x, WID / 2 - pl.y), placed = gd < 12, an = this.ball.z > 0.45 ? null : placed ? 'shot_placed' : 'shot_power';
      pl.kickAim = [this.goalX(pl.side), WID / 2];
      this.windup(pl, an ? ((this.contactT && this.contactT[an]) || (placed ? 0.36 : 0.53)) : 0, an, () => this.launchShot(pl, setPiece, move));
    }
  }
  launchShot(pl, setPiece, move, abx = null) {
    pl.plant = Math.max(pl.plant || 0, 0.5); pl.plantK = Math.min(pl.plantK ?? 1, 0.15);
    const b = this.ball, st = pl.s;
    if (b.owner && b.owner !== pl) return;                      // lost it during the wind-up
    const fx = abx ? abx.ab.fx : {};
    // locked down by a defender: the shot is smothered at source
    if (abx && abx.result === 'lock' && abx.by && !abx.by.gk) {
      const def = abx.by, ang = Math.atan2(pl.y - def.y, pl.x - def.x) + this.r.norm(0, 0.9);
      b.owner = null; b.vx = Math.cos(ang) * 6; b.vy = Math.sin(ang) * 6; b.vz = 1.5; b.last = def; b.shot = null;
      this.anim(def, def.gk ? 'star_block' : hyp(def.x - b.x, def.y - b.y) > 0.8 ? 'slide_block' : 'block'); this.anim(pl, 'shot_power'); this.stats.shots[pl.side]++;
      this.log('block', def.side, def, `Blocked! ${def.p.name} throws himself in the way.`);
      return;
    }
    const gx = this.goalX(pl.side), d = hyp(gx - b.x, WID / 2 - b.y);
    const s = st.shoot / 100;
    const UA = pl.userAim; pl.userAim = null;                    // your shot: your corner, your power
    const side = UA ? (UA.y < 0 ? -1 : 1) : this.r() < 0.5 ? -1 : 1;
    const ty = UA ? WID / 2 + clamp(UA.y, -1, 1) * (GOAL_W / 2 - 0.35) * 0.82 : WID / 2 + side * (GOAL_W / 2 - 0.45 - this.r() * 1.4);
    const style = pl.shotStyle; pl.shotStyle = null;
    const tz = UA ? 0.15 + UA.p * 1.5 + Math.max(0, UA.p - 0.9) * 22 + this.r() * 0.3 : style === 'curler' ? 0.9 + this.r() * 1.2 : style === 'knuckle' ? 0.6 + this.r() * 1.4 : style === 'toe_poke' ? 0.2 + this.r() * 0.5 : 0.25 + this.r() * (1.6 + s * 0.4);
    const speed = (19 + s * 13 + this.r() * 3) * (fx.pace || 1) * (UA ? (0.62 + UA.p * 0.5) * (UA.rocket || 1) : 1) * ({ knuckle: 1.12, toe_poke: 0.85, curler: 0.92, trivela: 1.02 }[style] || 1);
    if (style === 'knuckle') b.knuckle = this.clock;
    const err = (UA ? (0.75 + UA.p * 0.5) * (UA.acc || 1) : 1) * (setPiece === 'penalty' ? 0.35 : setPiece ? 0.8 : 1) * (fx.acc || 1) * (this.passErr || 1) * (1 + (this.smallK || 0) * 0.09) * ((1 - s) * 0.18 + 0.037) * this.r.norm(0, 1) + (d > 18 ? 0.035 * (fx.acc ? Math.min(1, fx.acc * 1.5) : 1) * this.r.norm(0, 1) : 0);
    // sidespin: curl from outside the target line back in (finesse), stronger for curl specialists
    const curl = UA && UA.curl != null ? UA.curl * this.dirOf(pl.side) * (2 + s * 3) : setPiece === 'penalty' || style === 'knuckle' || style === 'toe_poke' ? 0 : (fx.curve || style === 'curler' || style === 'trivela' ? 1 : this.r() < 0.45 ? 1 : 0) * (side > 0 ? 1 : -1) * (style === 'trivela' ? -1 : 1) * this.dirOf(pl.side) * (1.5 + s * 3) * (fx.curve || (style === 'curler' ? 1.3 : 1));
    let ang = Math.atan2(ty - b.y, gx - b.x) + err;
    const T = d / speed;
    if (curl) ang -= Math.atan2(0.5 * curl * T * T * 0.8, d);
    const vz = (tz + 0.5 * G * T * T) / T + this.r.norm(0, 0.6) * (1 - s);
    b.owner = null; b.vx = Math.cos(ang) * speed; b.vy = Math.sin(ang) * speed; b.vz = vz; b.z = 0.1; b.spin = curl;
    b.last = pl; b.shot = { by: pl, assist: b.pass && b.pass.by !== pl && this.clock - b.pass.t < 9 ? b.pass.by : null, t: this.clock, saved: false, ab: abx ? abx.ab : null };
    b.pass = null;
    if (setPiece === 'penalty') b.shot.pen = true;
    if (abx && abx.ab.sss) b.shot.sss = true;
    if (abx) { b.shot.abKeeper = fx.keeper || 1; b.shot.result = abx.result || null; b.shot.clashBy = abx.by || null; }
    pl.cd = 0.6;
    if (!pl.preAnim && style) this.anim(pl, style);
    else if (!pl.preAnim) this.anim(pl, b.z > 0.45 ? (b.z > 0.7 && b.z < 1.3 && this.r() < 0.5 ? 'flying_volley' : 'volley') : (fx.acc && fx.acc < 0.7) || fx.curve || d < 12 ? 'shot_placed' : 'shot_power');
    pl.preAnim = false;
    this.stats.shots[pl.side]++;
    this.log('shot', pl.side, pl, setPiece === 'penalty' ? `${pl.p.name} takes the penalty...` : setPiece ? `${pl.p.name} goes for goal from the free kick!` : `${pl.p.name} shoots${move ? ' — ' + (move === 'panenka' ? 'Cheeky Chip' : prettyMove(move)) + '!' : '!'}`, { move });

  }

  // ---------------------------------------------------------------- abilities
  // a ready ability of this category (enough spirit, not used in the last ~40 match seconds)
  ready(pl, cat) {
    if (!pl || !pl.ab) return null;
    const a = pl.ab.find(x => x.cat === cat);
    if (!a) return null;
    if (pl.zone) return this.clock - pl.abT < 20 ? null : a;                 // in the Zone: free, and twice as often
    if (pl.spirit < TIERS[a.tier].cost || this.clock - pl.abT < 40) return null;
    return a;
  }
  spend(pl, a) { if (!pl.zone) pl.spirit -= TIERS[a.tier].cost; pl.abT = this.clock; }

  // a ball played in behind toward his box: if the keeper can be there first he comes for it (and slides it clear outside the box)
  keeperCommit(side, tx, ty, target) {
    const gk = this.keeper(side); if (!gk || gk.stun > 0) return;
    const og = this.ownGoalX(side), depth = (tx - og) * this.dirOf(side);
    const reachOut = BOX_D + (gk.p.build === 'gk_sweeper' || (gk.s.position || 0) >= 78 ? 14 : 8);
    if (depth > reachOut || depth < 2) return;
    const tg = hyp(gk.x - tx, gk.y - ty) / ((gk.vmax || 6) * 1.05);
    const ta = target ? hyp(target.x - tx, target.y - ty) / (target.vmax || 7) : 9;
    const brave = gk.p.build === 'gk_sweeper' ? 1.6 : 1.2 + ((gk.s.position || 60) - 60) / 100;
    if (gk.ego === 'sweep' && this.egoReady(gk) && this.egoMoment(gk) && tg < ta * 3) { this.startEgo(gk, 'sweep'); gk.boost = { k: 1.45, t: 3 }; gk.commit = { x: tx, y: ty, until: this.clock + 30 }; this.flagCut(gk, false); return; }
    if (tg < ta * brave) gk.commit = { x: tx, y: ty, until: this.clock + 30 };
  }

  // ---------------------------------------------------------------- Ego moments and SSS skills
  egoMoment(pl) {
    const me = this.score[pl.side], them = this.score[1 - pl.side];
    return me < them || (me === them && this.clock > 3600) || this.knockout || this.rival || !!pl.zone || (pl.ace && this.clock > 2700);
  }
  egoReady(pl) { return !!pl.ego && !pl.egoDone && this.egoCount[pl.side] < 2 && this.clock > 600 && pl.stun <= 0; }
  sssReady(pl) { return !!pl.sss && pl.sssHalf !== this.half && this.clock > 300 && pl.stun <= 0; }
  startEgo(pl, kind, sss = false) {
    if (sss) pl.sssHalf = this.half; else { pl.egoDone = true; this.egoCount[pl.side]++; }
    pl.spirit = 100; pl.egoT = this.clock; pl.egoSSS = !!sss;
    // the awakening itself, without stopping him: an upper-body snap on the run (keepers and set players snap in place)
    if (!pl.gk && hyp(pl.vx, pl.vy) > 2.5 && !pl.pendingKick) this.anim(pl, 'awaken_run');
    // everyone nearby who isn't involved stops and stares
    for (const o of this.players) {
      if (o === pl || o.gk || this.ball.owner === o || o.stun > 0 || o.pendingKick || o.plant > 0) continue;
      const dd = hyp(o.x - pl.x, o.y - pl.y), bd = hyp(o.x - this.ball.x, o.y - this.ball.y);
      if (dd > 4 && dd < (sss ? 22 : 15) && bd > 7 && this.r() < (sss ? 0.6 : 0.35)) { o.aweAt = { x: pl.x, y: pl.y }; o.vx *= 0.3; o.vy *= 0.3; this.anim(o, 'awe'); }
    }
    const D = sss ? SSS[pl.sss] : EGO[kind];
    this.log(sss ? 'sss' : 'ego', pl.side, pl, sss ? `${pl.p.name} — ${D.short}!` : kind === 'metavision' ? `${pl.p.name} sees everything. METAVISION!` : this.say(`${pl.p.name}'s EGO awakens!`, `Something snaps inside ${pl.p.name}... EGO!`, `${pl.p.name} decides this is HIS moment!`), { kind, sss: sss ? pl.sss : null, name: D.name });
  }
  // a cut-in for an Ego/SSS moment; the action (shot, pass, run) plays once the cut-in is over
  egoCut(pl, sss, action) {
    const h = { kind: sss ? 'sss' : 'ego', player: pl, ego: pl.ego, sss: sss ? pl.sss : null };
    if (this.deferCuts && !this.highlight && (sss || this.hlCooldown <= 240)) { this.highlight = { ...h, pending: action }; this.hlCooldown = Math.max(this.hlCooldown, 260); pl.cd = 9; return; }
    action();
  }
  flagCut(pl, sss) { if (!this.highlight && (sss || this.hlCooldown <= 240)) { this.highlight = { kind: sss ? 'sss' : 'ego', player: pl, ego: pl.ego, sss: sss ? pl.sss : null }; this.hlCooldown = Math.max(this.hlCooldown, 260); } }
  egoAb(kind, sss) {
    const T = {
      long: { type: 'power', fx: { pace: 1.35, acc: 0.4, keeper: 0.5 } }, gauntlet: { type: 'tech', fx: { pace: 1.15, acc: 0.4, keeper: 0.6 } },
      meta_shot: { type: 'read', fx: { acc: 0.35, keeper: 0.6, curve: 1.4 } }, switch: { type: 'read', fx: { acc: 0.3, pace: 1.3, untouchable: 1 } },
      field_shot: { type: 'power', fx: { pace: 1.8, acc: 0.2, keeper: 0.3 } }, phantom: { type: 'tech', fx: { acc: 0.25, keeper: 0.45, pace: 1.2 } },
      zero_pass: { type: 'read', fx: { acc: 0.05, pace: 1.35, untouchable: 1 } }, metavision: { type: 'read', fx: { acc: 0.2, keeper: 0.45, curve: 1.6, untouchable: 1 } },
    }[kind] || { type: 'power', fx: {} };
    return { id: (sss ? 'sss_' : 'ego_') + kind, name: (sss ? SSS[kind] : EGO[kind] || {}).name || kind, tier: 'S', cat: 'ego', sss: !!sss, ...T };
  }
  egoShoot(pl, ab) {
    if (this.ball.owner !== pl) return;
    pl.kickAim = [this.goalX(pl.side), WID / 2];
    // the big strikes have their own wind-up art (contact timing published by the renderer)
    const an = ab.id === 'sss_field_shot' ? 'sss_shot' : ab.id === 'ego_long' || ab.id === 'ego_gauntlet' ? 'ego_long' : null;
    if (an && this.ball.z < 0.45) { pl.preAnim = true; return this.windup(pl, (this.contactT && this.contactT[an]) || (an === 'sss_shot' ? 0.95 : 0.7), an, () => this.launchShot(pl, null, null, { ab })); }
    this.shotWindup(pl, () => this.launchShot(pl, null, null, { ab }));
  }
  egoPass(pl, to, ab, lead = 3) {
    if (this.ball.owner !== pl || !to) return;
    const d = this.dirOf(pl.side), gx = this.goalX(pl.side);
    // the receiver is sent running onto it, into the space in behind
    if (!to.egoRun) {
      const rx = clamp(to.x + d * lead * 2, 3, LEN - 3), x = d > 0 ? Math.min(rx, gx - 8) : Math.max(rx, gx + 8);
      to.egoRun = { x, y: clamp(to.y + (WID / 2 - to.y) * 0.25, 5, WID - 5), until: this.clock + 30 }; to.boost = { k: 1.2, t: 2.5 };
    }
    const tx = to.egoRun.x, ty = to.egoRun.y;
    const far = hyp(tx - pl.x, ty - pl.y);
    if (far > 20 && !pl.pendingKick) { pl.kickAim = [tx, ty]; return this.windup(pl, (this.contactT && this.contactT.ego_switch) || 0.55, 'ego_switch', () => this.kickNow(pl, tx, ty, 'long', to, { ab })); }
    this.kickTo(pl, tx, ty, far > 24 ? 'long' : 'through', to, { ab });
  }
  egoCarrier(pl, gd, gx, d) {
    if (this.restart || this.ball.owner !== pl) return false;
    // a pass someone's Flash Step / Burst asked for
    const fp = pl.forcePass;
    if (fp) {
      pl.forcePass = null;
      if (this.clock < fp.until && fp.to.side === pl.side) {
        const chain = this.sssReady(pl) && pl.sss === 'zero_pass';
        const ab = chain ? this.egoAb('zero_pass', true) : fp.ab || { id: 'ego_feed', name: 'Feed', tier: 'A', cat: 'ego', type: 'read', fx: { acc: 0.5, pace: 1.15 } };
        if (chain) { this.startEgo(pl, 'zero_pass', true); this.log('sss_chain', pl.side, pl, `CHAIN! ${pl.p.name} finds ${fp.to.p.name} with a Zero-Error Pass!`, { to: fp.to.p.id }); return this.egoCut(pl, true, () => this.egoPass(pl, fp.to, ab)), true; }
        this.egoPass(pl, fp.to, ab); return true;
      }
    }
    // a gauntlet run in progress: keep driving at goal, then finish it
    const run = pl.egoRun;
    if (run && run.carry) {
      if (this.clock > run.until) pl.egoRun = null;
      else if (gd < (run.sss ? 24 : 20)) { pl.egoRun = null; this.egoShoot(pl, run.ab); return true; }
      else { pl.dribble = [d, clamp((WID / 2 - pl.y) / 14, -0.6, 0.6)]; pl.cd = 0.22; return true; }
    }
    const ang = Math.abs(Math.atan2(WID / 2 - pl.y, (gx - pl.x) * d)), inHalf = gd < LEN / 2 + 4;
    const ahead = this.opps(pl).filter(o => !o.gk && (o.x - pl.x) * d > 0 && hyp(o.x - pl.x, o.y - pl.y) < 16).length;
    const mates = this.mates(pl).filter(m => !m.gk && m !== pl);
    // ---- SSS (once a half)
    if (this.sssReady(pl) && this.r() < 0.22) {
      const k = pl.sss;
      if (k === 'flash_step' && gd > 24 && ahead >= 1) {
        // Flash Step with the ball: gone, and reappears 12 m on with it at his feet
        const step = Math.min(13, gd - 14), nx = clamp(pl.x + d * step, 2, LEN - 2), ny = clamp(pl.y + (WID / 2 - pl.y) * 0.25, 4, WID - 4);
        this.startEgo(pl, k, true); pl.flashFrom = { x: pl.x, y: pl.y, t: this.clock };
        this.flagCut(pl, true);
        pl.x = nx; pl.y = ny; pl.stx = nx; pl.sty = ny; pl.vx = d * 3; pl.vy = 0; this.ball.x = nx + d * 0.5; this.ball.y = ny; this.ball.vx = pl.vx; this.ball.vy = 0;
        this.anim(pl, 'flash_ball'); pl.boost = { k: 1.25, t: 2 }; pl.dribble = [d, 0]; pl.cd = 0.5; return true;
      }
      if (k === 'field_shot' && inHalf && gd > 22 && ang < 0.8) { this.startEgo(pl, k, true); this.egoCut(pl, true, () => this.egoShoot(pl, this.egoAb(k, true))); return true; }
      if (k === 'phantom' && gd < 62 && ahead >= 2) {
        this.startEgo(pl, k, true);
        pl.gauntlet = { left: 11, until: this.clock + 120, beaten: 0, ego: true, sss: true }; pl.gauntT = this.clock + 360;
        pl.egoRun = { carry: true, until: this.clock + 120, sss: true, ab: this.egoAb(k, true) }; pl.boost = { k: 1.3, t: 6 };
        this.flagCut(pl, true); pl.dribble = [d, 0]; pl.cd = 0.2; return true;
      }
      if (k === 'zero_pass' || k === 'metavision') {
        const best = mates.filter(m => (m.x - pl.x) * d > 4).sort((a, c) => hyp(gx - a.x, WID / 2 - a.y) - hyp(gx - c.x, WID / 2 - c.y))[0];
        if (k === 'metavision') {
          this.startEgo(pl, k, true); this.metaRuns(pl, true); this.anim(pl, 'metavision');
          if (gd < 28 && ang < 0.9 && this.r() < 0.45) { this.egoCut(pl, true, () => this.egoShoot(pl, this.egoAb('metavision', true))); return true; }
          const to = mates.filter(m => m.egoRun).sort((a, c) => hyp(gx - a.egoRun.x, WID / 2 - a.egoRun.y) - hyp(gx - c.egoRun.x, WID / 2 - c.egoRun.y))[0] || best;
          if (to) { this.egoCut(pl, true, () => this.egoPass(pl, to, this.egoAb('metavision', true))); return true; }
        } else if (best && hyp(best.x - pl.x, best.y - pl.y) > 14) { this.startEgo(pl, k, true); this.egoCut(pl, true, () => this.egoPass(pl, best, this.egoAb('zero_pass', true), 4)); return true; }
      }
    }
    // ---- an awakening already running: finish what it started
    if (pl.predUntil > this.clock && gd < 17) { pl.predUntil = 0; this.anim(pl, 'predator_snap'); this.egoShoot(pl, { id: 'ego_predator', name: EGO.predator.name, tier: 'S', cat: 'ego', type: 'speed', fx: { acc: 0.3, keeper: 0.5, pace: 1.1 } }); return true; }
    if (pl.engineUntil > this.clock && gd < 30 && ang < 0.8) { pl.engineUntil = 0; this.egoShoot(pl, this.egoAb('long')); return true; }
    if (pl.overlapUntil > this.clock && gd < 30 && Math.abs(pl.y - WID / 2) > WID * 0.22) {
      pl.overlapUntil = 0;
      const to = mates.filter(m => Math.abs(m.x - gx) < BOX_D && Math.abs(m.y - WID / 2) < BOX_HW).sort((a, c) => this.nearestOpp(c)[1] - this.nearestOpp(a)[1])[0];
      if (to) { this.anim(pl, 'overlap_whip'); this.kickTo(pl, to.x + d * 1.5, to.y, 'cross', to, { ab: { id: 'ego_overlap', name: EGO.overlap.name, tier: 'S', cat: 'ego', type: 'speed', fx: { acc: 0.25, pace: 1.15 } } }); return true; }
    }
    // ---- Ego (once a match, big moments)
    if (!this.egoReady(pl) || !this.egoMoment(pl) || this.r() > 0.12) return false;
    const k = pl.ego;
    if (k === 'tiki') {
      const near = mates.filter(m => hyp(m.x - pl.x, m.y - pl.y) < 10 && this.nearestOpp(m)[1] > 2.5).sort((a, c) => (c.x - a.x) * d)[0];
      if (near && this.nearestOpp(pl)[1] < 4) {
        this.startEgo(pl, k); this.anim(pl, 'tiki_one_two');
        const rx = clamp(pl.x + d * 10, 3, LEN - 3), ry = clamp(pl.y + (WID / 2 - pl.y) * 0.3, 4, WID - 4);
        pl.egoRun = { x: rx, y: ry, until: this.clock + 25 }; pl.boost = { k: 1.3, t: 2.5 };
        near.forcePass = { to: pl, until: this.clock + 20, ab: { id: 'ego_tiki', name: EGO.tiki.name, tier: 'S', cat: 'ego', type: 'tech', fx: { acc: 0.2, pace: 1.2, untouchable: 1 } } };
        this.flagCut(pl, false);
        this.kickTo(pl, near.x, near.y, 'ground', near, { ab: { id: 'ego_tiki', name: EGO.tiki.name, tier: 'S', cat: 'ego', type: 'tech', fx: { acc: 0.2, pace: 1.2, untouchable: 1 } } });
        return true;
      }
    }
    if (k === 'engine' && gd < 60) {
      this.startEgo(pl, k); pl.stamina = 1; pl.boost = { k: 1.32, t: 6 }; pl.soloUntil = this.clock + 60; pl.engineUntil = this.clock + 70;
      this.flagCut(pl, false); pl.dribble = [d, 0]; pl.cd = 0.25; return true;
    }
    if (k === 'gauntlet' && ahead >= 2 && gd < 60) {
      this.startEgo(pl, k);
      pl.gauntlet = { left: 5, until: this.clock + 90, beaten: 0, ego: true }; pl.gauntT = this.clock + 360;
      pl.egoRun = { carry: true, until: this.clock + 90, ab: this.egoAb('gauntlet') }; pl.boost = { k: 1.22, t: 4 };
      this.flagCut(pl, false); this.anim(pl, 'ego_cut'); pl.dribble = [d, 0]; pl.cd = 0.2; return true;
    }
    if (k === 'long' && gd > 21 && gd < 36 + this.bigK * 2 && ang < 0.75) { this.startEgo(pl, k); this.egoCut(pl, false, () => this.egoShoot(pl, this.egoAb('long'))); return true; }
    if (k === 'switch') {
      const to = mates.filter(m => Math.abs(m.y - pl.y) > WID * 0.35 && (m.x - pl.x) * d > -2 && this.nearestOpp(m)[1] > 4.5)[0];
      if (to) { this.startEgo(pl, k); this.egoCut(pl, false, () => this.egoPass(pl, to, this.egoAb('switch'), 5)); return true; }
    }
    if (k === 'metavision') {
      this.startEgo(pl, k); this.metaRuns(pl, false); this.anim(pl, 'metavision');
      const to = mates.filter(m => m.egoRun)[0];
      if (gd < 26 && ang < 0.8 && this.r() < 0.4) { this.egoCut(pl, false, () => this.egoShoot(pl, this.egoAb('meta_shot'))); return true; }
      if (to) { this.egoCut(pl, false, () => this.egoPass(pl, to, { ...this.egoAb('switch'), name: EGO.metavision.name })); return true; }
    }
    return false;
  }
  // Metavision: the forwards and midfielders sprint into the spaces he sees
  metaRuns(pl, sss) {
    const d = this.dirOf(pl.side), gx = this.goalX(pl.side);
    const runners = this.mates(pl).filter(m => !m.gk && m !== pl && ROLE_GROUP[m.role] !== 'DF').slice(0, sss ? 4 : 2);
    runners.forEach((m, i) => {
      const x = clamp(Math.max(m.x * 1, pl.x) + d * (sss ? 16 : 11), 4, LEN - 4), lane = WID / 2 + (i % 2 ? 1 : -1) * (4 + 6 * Math.floor(i / 2));
      m.egoRun = { x: d > 0 ? Math.min(x, gx - 9) : Math.max(x, gx + 9), y: clamp(lane, 6, WID - 6), until: this.clock + (sss ? 60 : 40) };
      m.boost = { k: sss ? 1.3 : 1.15, t: 3 };
    });
  }
  // off the ball: Flash Step (SSS) and Burst (Ego) runs in behind
  egoOffBall() {
    const b = this.ball, c = b.owner;
    // Commander: when they break into his third he takes charge; the back line reads everything for a while
    for (const side of [0, 1]) {
      const gk = this.keeper(side);
      if (gk && gk.cmd && this.clock > gk.cmd.until) { for (const q of gk.cmd.who) q.s.defense -= 6; gk.cmd = null; }
      if (gk && c && c.side !== side && gk.ego === 'command' && this.egoReady(gk) && this.egoMoment(gk) && Math.abs(c.x - this.ownGoalX(side)) < LEN / 3 && this.r() < 0.1) {
        this.startEgo(gk, 'command'); this.anim(gk, 'commander_roar'); this.flagCut(gk, false);
        const who = this.players.filter(q => q.side === side && !q.gk);
        for (const q of who) q.s.defense += 6;
        gk.cmd = { until: this.clock + 900, who };
      }
    }
    if (!c || c.gk) return;
    for (const pl of this.players) {
      if (pl.side !== c.side || pl === c || pl.gk || pl.stun > 0 || pl.egoRun) continue;
      const d = this.dirOf(pl.side), gx = this.goalX(pl.side);
      if (pl.sss === 'flash_step' && this.sssReady(pl) && (gx - c.x) * d > LEN * 0.4 && this.nearestOpp(c)[1] > 3.5 && this.r() < 0.09) {
        const y = clamp(pl.y + (WID / 2 - pl.y) * 0.6, 8, WID - 8), x = gx - d * 11;
        this.startEgo(pl, 'flash_step', true);
        pl.flashFrom = { x: pl.x, y: pl.y, t: this.clock }; pl.x = x; pl.y = y; pl.vx = pl.vy = 0; pl.stx = x; pl.sty = y;
        pl.egoRun = { x, y, until: this.clock + 70 }; this.anim(pl, 'flash_step');
        c.forcePass = { to: pl, until: this.clock + 40, ab: { id: 'ego_feed', name: 'Feed', tier: 'S', cat: 'ego', type: 'speed', fx: { acc: 0.4, pace: 1.25, untouchable: 1 } } }; c.cd = Math.min(c.cd, 0.1);
        this.flagCut(pl, true); return;
      }
      if ((pl.ego === 'predator' || pl.ego === 'overlap') && this.egoReady(pl) && this.egoMoment(pl) && (gx - c.x) * d < LEN * 0.45 && this.r() < 0.06) {
        const pred = pl.ego === 'predator';
        const x = gx - d * (pred ? 9 : 7), y = pred ? clamp(WID / 2 + (pl.y < WID / 2 ? -3 : 3), 4, WID - 4) : (pl.y < WID / 2 ? 6 : WID - 6);
        this.startEgo(pl, pl.ego);
        pl.egoRun = { x, y, until: this.clock + 45 }; pl.boost = { k: pred ? 1.25 : 1.38, t: 3.5 };
        if (pred) pl.predUntil = this.clock + 50; else pl.overlapUntil = this.clock + 50;
        if (this.r() < 0.75 && this.nearestOpp(c)[1] > 3) { c.forcePass = { to: pl, until: this.clock + 25 }; c.cd = Math.min(c.cd, 0.15); }
        this.flagCut(pl, false); return;
      }
      if (pl.ego === 'burst' && this.egoReady(pl) && this.egoMoment(pl) && (gx - pl.x) * d < LEN * 0.6 && (gx - pl.x) * d > 14 && this.r() < 0.05) {
        const x = gx - d * 12, y = clamp(pl.y + (WID / 2 - pl.y) * 0.5, 6, WID - 6);
        this.startEgo(pl, 'burst');
        pl.egoRun = { x, y, until: this.clock + 45 }; pl.boost = { k: 1.38, t: 3.5 };
        if (this.r() < 0.7 && this.nearestOpp(c)[1] > 3) { c.forcePass = { to: pl, until: this.clock + 25 }; c.cd = Math.min(c.cd, 0.15); }
        this.flagCut(pl, false); return;
      }
    }
  }
  // Domain (defender Ego / SSS): the next challenge is won outright
  domainCheck(pl, o) {
    if (pl.sss === 'domain' && this.sssReady(pl)) { this.startEgo(pl, 'domain', true); this.flagCut(pl, true); pl.egoSteal = this.clock; return true; }
    if (pl.ego === 'domain' && this.egoReady(pl) && this.egoMoment(pl) && this.r() < 0.5 && hyp(this.goalX(o.side) - o.x, WID / 2 - o.y) < 35) { this.startEgo(pl, 'domain'); this.flagCut(pl, false); pl.egoSteal = this.clock; return true; }
    if (pl.ego === 'hunter' && this.egoReady(pl) && this.egoMoment(pl) && this.r() < 0.45) {
      this.startEgo(pl, 'hunter'); this.flagCut(pl, false); pl.egoSteal = this.clock; pl.hunterT = this.clock;
      // won it: straight away the counter, to the most advanced team-mate
      const d = this.dirOf(pl.side), fwd = this.mates(pl).filter(m => !m.gk && m !== pl).sort((a, c) => (c.x - a.x) * d)[0];
      if (fwd) pl.forcePass = { to: fwd, until: this.clock + 20, ab: { id: 'ego_hunter', name: EGO.hunter.name, tier: 'S', cat: 'ego', type: 'power', fx: { acc: 0.4, pace: 1.2 } } };
      return true;
    }
    return false;
  }

  // ---------------------------------------------------------------- the Zone
  // a full-spirit player in a big moment (behind late on, a knockout, a rivalry, or the ace) can awaken for ~10 match minutes
  zoneCheck() {
    for (const pl of this.players) {
      if (pl.zone && this.clock > pl.zone) { pl.zone = 0; pl.s = pl.sBase; pl.vmax = pl.vmaxBase; this.log('zone_end', pl.side, pl, `${pl.p.name} comes down from the Zone.`); }
      if (pl.zone || pl.zoneDone || pl.gk || this.zoneCount[pl.side] >= 2 || pl.spirit < 88) continue;
      const behind = this.score[pl.side] < this.score[1 - pl.side], late = this.clock > 2700;
      const big = (behind && late) || this.knockout || this.rival || (pl.ace && this.score[pl.side] <= this.score[1 - pl.side] && late);
      if (!big || this.r() > 0.01) continue;
      pl.zone = this.clock + 600; pl.zoneStart = this.clock; pl.zoneDone = true; this.anim(pl, 'zone_awaken'); this.zoneCount[pl.side]++; pl.spirit = 100;
      pl.sBase = pl.s; pl.vmaxBase = pl.vmax;
      pl.s = Object.fromEntries(Object.entries(pl.s).map(([k, v]) => [k, typeof v === 'number' ? Math.min(99, v + 9) : v]));
      pl.vmax *= 1.06;
      this.log('zone', pl.side, pl, this.say(`${pl.p.name} has entered the ZONE!`, `Something has awakened in ${pl.p.name}...`, `${pl.p.name}'s eyes are burning. THE ZONE!`), { zone: true });
      if (this.hlCooldown < 200) this.hlCooldown = 200;
      this.highlight = this.highlight || { kind: 'zone', player: pl };
    }
  }
  gainSpirit(pl, v) { if (pl) pl.spirit = Math.min(100, pl.spirit + v); }
  // attacker ability vs defender ability: returns 'break' or 'lock'
  clash(atk, aAb, def, dAb) {
    const home = side => (side === 0 ? 3 : 0);
    let pa = clashPower(aAb, atk, atk.spirit, this.r) + home(atk.side);
    let pd = clashPower(dAb, def, def.spirit, this.r) + home(def.side);
    const edge = typeEdge(aAb, dAb);                       // the counter wheel is worth about a tier
    pa += edge > 0 ? 20 : 0; pd += edge < 0 ? 20 : 0;
    this.spend(atk, aAb); this.spend(def, dAb);
    const result = pa >= pd ? 'break' : 'lock';
    const win = result === 'break' ? atk : def, lose = result === 'break' ? def : atk;
    this.gainSpirit(win, 10);
    this.log('clash', atk.side, atk, result === 'break'
      ? `CLASH! ${atk.p.name}'s ${aAb.name} breaks through ${def.p.name}'s ${dAb.name}!`
      : `CLASH! ${def.p.name}'s ${dAb.name} locks down ${atk.p.name}'s ${aAb.name}!`,
      { result, atk: atk.p.id, def: def.p.id, aAb: aAb.id, dAb: dAb.id, edge });
    return result;
  }
  // announce an ability (cut-in for A/S when allowed, popup otherwise); action runs after the cut-in
  abType(pl, type) { return (pl.ab || []).find(a => a.type === type) || null; }
  // can a team-mate get to (x, y) before every opponent? returns the margin in seconds (>0 = yes)
  reachMargin(m, x, y) {
    const tm = hyp(m.x - x, m.y - y) / (m.vmax * (m.boost ? m.boost.k : 1));
    let to = 1e9; for (const o of this.opps(m)) to = Math.min(to, hyp(o.x - x, o.y - y) / (o.vmax || 7) + (o.stun > 0 ? o.stun : 0));
    return to - tm;
  }
  useAb(pl, a, n = 1) { if (!pl || !a) return; const u = pl.p.abUse = pl.p.abUse || {}; u[a.base || a.id] = (u[a.base || a.id] || 0) + n; }
  fire(pl, a, action, other = null) {
    this.useAb(pl, a);
    this.log('ability', pl.side, pl, `${pl.p.name}: ${a.name}!`, { ability: a.id, tier: a.tier, abType: a.type, evo: a.evo || 0 });
    // S-tier always gets its cut-in; A-tier shots get a shorter cooldown so a special strike is never silent
    const big = a.move && (a.tier === 'S' || (a.tier === 'A' && this.hlCooldown <= (a.cat === 'shot' ? 150 : 0)));
    if (big) {
      const h = { kind: 'ability', player: pl, move: a.move, ability: a, other, pending: action };
      this.hlCooldown = 240;
      if (this.deferCuts) { this.highlight = h; pl.cd = 9; return; }
      this.highlight = { ...h, pending: null };
    }
    action();
  }
  fireClash(atk, aAb, def, dAb, result, action) {
    if (result === 'break') this.useAb(atk, aAb, 2); else this.useAb(def, dAb, 2);
    const quick = aAb.tier === 'B' && dAb.tier === 'B';          // B vs B: an on-pitch flash, doesn't use up the cut-in budget
    if (quick || this.hlCooldown <= 60 || aAb.tier === 'S' || dAb.tier === 'S') {
      const h = { kind: 'clash', player: atk, other: def, ability: aAb, dAbility: dAb, result, move: aAb.move, pending: action };
      if (!quick) this.hlCooldown = 300;
      if (this.deferCuts) { this.highlight = h; atk.cd = 9; def.cd = 9; return; }
      this.highlight = { ...h, pending: null };
    }
    action();
  }

  // the viewer calls this when a cut-in finishes (or is skipped): run the action it announced
  clearHighlight() {
    const h = this.highlight; this.highlight = null;
    if (h && h.pending) { h.player.cd = 0.6; h.pending(); }                    // the action plays live under the close-up
  }
  queueHighlight(kind, pl, move, other = null) {
    this.highlight = { kind, player: pl, move, other };
    this.hlCooldown = kind === 'shot' || kind === 'save' ? 300 : 480;   // match seconds before the next cut-in (keeps them special)
  }

  // ---------------------------------------------------------------- decisions with the ball
  decide(pl) {
    const b = this.ball, st = pl.s, d = this.dirOf(pl.side);
    const gx = this.goalX(pl.side), gd = hyp(gx - pl.x, WID / 2 - pl.y);
    const [opp, od] = this.nearestOpp(pl);
    const pressure = clamp(1 - od / 6, 0, 1);
    // vision players take a look before they play: shoulder checks, then the pass that opens the game
    if (!pl.gk && !this.restart && pressure < 0.25 && this.abType(pl, 'read') && b.z < 0.3 && (pl.scanT || -99) < this.clock - 9 && this.r() < 0.35) {
      pl.scanT = this.clock; pl.vx *= 0.4; pl.vy *= 0.4; this.anim(pl, 'scan'); pl.cd = 0.55; return;
    }
    if (pl.gk) {
      // distribution: throw it out to a free defender, or go long
      const near = this.mates(pl).filter(m => !m.gk && hyp(m.x - pl.x, m.y - pl.y) < 26 && this.nearestOpp(m)[1] > 5)
        .sort((a, c) => this.nearestOpp(c)[1] - this.nearestOpp(a)[1]);
      if (near.length && this.r() < 0.6) { const dd = hyp(near[0].x - pl.x, near[0].y - pl.y); const an = dd < 16 ? (this.r() < 0.4 ? 'gk_roll_sprint' : 'roll_out') : 'throw_overarm', tx = near[0].x + d * 1.5, ty = near[0].y, t = near[0];
        // the ball leaves his hand on the art's release frame: bowled along the grass, or hurled overarm
        const ct = (this.contactT && this.contactT[an]) || (an === 'throw_overarm' ? 0.5 : 0.4);
        pl.pendingKick = { t: ct, t0: ct, fn: () => this.kickNow(pl, tx, ty, an === 'throw_overarm' ? 'throw' : 'ground', t) }; pl.cd = ct + 0.2;
        this.anim(pl, an); pl.preAnim = true; return; }
      const t = this.mates(pl).filter(m => !m.gk).sort((a, c) => (c.fy - a.fy) * 0.5 + this.r() - 0.5)[0];
      if (t) this.kickTo(pl, t.x, t.y, this.r() < 0.6 ? 'long' : 'ground', t); else { pl.dribble = [this.dirOf(pl.side), 0]; pl.cd = 0.6; }
      return;
    }
    if (this.egoCarrier(pl, gd, gx, d)) return;
    // shooting
    const ang = Math.abs(Math.atan2(WID / 2 - pl.y, (gx - pl.x) * d));
    const lr = pl.flags && pl.flags.long_shot ? 6 : 0;
    let shootU = gd < 28 + this.bigK * 1.5 + lr ? (st.shoot / 100) * (1 - gd / (31 + this.bigK * 1.5 + lr)) * Math.cos(ang) * 4.2 * (1 - this.smallK * 0.12 + this.bigK * 0.32) + (gd < 10 ? 0.7 : 0) : -1;
    if (shootU > 0) {
      // bodies between the ball and the goal mouth
      let blockers = 0;
      for (const o of this.opps(pl)) {
        if (o.gk) continue;
        const t = ((o.x - pl.x) * (gx - pl.x) + (o.y - pl.y) * (WID / 2 - pl.y)) / (gd * gd);
        if (t <= 0.02 || t >= 1) continue;
        const dd = hyp(o.x - (pl.x + (gx - pl.x) * t), o.y - (pl.y + (WID / 2 - pl.y) * t));
        if (dd < 1.2 + t * 2.5) blockers += dd < 0.8 ? 1 : 0.5;
      }
      shootU -= blockers * (0.32 - this.bigK * 0.05);
      // a body in the way: sell the shot, chop it across, go round him
      if (blockers >= 1 && gd < 22 && st.dribble > 60 && !pl.pendingKick && !(pl.fakeT > this.clock - 60) && this.r() < 0.3) {
        pl.fakeT = this.clock;
        const lat = (pl.y < WID / 2 ? 1 : -1);
        this.anim(pl, 'fake_shot'); pl.dribble = [d * 0.45, lat * 0.9]; pl.cd = 0.85;
        if (opp && od < 3.2) { this.anim(opp, 'block'); opp.stun = Math.max(opp.stun, 0.55); }
        this.log('dribble', pl.side, pl, this.say(`${pl.p.name} shapes to shoot... and cuts inside!`, `What a dummy from ${pl.p.name}!`));
        return;
      }
    }
    // passing
    let bestU = -1, best = null, bestKind = 'ground', bestPt = null;
    const laneRisk = (tx, ty) => {
      const pd = Math.max(1, hyp(tx - pl.x, ty - pl.y));
      let risk = 0;
      for (const o of this.opps(pl)) {
        const t = clamp(((o.x - pl.x) * (tx - pl.x) + (o.y - pl.y) * (ty - pl.y)) / (pd * pd), 0, 1);
        const dd = hyp(o.x - (pl.x + (tx - pl.x) * t), o.y - (pl.y + (ty - pl.y) * t));
        risk += this.cutRisk(o, dd, t * pd);
      }
      return risk;
    };
    for (const m of this.mates(pl)) {
      if (m.gk && pressure < 0.7) continue;
      // through ball: into space ahead of a forward who is moving toward goal
      const fwdSpeed = m.vx * d;
      if (!m.gk && m.fy > 0.55 && fwdSpeed > 3.8 && Math.abs(gx - m.x) > 8 && Math.abs(gx - pl.x) < 45) {
        const lead = 4 + st.pass / 25;
        const tx = clamp(m.x + d * lead, 1, LEN - 1), ty = clamp(m.y + m.vy * 0.6, 2, WID - 2);
        const [, space] = this.nearestOpp(m, tx, ty);
        const td = hyp(tx - pl.x, ty - pl.y);
        if (space > 5 && td > 8 && td < 30) {
          const r2 = laneRisk(tx, ty);
          const u = ((tx - pl.x) * d) / 16 + Math.min(space, 9) / 9 + (1 - hyp(gx - tx, WID / 2 - ty) / 50) * 0.7 - r2 * (0.95 - st.pass / 260) - td / 90 + (st.pass - 60) / 120 - 0.45;
          if (u > bestU) { bestU = u; best = m; bestKind = 'ground'; bestPt = [tx, ty]; }
        }
      }
      const pd = hyp(m.x - pl.x, m.y - pl.y);
      if (pd < 4 || pd > 36) continue;
      let risk = 0;
      for (const o of this.opps(pl)) {
        const t = clamp(((o.x - pl.x) * (m.x - pl.x) + (o.y - pl.y) * (m.y - pl.y)) / (pd * pd), 0, 1);
        const cx = pl.x + (m.x - pl.x) * t, cy = pl.y + (m.y - pl.y) * t;
        const dd = hyp(o.x - cx, o.y - cy);
        risk += this.cutRisk(o, dd, t * pd);
      }
      const [, mo] = this.nearestOpp(m);
      const prog = ((m.x - pl.x) * d) / 18;
      const goalNear = 1 - hyp(gx - m.x, WID / 2 - m.y) / 50;
      let u = prog * 0.9 + Math.min(mo, 8) / 10 + goalNear * 0.5 - risk * (1.25 - st.pass / 200) - pd / 65 + (risk < 0.25 ? 0.12 : 0) + (m.egoRun && this.clock < m.egoRun.until ? 1.1 : 0);
      // switch play: an unmarked team-mate on the far side is worth a lot when the near side is crowded
      if (Math.abs(m.y - pl.y) > WID * 0.38 && mo > 6.5 && pressure > 0.2) u += 0.22 + (st.pass - 60) / 300;
      let kind = 'ground';
      if (risk > 0.6 && pd > 12 && st.pass > 62) { kind = 'long'; u += 0.35 - (1 - st.pass / 100); }
      if (u > bestU) { bestU = u; best = m; bestKind = kind; bestPt = null; }
    }
    // anime playmaking: a speed merchant's run, or a gap only a reader of the game can see
    let special = null;
    for (const m of this.mates(pl)) {
      if (m.gk || m === pl) continue;
      if (m.dash && m.dash.t > 0.3) {
        // lead the runner into the zone he is attacking
        const lead = Math.min(1.6, hyp(m.dash.tx - m.x, m.dash.ty - m.y) / (m.vmax * 1.2));
        const tx = clamp(m.x + m.vx * lead, 1.5, LEN - 1.5), ty = clamp(m.y + m.vy * lead, 1.5, WID - 1.5), pd = hyp(tx - pl.x, ty - pl.y);
        if (pd < 6 || pd > 34) continue;
        const marg = this.reachMargin(m, tx, ty), risk = laneRisk(tx, ty);
        const u = 0.75 + Math.min(marg, 1.5) * 0.35 - risk * 0.9 + ((tx - pl.x) * d) / 25 + (this.abType(pl, 'speed') || this.ready(pl, 'pass') ? 0.15 : 0) + (st.pass - 60) / 150;
        if (marg > 0.15 && (!special || u > special.u)) special = { u, m, tx, ty, kind: 'link' };
      }
    }
    if (this.abType(pl, 'read') && !(pl.visT > this.clock)) {
      // scan the field ahead for open zones a team-mate wins the race to
      for (let a = -1.1; a <= 1.1; a += 0.275) for (const dist of [11, 16, 21, 26]) {
        const h = Math.atan2(0, d) + a, tx = pl.x + Math.cos(h) * dist, ty = pl.y + Math.sin(h) * dist * 0.8;
        if (tx < 2 || tx > LEN - 2 || ty < 2 || ty > WID - 2) continue;
        let open = 9; for (const o of this.opps(pl)) open = Math.min(open, hyp(o.x - tx, o.y - ty));
        if (open < 5.5) continue;
        for (const m of this.mates(pl)) {
          if (m.gk || m === pl) continue;
          const marg = this.reachMargin(m, tx, ty); if (marg < 0.35) continue;
          const goalGain = 1 - hyp(gx - tx, WID / 2 - ty) / 45, risk = laneRisk(tx, ty);
          const u = 0.55 + goalGain * 0.9 + Math.min(open, 9) / 18 + Math.min(marg, 1.5) * 0.2 - risk * 1.1 + (pl.s.pass - 60) / 160;
          if (!special || u > special.u) special = { u, m, tx, ty, kind: 'vision' };
        }
      }
    }
    if (special && special.u > bestU) { bestU = special.u; best = special.m; bestKind = 'ground'; bestPt = [special.tx, special.ty]; }
    else special = null;
    // crosses from wide in the final third
    const wide = Math.abs(pl.y - WID / 2) > 11, final = Math.abs(gx - pl.x) < 22;
    if (wide && final && (pressure > 0.3 || Math.abs(gx - pl.x) < 10) && this.r() < 0.55 + st.pass / 400) {
      const box = this.mates(pl).filter(m => !m.gk && Math.abs(m.x - gx) < BOX_D + 2 && Math.abs(m.y - WID / 2) < BOX_HW - 3);
      const t = box.length ? box[Math.floor(this.r() * box.length)] : null;
      const tx = t ? t.x : gx - d * (4 + this.r() * 5), ty = t ? t.y : WID / 2 + (this.r() - 0.5) * 7;
      this.kickTo(pl, tx, ty, 'cross', t);
      this.log('cross', pl.side, pl, this.say(`${pl.p.name} whips in a cross.`, `${pl.p.name} swings it into the box.`, `Ball in from ${pl.p.name}...`));
      return;
    }
    // clearances
    const ownThird = Math.abs(pl.x - this.ownGoalX(pl.side)) < 22;
    if (ownThird && pressure > 0.55 && bestU < 0.35 && this.r() < 0.7) {
      const ty = pl.y < WID / 2 ? this.r() * 11 - 5 : WID - this.r() * 11 + 5;
      pl.clearNext = true;
      this.kickTo(pl, pl.x + d * (20 + this.r() * 14), ty, 'long', null);
      this.log('clear', pl.side, pl, `${pl.p.name} clears.`);
      return;
    }
    // dribbling
    const space = clamp((od - 2) / 8, 0, 1);
    const dribU = (st.dribble / 100) * 0.8 + space * 0.7 - pressure * 0.3 + (this.r() - 0.5) * 0.3;
    const passU = bestU + 0.25 + (this.r() - 0.5) * 0.35;
    if (shootU > Math.max(passU, dribU) * 0.7 && shootU > 0.16) return this.shoot(pl);
    if (best && passU > dribU) {
      // lead the receiver a little
      const tgt = bestPt ? [bestPt[0], bestPt[1]] : [best.x + d * (bestKind === 'long' ? 3 : 1.5) * (best.fy > 0.5 ? 1 : 0.3), best.y];
      const kind = bestPt ? 'ground' : bestKind, to = best;
      const doPass = abx => {
        if (this.ball.owner !== pl) return;
        this.kickTo(pl, tgt[0], tgt[1], kind, to, abx);
        if (special) {
          if (special.kind === 'vision') pl.visT = this.clock + 240;
          if (special.m.dash) special.m.dash.t = Math.max(special.m.dash.t, 1.2);
          this.log(special.kind, pl.side, pl, special.kind === 'vision' ? this.say(`${pl.p.name} sees the gap!`, `${pl.p.name} reads it before anyone — into space for ${special.m.p.name}!`, `Vision from ${pl.p.name}!`) : this.say(`${pl.p.name} spots ${special.m.p.name}'s run!`, `${pl.p.name} finds ${special.m.p.name} in full flight!`), { zone: [tgt[0], tgt[1]], to: special.m.p.id });
        }
        if (bestPt && this.r() < 0.4) this.log('through', pl.side, pl, this.say(`${pl.p.name} slides a through ball for ${best.p.name}!`, `Defence-splitting pass from ${pl.p.name}!`, `${best.p.name} is played in behind!`));
      };
      // passing ability: more likely on progressive balls
      const prog = (tgt[0] - pl.x) * d;
      const pAb = this.ready(pl, 'pass');
      if (pAb && this.r() < (bestPt || prog > 15 || kind === 'long' ? 0.6 : 0.15)) {
        const L = Math.max(1, hyp(tgt[0] - pl.x, tgt[1] - pl.y));
        const lane = this.opps(pl).filter(o => {
          if (o.gk) return false;
          const t = ((o.x - pl.x) * (tgt[0] - pl.x) + (o.y - pl.y) * (tgt[1] - pl.y)) / (L * L);
          if (t < 0.15 || t > 0.9) return false;
          return hyp(o.x - (pl.x + (tgt[0] - pl.x) * t), o.y - (pl.y + (tgt[1] - pl.y) * t)) < 3.2;
        });
        const def = lane.find(o => this.ready(o, 'defend') && this.r() < 0.35);
        if (def) {
          const dAb = this.ready(def, 'defend'), result = this.clash(pl, pAb, def, dAb);
          this.fireClash(pl, pAb, def, dAb, result, () => doPass({ ab: pAb, result, by: def }));
          return;
        }
        this.spend(pl, pAb);
        this.fire(pl, pAb, () => doPass({ ab: pAb }), best);
        return;
      }
      doPass(null);
      return;
    }
    // no team-mate ahead and grass in front: he takes it on himself
    const matesAhead = this.mates(pl).some(m => !m.gk && m !== pl && (m.x - pl.x) * d > 2);
    if (!matesAhead && od > 4.5 && gd < 48 && !(pl.soloT > this.clock)) {
      pl.soloT = this.clock + 300; pl.soloUntil = this.clock + 30; pl.boost = { k: 1.14 + (this.abType(pl, 'speed') ? 0.08 : 0), t: 2.2 };
      this.log('solo', pl.side, pl, this.say(`${pl.p.name} goes it alone!`, `Nobody with him — ${pl.p.name} charges at goal!`, `${pl.p.name} takes on the whole defence!`));
    }
    // two or three defenders closing in front of a skilled dribbler: he takes them all on
    const wall = this.opps(pl).filter(o => !o.gk && o.stun <= 0 && hyp(o.x - pl.x, o.y - pl.y) < 6.5 && ((o.x - pl.x) * d) > -0.5);
    const dAbG = this.ready(pl, 'dribble');
    if (wall.length >= 2 && dAbG && !(pl.gauntT > this.clock) && this.r() < 0.6) {
      pl.gauntT = this.clock + 360; pl.gauntlet = { left: wall.length, until: this.clock + 60, beaten: 0 };
      pl.boost = { k: 1.12, t: 2.4 }; this.spend(pl, dAbG);
      this.log('gauntlet', pl.side, pl, `${pl.p.name} takes on ${wall.length} defenders!`, { n: wall.length, ability: dAbG.id });
      if (dAbG.tier !== 'B' && this.deferCuts && this.hlCooldown <= 200) { this.highlight = { kind: 'gauntlet', player: pl, n: wall.length, ability: dAbG }; this.hlCooldown = Math.max(this.hlCooldown, 200); }
    }
    // dribble into space: sample headings, trade progress toward goal against open grass ahead
    const toGoal = Math.atan2((WID / 2 - pl.y) * (Math.abs(pl.y - WID / 2) > 11 && Math.abs(gx - pl.x) > 10 ? 0.1 : 0.6), gx - pl.x);
    let bestH = toGoal, bestS = -1e9;
    for (let k = -4; k <= 4; k++) {
      const h = toGoal + k * 0.35, hx = Math.cos(h), hy = Math.sin(h);
      const px = pl.x + hx * 5, py = pl.y + hy * 5;
      if (py < 1.5 || py > WID - 1.5 || px < 1 || px > LEN - 1) continue;
      let space = 9;
      for (const o of this.opps(pl)) space = Math.min(space, hyp(o.x - px, o.y - py));
      const prog = (hx * d);
      const sc = prog * 1.2 + space * 0.35 - Math.abs(k) * 0.05 + (pl.dribble ? (hx * pl.dribble[0] + hy * pl.dribble[1]) * 0.4 : 0);
      if (sc > bestS) { bestS = sc; bestH = h; }
    }
    pl.dribble = [Math.cos(bestH), Math.sin(bestH)];
    pl.cd = 0.45 + this.r() * 0.2;
  }


  // ---------------------------------------------------------------- per-step AI + movement
  step(dt) {
    this.rt = (this.rt || 0) + dt;                       // real (physics) seconds: for anything timed against animations
    { const b = this.ball; if (b.last !== this._toucher) { this._toucher = b.last; b.touchT = this.rt; } }   // when the ball last changed feet/heads/hands
    if (this.highlight) return;                         // the viewer is playing a cut-in
    // the clock stops for goal celebrations and the walk back to kick-off (it used to eat 2-3 match minutes per goal)
    if (!(this.pendingGoal || (this.restart && this.restart.kind === 'kickoff' && this.clock > 0))) this.clock += dt * (this.ts || TIME_SCALE);
    this.hlCooldown -= dt * (this.ts || TIME_SCALE);
    if (this.pad) this.pad.update(dt);
    if (Math.floor(this.clock / 60) !== this.lastMin) {
      this.lastMin = Math.floor(this.clock / 60); this.aiSubs(); this.aiTactics(); this.zoneCheck();
      for (const p of this.players) p.spirit = Math.min(100, p.spirit + 1.3 + (this.ment[p.side] > 0 ? 0.3 : 0));
    }
    if ((this.egoTick = (this.egoTick || 0) + dt) > 0.5) { this.egoTick = 0; if (!this.restart && !this.pendingGoal) this.egoOffBall(); }
    if (!this.lastStand && this.clock >= 4500) {
      this.lastStand = true;
      for (const q of this.players) if (q.flags && q.flags.last_stand) for (const k of ['defense', 'save', 'block', 'position', 'reaction']) if (q.s[k] != null) q.s[k] = Math.min(110, q.s[k] + 6);
    }
    if (this.half === 1 && this.clock >= 2700) { this.half = 2; this.log('halftime', 0, null, `Half-time: ${this.score[0]}-${this.score[1]}`); this.swap = true; this.applySubs(); for (const p of this.players) p.stamina = Math.min(1, p.stamina + 0.08); this.setKickoff(1); }
    if (this.so) { this.stepShootout(dt); return; }
    if (this.clock >= 5400 && !this.done && this.knockout && this.score[0] === this.score[1] && !this.pendingGoal) {
      this.log('fulltime', 0, null, `Full-time: ${this.score[0]}-${this.score[1]}. It goes to penalties!`);
      this.startShootout(); return;
    }
    if (this.clock >= 5400 && !this.done) { this.done = true; for (const p of this.players) { p.vx = p.vy = 0; p.rootAct = null; p.lunge = null; } if (this.score[0] !== this.score[1]) { const lo = this.score[0] < this.score[1] ? 0 : 1; for (const p of this.players) if (p.side === lo && this.r() < 0.6) this.anim(p, 'kneel'); } this.log('fulltime', 0, null, `Full-time: ${this.teams[0].name} ${this.score[0]}-${this.score[1]} ${this.teams[1].name}`); return; }
    if (this.done) return;
    const b = this.ball;
    if (this.pendingGoal) {
      this.pendingGoal.t -= dt;
      if (this.pendingGoal.t <= 0) { const s = this.pendingGoal.side; this.pendingGoal = null; this.applySubs(); this.setKickoff(1 - s, false); }
    }
    if (this.restart) {
      const R = this.restart;
      R.t -= dt; R.wait += dt;
      let ready = R.t <= 0;
      if (R.kind === 'kickoff') {
        // laws of the game, not exact spots: everyone in his own half, the defending side outside the circle, the kicker on the ball
        const legal = p => {
          const own = (p.x - LEN / 2) * this.dirOf(p.side) <= 0.6;
          const circ = p.side === R.side || hyp(p.x - LEN / 2, p.y - WID / 2) > CIRCLE_R - 0.4;
          const [kx, ky] = this.kickoffSpot(p, R.side), kicker = hyp(kx - LEN / 2, ky - WID / 2) < 1;
          return own && circ && (!kicker || hyp(kx - p.x, ky - p.y) < 1.2);
        };
        if (ready) ready = this.players.every(legal) || R.wait > 5;
        if (ready && R.wait > 5) for (const p of this.players) if (!legal(p)) { [p.x, p.y] = this.kickoffSpot(p, R.side); }
      } else {
        const [tx, ty] = this.takerSpot(R);
        if (R.wait > 0.7 && !R.placed) { R.placed = true; Object.assign(b, { x: R.spot[0], y: R.spot[1], z: 0, vx: 0, vy: 0, vz: 0 }); if (R.kind === 'goalkick' && R.taker && R.taker.gk && hyp(R.taker.x - R.spot[0], R.taker.y - R.spot[1]) < 2.5) { R.taker.face = [this.dirOf(R.taker.side), 0]; this.anim(R.taker, 'gk_place_ball'); } }
        ready = ready && R.placed && hyp(R.taker.x - tx, R.taker.y - ty) < 0.5;
        if (ready && ['corner', 'penalty', 'freekick'].includes(R.kind) && R.wait < (R.wall || R.kind === 'penalty' ? 2.6 : 1.5))
          ready = this.players.every(p => { if (p === R.taker) return true; const sp = this.setPieceSpot(p, R); return !sp || p.stun > 0 || p.injured || hyp(sp[0] - p.x, sp[1] - p.y) < 2.8; });
        if (R.wait > 4 && R.placed) { R.taker.x = tx; R.taker.y = ty; ready = true; }
      }
      if (ready) this.doRestart();
    }
    if (b.owner) this.stats.poss[b.owner.side] += dt; else if (b.last) this.stats.poss[b.last.side] += dt;

    const attSide = b.owner ? b.owner.side : b.last ? b.last.side : 0;
    // who chases a loose ball: the two nearest of each side (by predicted intercept)
    const chasers = new Set();
    if (!b.owner && !this.restart && !this.pendingGoal && !b.dead) {
      for (const side of [0, 1]) {
        // a player still on the floor or recovering from a challenge can't chase: the next man goes (no frozen pile-ups)
        const ps = this.players.filter(p => p.side === side && !p.gk && p.stun <= 0.15).map(p => {
          const t = hyp(p.x - b.x, p.y - b.y) / p.vmax;
          return [p, hyp(p.x - (b.x + b.vx * t * 0.6), p.y - (b.y + b.vy * t * 0.6))];
        }).sort((a, c) => a[1] - c[1]);
        if (ps.length) chasers.add(ps[0][0]); if (b.pass && b.pass.to && b.pass.to.side === side) chasers.add(b.pass.to);
      }
    }
    // pressers vs the ball carrier
    const pressers = new Set();
    if (b.owner && !b.owner.gk) {
      const ps = this.opps(b.owner).filter(p => !p.gk).sort((a, c) => hyp(a.x - b.x, a.y - b.y) - hyp(c.x - b.x, c.y - b.y));
      const o = b.owner, dd = this.dirOf(o.side), sp = hyp(o.vx, o.vy);
      const heavy = hyp(b.x - o.x, b.y - o.y) > 1.1;                               // a loose first touch
      const backToGoal = sp > 0.8 && (o.vx * dd) / sp < -0.5;                       // running away from our goal... his own
      const pinned = o.y < 4 || o.y > WID - 4;                                      // trapped on the touchline
      const trigger = heavy || backToGoal || pinned;
      o.pressTrig = trigger;
      if (ps[0]) pressers.add(ps[0]);
      if (ps[1] && hyp(ps[1].x - b.x, ps[1].y - b.y) < (trigger ? 11 : 7.5) + this.ment[ps[1].side] * 4) pressers.add(ps[1]);
    }
    // no offside in 8v8: each side keeps one defender goal-side of the opponent's deepest attacker
    const cover = [null, null], deep = [null, null];
    for (const side of [0, 1]) {
      const og = this.ownGoalX(side), dd = this.dirOf(side);
      const opps = this.players.filter(p => p.side !== side && !p.gk && p !== b.owner);
      if (!opps.length) continue;
      const o = opps.reduce((m, p) => ((p.x - og) * dd < (m.x - og) * dd ? p : m));
      if ((o.x - og) * dd > LEN * 0.55) continue;                 // nobody lurking in our half
      deep[side] = o;
      const defs = this.players.filter(p => p.side === side && !p.gk && ROLE_GROUP[p.role] === 'DF' && !pressers.has(p));
      cover[side] = defs.sort((a, c) => hyp(a.x - o.x, a.y - o.y) - hyp(c.x - o.x, c.y - o.y))[0] || null;
    }
    // sweeper keeper: a loose ball running into the box that he reaches first
    const sweep = [false, false];
    if (!b.owner && !b.dead && !b.shot && b.z < 1.2) {
      for (const side of [0, 1]) {
        const gk = this.keeper(side); if (!gk) continue;
        const og = this.ownGoalX(side), dd = this.dirOf(side);
        const toward = b.vx * -dd > 1.5, depth = (b.x - og) * dd;
        if (!toward || depth > BOX_D + (gk.p.build === 'gk_sweeper' || (gk.s.position || 0) >= 78 ? 12 : 6)) continue;     // sweeper keepers come a long way out
        const tg = hyp(gk.x - b.x, gk.y - b.y) / (gk.vmax || 6), ta = Math.min(...this.players.filter(p => p.side !== side).map(p => hyp(p.x - b.x, p.y - b.y) / (p.vmax || 7)));
        if (tg < ta * 0.85) sweep[side] = true;
      }
    }
    // keeper outside his box (no hands): a sliding clearance; keeper down after a parry: scramble across his line to smother it
    if (!b.owner && !b.dead && !this.restart && b.z < 0.6) for (const side of [0, 1]) {
      const gk = this.keeper(side); if (!gk) continue;
      const og = this.ownGoalX(side), dd = this.dirOf(side), depth = (b.x - og) * dd, dg = hyp(gk.x - b.x, gk.y - b.y);
      const att = this.players.filter(p => p.side !== side && hyp(p.x - b.x, p.y - b.y) < 4).length;
      if (sweep[side] && gk.plant <= 0.2 && depth > BOX_D - 1 && depth < BOX_D + 7 && dg < 2.6 && gk.stun <= 0) {
        gk.face = [b.x - gk.x, b.y - gk.y]; this.anim(gk, 'gk_sweep');
        const a = Math.atan2(b.y - WID / 2, 1) * 0.4 + (dd > 0 ? 0 : Math.PI) + this.r.norm(0, 0.4);
        b.vx = Math.cos(a) * 15; b.vy = Math.sin(a) * 15 * 0.6 + (b.y < WID / 2 ? -4 : 4); b.vz = 2.5; b.last = gk; b.pass = null; gk.cd = 0.8;
        this.log('clear', side, gk, this.say(`${gk.p.name} races out and slides it clear!`, `Sweeper-keeper! ${gk.p.name} clears outside his box.`));
      } else if (gk.plant > 0.15 && depth < SIX_D + 2 && dg < 2.6 && att && (gk.scrT || -99) < this.clock - 20 && this.r() < 0.12) {
        gk.scrT = this.clock; gk.stun = 0; gk.plant = 0; gk.diveFly = null; gk.face = [b.x - gk.x, b.y - gk.y]; this.anim(gk, 'gk_scramble');
        b.vx = b.vy = b.vz = 0; b.z = 0; b.owner = gk; b.last = gk; gk.cd = 1.2; b.shot = null;
        this.log('save', side, gk, this.say(`${gk.p.name} scrambles across and smothers it!`, `What reactions! ${gk.p.name} gets back to claim it on the line.`));
      }
    }
    if (this.leaving && this.leaving.length) {
      for (const p of this.leaving) { const dy = p.leaveY - p.y; p.vx = 0; p.vy = Math.sign(dy) * 1.6; p.y += p.vy * dt; }
      this.leaving = this.leaving.filter(p => Math.abs(p.leaveY - p.y) > 0.2);
    }
    for (const pl of this.players) {
      if (pl.pendingKick) {
        const k = pl.pendingKick;
        if (b.owner !== pl) pl.pendingKick = null;                  // tackled mid wind-up
        else { k.t -= dt; if (k.t <= 0) { pl.pendingKick = null; k.fn(); } }
      }
      pl.cd -= dt; pl.stun -= pl.flags && pl.flags.unshakeable ? dt * 2 : dt; pl.jockey = false; if (pl.plant > 0) pl.plant -= dt;
      if (!pl.gk && pl.stamina < 0.36 && this.clock > 3600 && !(pl.crampT) && b.owner !== pl && !this.restart && this.r() < dt * 0.004) {
        pl.crampT = this.clock; this.anim(pl, 'cramp'); pl.stun = Math.max(pl.stun, 3.2); pl.vx = pl.vy = 0;
        this.log('cramp', pl.side, pl, `${pl.p.name} is down with cramp.`);
      }
      if (pl.pendingTouch) { const q = pl.pendingTouch; q.t -= dt; if (q.t <= 0) { pl.pendingTouch = null; q.fn(); } }
      if (pl.pendingReact) { const q = pl.pendingReact; q.t -= dt; if (q.t <= 0) { pl.pendingReact = null; if (q.name) { this.anim(pl, q.name); pl.crossed = this.clock + 14; } pl.vx *= 0.2; pl.vy *= 0.2; } }
      if (pl.pendingBurst) {
        const q = pl.pendingBurst; q.t -= dt;
        if (b.owner !== pl) pl.pendingBurst = null;                       // someone else nicked it mid-skill
        else if (q.t <= 0) {
          pl.pendingBurst = null;
          if (q.nutmeg && q.victim) {                                     // through his legs: the ball goes on, the carrier runs round
            const v = q.victim, tx = v.x + this.dirOf(pl.side) * 1.8, ty = v.y;
            b.owner = null; b.last = pl; b.vx = (tx - b.x) * 2.4; b.vy = (ty - b.y) * 2.4; b.vz = 0; pl.nutmegT = this.clock;
          } else if (q.lob && q.victim) {                                  // sombrero: flicked over his head, collected behind him
            const v = q.victim, tx = v.x + this.dirOf(pl.side) * 2.2, ty = v.y, T = 0.75;
            b.owner = null; b.last = pl; b.vx = (tx - b.x) / T; b.vy = (ty - b.y) / T; b.z = 0.3; b.vz = 0.5 * G * T; pl.nutmegT = this.clock;
          }
          pl.rootAct = null; pl.vx = q.vx; pl.vy = q.vy; if (q.boost) pl.boost = q.boost; pl.cd = 0.15;
        }
      }
      if (this.pad && this.pad.drive(pl, dt)) continue;          // the player you control
      let tx, ty, urgency = 0.75;
      const R = this.restart;
      if (R && R.kind === 'kickoff') { [tx, ty] = this.kickoffSpot(pl, R.side); urgency = (pl.x - LEN / 2) * this.dirOf(pl.side) > 0 ? 1 : 0.9; }
      else if (this.pendingGoal) {
        const pg = this.pendingGoal;
        const sc = pg.scorer, mobbing = sc && pl.side === pg.side && sc.side === pg.side && !pl.gk && pg.t > 1.8 && hyp(pl.x - sc.x, pl.y - sc.y) < 22;
        if (pl === sc) { const run = pg.t0 - pg.t < 0.5; tx = pl.x + pl.vx * (run ? 0.4 : 0); ty = pl.y + pl.vy * (run ? 0.4 : 0); urgency = run ? 0.5 : 0.2; }   // he pulls up into his celebration pose
        else if (mobbing) {                                   // team-mates sprint over to mob the scorer
          const k = (pl.p.id % 6) / 6 * Math.PI * 2;
          tx = sc.x + Math.cos(k) * 1.3; ty = sc.y + Math.sin(k) * 1.0; urgency = 1;
        }
        else { [tx, ty] = this.kickoffSpot(pl, 1 - pg.side); urgency = 0.9; }
      }
      else if (R && pl === R.taker) { [tx, ty] = this.takerSpot(R); urgency = 0.85; }
      else if (R && R.kind !== 'kickoff' && this.setPieceSpot(pl, R)) { [tx, ty] = this.setPieceSpot(pl, R); urgency = 0.7; }
      else if (b.owner === pl) {
        // no stand-offs: a carrier stood still with a man on him plays (pass, take him on, or turn away) within a beat
        { const [o, od] = this.nearestOpp(pl); const still = od < 2.6 && hyp(pl.vx, pl.vy) < 1.3 && !pl.pendingKick && !(pl.plant > 0);
          pl.stallT = still ? (pl.stallT || 0) + dt : 0;
          if (pl.stallT > 0.9 && pl.cd > 0.1) pl.cd = 0.1;
          // still stood off after that: he drives at goal past his man (the jockeying defender has to engage)
          if (pl.stallT > 1.6 && o) { const ax = pl.x - o.x, ay = pl.y - o.y, al = hyp(ax, ay) || 1, d = this.dirOf(pl.side); pl.dribble = [d * 0.75 + ax / al * 0.25, (ay / al) * 0.6 + (WID / 2 - pl.y) / WID]; pl.boost = { k: 1.15, t: 0.8 }; pl.stallT = 0; pl.cd = 0.5; } }
        if (pl.cd <= 0) { this.decide(pl); }
        if (b.owner === pl) {
          const dv = pl.dribble || [this.dirOf(pl.side), 0];
          tx = pl.x + dv[0] * 6; ty = pl.y + dv[1] * 6; urgency = 0.8 + pl.s.dribble / 500;
        } else { [tx, ty] = this.shape(pl, b.x, b.y, true); }
      } else if (pl.gk) {
        [tx, ty] = this.shape(pl, b.x, b.y, false);
        const s = b.shot;
        if (s && s.by.side !== pl.side && !s.decided) this.keeperReact(pl);
        if (s && s.plan && s.plan.gk === pl) {
          tx = s.plan.dx; ty = s.plan.dy; urgency = 1.25;
          // still on his feet and the ball is heading past him (a curler, a deflection, a late read): go for it now
          if (!pl.diveFly && !pl.pendingDive && !s.plan.done && Math.abs(b.vx) > 3) {
            const tK = (pl.x - b.x) / b.vx, yK = b.y + b.vy * tK;
            if (tK > 0.1 && tK < 0.9 && Math.abs(yK - pl.y) > 1.0 && Math.abs(yK - pl.y) < 4.5) {
              pl.diveDir = Math.sign(yK - pl.y); pl.diveHigh = b.z + b.vz * tK - 0.5 * G * tK * tK > 1.3; pl.flying = Math.abs(yK - pl.y) > 2.3;
              const now = this.rt || 0, lead = Math.min(tK, 0.42), to = clamp(yK - pl.diveDir * 0.35, WID / 2 - GOAL_W / 2 - 0.6, WID / 2 + GOAL_W / 2 + 0.6);
              pl.pendingDive = { at: now + Math.max(0, tK - lead), arrive: now + tK, tx: pl.x, ty: to };
            }
          }
        }
        else if (b.owner && b.owner.side !== pl.side && !s) {
          // one-on-one: the carrier is clear of defenders and bearing down on goal -> come out and narrow the angle
          const og = this.ownGoalX(pl.side), cdist = hyp(b.owner.x - og, b.owner.y - WID / 2);
          const covered = this.mates(pl).some(m => !m.gk && hyp(m.x - b.owner.x, m.y - b.owner.y) < 3.5 && Math.abs(m.x - og) < Math.abs(b.owner.x - og));
          if (cdist < 18 && !covered) {
            const k = clamp(1 - cdist / 20, 0.15, 0.6) * (0.7 + (pl.s.position || 60) / 300);
            tx = og + (b.owner.x - og) * k; ty = WID / 2 + (b.owner.y - WID / 2) * k; urgency = 1.1;
            if (hyp(pl.x - b.owner.x, pl.y - b.owner.y) < 1.4 && pl.cd <= 0 && this.r() < 0.04 + (pl.s.block || 60) / 2000) {
              // smother at the feet
              this.anim(pl, 'smother'); pl.cd = 1.2;
              const o = b.owner; b.owner = pl; b.last = pl; b.pass = null; o.stun = 0.5;
              this.log('save', pl.side, pl, `${pl.p.name} smothers it at ${o.p.name}'s feet!`);
            }
          }
        }
        else if (!b.owner && hyp(b.x - pl.x, b.y - pl.y) < 7 && Math.abs(b.x - this.ownGoalX(pl.side)) < BOX_D) { tx = b.x; ty = b.y; urgency = 1; }
        else if (sweep[pl.side]) { tx = b.x + b.vx * 0.25; ty = b.y + b.vy * 0.25; urgency = 1.15; }
        else if (pl.commit && this.clock < pl.commit.until && !b.owner) { tx = b.x + b.vx * 0.3; ty = b.y + b.vy * 0.3; urgency = 1.3; }     // committed: he's coming for it
        else if (pl.commit) pl.commit = null;
      } else if (chasers.has(pl)) {
        const t = hyp(pl.x - b.x, pl.y - b.y) / pl.vmax;
        tx = b.x + b.vx * Math.min(1.2, t) * 0.7; ty = b.y + b.vy * Math.min(1.2, t) * 0.7; urgency = 1;
      } else if (pressers.has(pl)) {
        const gx = this.ownGoalX(pl.side);
        const first = [...pressers][0] === pl;
        if (first) { tx = b.x; ty = b.y; urgency = b.owner && b.owner.pressTrig ? 1.1 : 0.95;
          const dp = hyp(pl.x - b.x, pl.y - b.y);
          if (dp > 2.6 && dp < 5.5 && !pl.rootAct && (!pl.pressAnimT || this.rt - pl.pressAnimT > 10) && this.r() < 0.06) { pl.pressAnimT = this.rt; pl.face = [b.x - pl.x, b.y - pl.y]; this.anim(pl, 'press_close_down'); }
          else if (dp < 2.4 && b.owner && b.owner.stallT > 0.4 && (!pl.pressAnimT || this.rt - pl.pressAnimT > 6)) { pl.pressAnimT = this.rt; pl.face = [b.x - pl.x, b.y - pl.y]; this.anim(pl, 'jockey_pressure'); } }
        else {
          const c = b.owner, outlet = c ? this.mates(c).filter(m => !m.gk && m !== c).sort((p, q) => hyp(p.x - c.x, p.y - c.y) - hyp(q.x - c.x, q.y - c.y))[0] : null;
          if (outlet) { tx = c.x + (outlet.x - c.x) * 0.45; ty = c.y + (outlet.y - c.y) * 0.45; } else { tx = b.x + (gx - b.x) * 0.25; ty = b.y + (WID / 2 - b.y) * 0.25; }
          urgency = c && c.pressTrig ? 1.0 : 0.82;
        }
        pl.jockey = true;
      } else {
        const att = pl.side === attSide;
        [tx, ty] = this.shape(pl, b.x, b.y, att);
        if (att && b.owner && b.owner !== pl && !pl.gk) [tx, ty] = this.findSpace(pl, tx, ty, b.owner);
        if (att && b.owner && b.owner !== pl && !pl.gk && hyp(pl.vx, pl.vy) < 1.4 && !(pl.callT > this.clock - 90) && this.r() < dt * 0.25) {
          const dc = hyp(pl.x - b.owner.x, pl.y - b.owner.y), [, open] = this.nearestOpp(pl);
          if (dc > 8 && dc < 26 && open > 5) { pl.callT = this.clock; this.anim(pl, 'call'); }
        }
        // pass and move: after giving it, run into space past the receiver
        if (att && pl.moveOn && pl.moveOn.until > this.clock && b.owner && b.owner !== pl) { tx = pl.moveOn.tx; ty = pl.moveOn.ty; urgency = Math.max(urgency, 1.0); }
        else if (pl.moveOn && pl.moveOn.until <= this.clock) pl.moveOn = null;
        // overlap: a full-back bombs on outside a team-mate who has it on his flank in the attacking half
        if (att && b.owner && b.owner !== pl && ROLE_GROUP[pl.role] === 'DF' && !pl.moveOn) {
          const c = b.owner, dd = this.dirOf(pl.side), sameFlank = Math.abs(c.y - pl.y) < 12 && (c.y < WID * 0.33 || c.y > WID * 0.67);
          const adv = (c.x - this.ownGoalX(pl.side)) * dd > LEN * 0.5;
          const isWide = Math.abs(pl.fx - 0.5) > 0.3;
          if (sameFlank && adv && isWide && this.mates(pl).filter(m => ROLE_GROUP[m.role] === 'DF' && !m.gk).length > 1) {
            tx = clamp(c.x + dd * 8, 3, LEN - 3); ty = c.y < WID / 2 ? 2.5 : WID - 2.5; urgency = 1.0; pl.overlap = true;
          } else pl.overlap = false;
        }
        // the support triangle: the two nearest team-mates offer a safe square ball and a forward diagonal in an open lane
        if (att && b.owner && b.owner !== pl && !pl.gk && b.owner.side === pl.side) {
          const slot = this.supportSlot(pl, b.owner);
          if (slot) { tx = tx * 0.3 + slot[0] * 0.7; ty = ty * 0.3 + slot[1] * 0.7; urgency = Math.max(urgency, 0.9); }
        }
        // forwards make runs when a teammate has it in the middle third
        if (att && b.owner && b.owner !== pl && pl.fy > 0.6) {
          const lastDef = this.players.filter(o => o.side !== pl.side && !o.gk).map(o => (o.x - this.goalX(pl.side)) * -this.dirOf(pl.side)).sort((a, c) => a - c)[0];
          // forwards play on the shoulder of the last defender; timing is imperfect (better attackers mistime less)
          const slip = ((pl.p.id * 37 + Math.floor(this.clock / 20)) % 10) / 10 - 0.75 + (75 - pl.s.offense) / 120;
          const lineX = this.goalX(pl.side) - this.dirOf(pl.side) * ((lastDef || 20) - (slip > 0 ? slip * 6 : slip * 1.6));
          // strikers sit on the line; wide forwards and attacking mids a few metres off it
          const off = pl.fy > 0.78 ? 0 : 4;
          const target = lineX - this.dirOf(pl.side) * off;
          const carrierAhead = (b.owner.x - target) * this.dirOf(pl.side) > -26;        // only once we're building up
          if (carrierAhead) tx = target;
        }
        // speed skill: explode into the space behind the defence when a team-mate has the ball
        if (att && b.owner && b.owner !== pl && !pl.gk && pl.fy > 0.4) {
          if (pl.dash) { pl.dash.t -= dt; if (pl.dash.t <= 0) pl.dash = null; }
          else if (this.abType(pl, 'speed') && !(pl.dashT > this.clock) && this.r() < dt * 0.12) {
            const dd = this.dirOf(pl.side), tx0 = clamp(pl.x + dd * 16, 3, LEN - 3), ty0 = clamp(pl.y + (WID / 2 - pl.y) * 0.25, 3, WID - 3);
            let open = 9; for (const o of this.opps(pl)) open = Math.min(open, hyp(o.x - tx0, o.y - ty0));
            if (open > 4.5) {
              pl.dash = { t: 2.6, tx: tx0, ty: ty0 }; pl.dashT = this.clock + 420; pl.boost = { k: 1.22, t: 2.6 }; this.anim(pl, 'dash');
              this.log('dash', pl.side, pl, this.say(`${pl.p.name} bursts forward!`, `${pl.p.name} hits the afterburners!`), { zone: [tx0, ty0] });
            }
          }
          if (pl.dash) { tx = pl.dash.tx; ty = pl.dash.ty; urgency = 1.05; }
        } else if (pl.dash) pl.dash = null;
        // mark the nearest attacker in my zone when defending
        if (!att) {
          let mk = this.markOf(pl, tx, ty);
          // midfielders screen in front of the back line: they don't drop into it to mark (the defenders have those men)
          if (ROLE_GROUP[pl.role] !== 'DF') {
            const og0 = this.ownGoalX(pl.side), dd0 = this.dirOf(pl.side);
            const line = this.players.filter(q => q.side === pl.side && !q.gk && ROLE_GROUP[q.role] === 'DF').map(q => (q.x - og0) * dd0);
            if (line.length) {
              const lineD = line.reduce((x, y) => x + y, 0) / line.length;
              if (mk && (mk.x - og0) * dd0 < lineD + 5) mk = null;
              if ((tx - og0) * dd0 < lineD + 6.5) tx = og0 + dd0 * (lineD + 6.5);
            }
          }
          if (mk) { const gx = this.ownGoalX(pl.side); tx = tx * 0.4 + (mk.x + (gx - mk.x) * 0.08) * 0.6; ty = ty * 0.4 + mk.y * 0.6; }
          // the back line holds a height set by the ball (it only drops when the ball gets close)
          if (ROLE_GROUP[pl.role] === 'DF' && !(mk && hyp(mk.x - pl.x, mk.y - pl.y) < 4)) {
            // hold one line: step up and drop together (each defender's depth leans to the line's median)
            const og0 = this.ownGoalX(pl.side), dd0 = this.dirOf(pl.side);
            const line = this.players.filter(q => q.side === pl.side && !q.gk && ROLE_GROUP[q.role] === 'DF').map(q => (q.x - og0) * dd0).sort((p, q) => p - q);
            if (line.length > 1) { const med = line[line.length >> 1], mine = (tx - og0) * dd0; tx = og0 + dd0 * (mine * 0.45 + med * 0.55); }
          }
          if (ROLE_GROUP[pl.role] === 'DF') {
            const og = this.ownGoalX(pl.side), dd = this.dirOf(pl.side);
            const ballDepth = (b.x - og) * dd, hold = clamp(ballDepth * 0.5 - 2 + this.ment[pl.side] * 3, 7, 26);
            if (ballDepth > hold + 6 && (tx - og) * dd < hold) tx = og + dd * hold;
          }
          // the cover defender sits goal-side of the deepest attacker (there is no offside to rely on)
          if (cover[pl.side] === pl && deep[pl.side]) {
            const o = deep[pl.side], og = this.ownGoalX(pl.side);
            tx = o.x + (og - o.x) * 0.12 + (og > LEN / 2 ? 1.2 : -1.2); ty = o.y + (WID / 2 - o.y) * 0.25;
          }
        }
        urgency = 0.55;
      }
      pl.tx = tx; pl.ty = ty;
      this.move(pl, dt, urgency);
    }
    this.separate(dt);
    this.stepBall(dt);
    if (!this.restart && !this.pendingGoal && !b.dead) { this.resolveSave(); this.tackles(dt); this.controls(); }
  }

  move(pl, dt, urgency) {
    // a dive waiting for its moment: launch it so the contact frame lands on the ball's arrival
    const PD = pl.pendingDive;
    if (PD && (this.rt || 0) >= PD.at) {
      pl.pendingDive = null;
      if (!this.restart) {
        const left = Math.max(0.12, PD.arrive - this.rt);
        pl.actLead = left; this.anim(pl, 'dive');
        pl.diveFly = { t0: this.rt, dur: left, fx: pl.x, fy: pl.y, tx: PD.tx, ty: PD.ty, land: this.rt + left + 0.5 };
      }
    }
    // root motion from the art: the body travels exactly as the animation draws it, nothing else moves him meanwhile
    const RA = pl.rootAct;
    if (RA && !pl.lunge && !pl.diveFly) {
      if (this.restart && !this.restart.taker) { pl.rootAct = null; }
      else {
        let rem = dt * 1000 * RA.rate, mx = 0, my = 0;
        while (rem > 0 && RA.f < RA.RM.d.length) {
          const fd = RA.RM.d[RA.f], take = Math.min(rem, fd - RA.ft), k = take / fd, r = RA.RM.r[RA.f] || [0, 0];
          // forward along the facing, right = 90 degrees clockwise on screen (y down)
          mx += (r[0] * RA.c - r[1] * RA.s) * k; my += (r[0] * RA.s + r[1] * RA.c) * k;
          RA.ft += take; rem -= take; if (RA.ft >= fd - 1e-6) { RA.f++; RA.ft = 0; }
        }
        pl.x = clamp(pl.x + mx, -2, LEN + 2); pl.y = clamp(pl.y + my, -2, WID + 2);
        pl.vx = mx / Math.max(dt, 1e-4); pl.vy = my / Math.max(dt, 1e-4);
        if (RA.f >= RA.RM.d.length) { pl.rootAct = null; pl.vx *= 0.3; pl.vy *= 0.3; }
        return;
      }
    }
    // a challenge's step-in: carried to where his boot meets the ball on the contact frame
    const LU = pl.lunge;
    if (LU) {
      const u = clamp(((this.rt || 0) - LU.t0) / LU.dur, 0, 1), e = u * u * (3 - 2 * u);
      const nx = LU.fx + (LU.tx - LU.fx) * e, ny = LU.fy + (LU.ty - LU.fy) * e;
      pl.vx = (nx - pl.x) / Math.max(dt, 1e-4); pl.vy = (ny - pl.y) / Math.max(dt, 1e-4); pl.x = nx; pl.y = ny;
      if (u >= 1) { pl.lunge = null; pl.vx *= 0.2; pl.vy *= 0.2; }
      return;
    }
    // keeper in flight: follow the dive arc, nothing else moves him until he lands
    const F = pl.diveFly;
    if (F) {
      if (this.rt > F.land || this.restart) pl.diveFly = null;
      else {
        const u = clamp((this.rt - F.t0) / F.dur, 0, 1), e = 1 - (1 - u) * (1 - u) * (1 - u);
        const nx = F.fx + (F.tx - F.fx) * e, ny = F.fy + (F.ty - F.fy) * e;
        pl.vx = (nx - pl.x) / Math.max(dt, 1e-4); pl.vy = (ny - pl.y) / Math.max(dt, 1e-4); pl.x = nx; pl.y = ny;
        if (u >= 1) { pl.vx *= 0.2; pl.vy *= 0.2; }
        return;
      }
    }
    if (this.restart || this.pendingGoal) { pl.egoRun = null; pl.forcePass = null; }         // a stoppage ends the run (kick-offs must not wait on him)
    if (pl.egoRun && !pl.egoRun.carry && this.ball.owner !== pl) { if (this.clock < pl.egoRun.until) { pl.tx = pl.egoRun.x; pl.ty = pl.egoRun.y; urgency = 1; } else pl.egoRun = null; }
    const slow = (pl.stun > 0 ? (pl.crossed > this.clock ? 0.12 : 0.35) : 1) * (pl.plant > 0 ? (pl.plantK ?? 0.1) : 1) * (0.84 + 0.16 * pl.stamina);
    // off-ball targets are low-passed (no dithering when the shape shifts every think) and players settle instead of creeping
    const calm = urgency < 0.9 && !(this.ball.owner === pl);
    if (calm) { const k = 1 - Math.exp(-dt / 0.3); pl.stx = (pl.stx ?? pl.tx) + (pl.tx - (pl.stx ?? pl.tx)) * k; pl.sty = (pl.sty ?? pl.ty) + (pl.ty - (pl.sty ?? pl.ty)) * k; }
    else { pl.stx = pl.tx; pl.sty = pl.ty; }
    const dx = pl.stx - pl.x, dy = pl.sty - pl.y, d = hyp(dx, dy);
    if (calm) { if (pl.settled && d < 1.3) { pl.vx *= 0.8; pl.vy *= 0.8; if (hyp(pl.vx, pl.vy) < 0.15) pl.vx = pl.vy = 0; this.drift(pl, dt); return; } pl.settled = d < 0.45; }
    else pl.settled = false;
    if (pl.boost) { pl.boost.t -= dt; if (pl.boost.t <= 0) pl.boost = null; }
    const vmax = pl.vmax * urgency * slow * (this.ball.owner === pl ? 0.86 : 1) * (pl.boost ? pl.boost.k : 1);
    const want = d > 0.05 ? Math.min(vmax, Math.max(d * 2.2, d > 0.6 ? 1.6 : 0)) : 0;   // arrive smoothly, but walk with purpose
    const wx = d > 0.05 ? dx / d * want : 0, wy = d > 0.05 ? dy / d * want : 0;
    // planted players brake hard (a body in a pose must not slide); down on the turf they stop dead
    const ax = wx - pl.vx, ay = wy - pl.vy, al = hyp(ax, ay), amax = pl.acc * dt * (pl.plant > 0 ? (pl.plantK === 0 ? 8 : pl.plantK <= 0.03 ? 10 : pl.plantK <= 0.12 ? 6 : 3.5) : 1);
    if (al > amax) { pl.vx += ax / al * amax; pl.vy += ay / al * amax; } else { pl.vx = wx; pl.vy = wy; }
    pl.x = clamp(pl.x + pl.vx * dt, -2, LEN + 2); pl.y = clamp(pl.y + pl.vy * dt, -2, WID + 2);
    const v = hyp(pl.vx, pl.vy);
    // wet, snowy or worn ground: a sprinter can lose his footing on a sharp turn
    if (this.slip && v > 5.5 && !pl.gk && pl.plant <= 0 && pl.stun <= 0 && this.r() < this.slip * 0.06 * dt) { this.anim(pl, 'fall'); pl.stun = 0.8; pl.vx *= 0.3; pl.vy *= 0.3; if (this.ball.owner === pl) { this.ball.owner = null; this.ball.vx = pl.vx + this.r.norm(0, 1.5); this.ball.vy = pl.vy + this.r.norm(0, 1.5); } this.log('slip', pl.side, pl, this.say(`${pl.p.name} loses his footing!`, `${pl.p.name} slips on the ${this.weather.snow ? 'snow' : this.weather.rain ? 'wet grass' : 'bumpy pitch'}!`)); }
    pl.stamina = clamp(pl.stamina - (pl.flags && pl.flags.engine ? 0.7 : 1) * (pl.lungs || 1) * (this.tire || 1) * (0.00055 + Math.max(0, v - 4) * 0.00035) * (pl.gk ? 0.3 : 1) * dt * (this.ts || TIME_SCALE) / 12 * (1.12 - pl.s.speed / 600), 0.3, 1);
  }

  // a settled player still moves his position (stamina/clamps) without walking
  drift(pl, dt) {
    pl.x = clamp(pl.x + pl.vx * dt, -2, LEN + 2); pl.y = clamp(pl.y + pl.vy * dt, -2, WID + 2);
  }

  // can this opponent get across to the lane before the ball passes the point nearest him? (0 = no chance .. 1 = he cuts it out)
  cutRisk(o, dd, along) {
    const tb = along / 13;                                       // the ball's time to that point (crisp ground pass)
    const can = Math.max(0, tb - 0.22) * (o.vmax || 7) * 0.8 + 1.0 + (o.stun > 0 ? -2 : 0);
    return clamp((can - dd) / 2.2 + 0.5, 0, 1) * (along < 2 ? 0.5 : 1);
  }
  supportSlot(pl, c) {
    const S = this.sup || (this.sup = [{ t: -1, map: new Map() }, { t: -1, map: new Map() }]), m = S[pl.side];
    if (this.clock - m.t > 2 || m.carrier !== c) {
      m.t = this.clock; m.carrier = c; m.map.clear();
      const dd = this.dirOf(c.side), lat = c.y < WID / 2 ? 1 : -1;            // open side = towards the middle/far touchline
      const open = (x, y) => { let o = 9; for (const q of this.opps(c)) o = Math.min(o, hyp(q.x - x, q.y - y)); return o; };
      const cand = [[c.x - dd * 4, c.y + lat * 8], [c.x - dd * 4, c.y - lat * 8], [c.x + dd * 9, c.y + lat * 9], [c.x + dd * 9, c.y - lat * 7]]
        .map(([x, y]) => [clamp(x, 3, LEN - 3), clamp(y, 3, WID - 3)]).map(p => [p, open(p[0], p[1])]);
      const safe = cand.slice(0, 2).sort((a, b) => b[1] - a[1])[0][0], fwd = cand.slice(2).sort((a, b) => b[1] - a[1])[0][0];
      const mates = this.mates(c).filter(q => !q.gk && q !== c && !q.dash).sort((a, b) => hyp(a.x - c.x, a.y - c.y) - hyp(b.x - c.x, b.y - c.y)).slice(0, 2);
      if (mates[0]) { const [m1, m2] = mates; const near1 = hyp(m1.x - safe[0], m1.y - safe[1]) + (m2 ? hyp(m2.x - fwd[0], m2.y - fwd[1]) : 0), near2 = m2 ? hyp(m2.x - safe[0], m2.y - safe[1]) + hyp(m1.x - fwd[0], m1.y - fwd[1]) : 1e9;
        if (near1 <= near2) { m.map.set(m1, safe); if (m2) m.map.set(m2, fwd); } else { m.map.set(m2, safe); m.map.set(m1, fwd); } }
    }
    return m.map.get(pl) || null;
  }
  // man-marking without doubling up: every few tenths of a second each defending side hands out one attacker per defender
  markOf(pl, tx, ty) {
    const side = pl.side, now = this.clock;
    const M = this.marks || (this.marks = [{ t: -1, map: new Map() }, { t: -1, map: new Map() }]);
    const m = M[side];
    if (now - m.t > 3) {
      m.t = now; m.map.clear();
      const defs = this.players.filter(p => p.side === side && !p.gk), atts = this.players.filter(p => p.side !== side && !p.gk);
      const pairs = [];
      for (const dp of defs) { const [sx0, sy0] = dp.mkHome || [dp.x, dp.y]; for (const o of atts) pairs.push([hyp(o.x - sx0, o.y - sy0), dp, o]); }
      pairs.sort((a, c) => a[0] - c[0]);
      const usedD = new Set(), usedA = new Set();
      for (const [dd, dp, o] of pairs) { if (dd > 10 || usedD.has(dp) || usedA.has(o)) continue; usedD.add(dp); usedA.add(o); m.map.set(dp, o); }
    }
    pl.mkHome = [tx, ty];
    return m.map.get(pl) || null;
  }
  separate(dt) {
    // spacing is judged on screen (16 px per metre across, 12 down, sprites are tall): bodies never stand inside each other
    const P = this.players;
    for (let i = 0; i < P.length; i++) for (let j = i + 1; j < P.length; j++) {
      const a = P[i], c = P[j], dx = c.x - a.x, dy = c.y - a.y;
      // a body is ~16 px wide on screen: side by side they need a body's width, one behind the other a little less
      const ex = dx * 16, ey = dy * 15, ds = Math.sqrt(ex * ex + ey * ey);
      const bl = this.ball, far = hyp(a.x - bl.x, a.y - bl.y) > 9 && hyp(c.x - bl.x, c.y - bl.y) > 9;
      const duel = a.lunge || c.lunge || a.diveFly || c.diveFly;                     // a lunge or dive is allowed to close in
      const min = a.side === c.side ? (far ? 44 : 26) : (a.stun > 0 || c.stun > 0 ? 17 : 19);   // team-mates away from the ball keep their distance
      if (ds < min && ds > 1e-4) {
        const k = (min - ds) / ds / 2;
        a.x -= dx * k; a.y -= dy * k; c.x += dx * k; c.y += dy * k;
      } else if (ds <= 1e-4) { a.x -= 0.3; c.x += 0.3; }
    }
  }


  // the header animation starts BEFORE the ball arrives, timed so the head meets it on the contact frame
  headerAnticipate() {
    const b = this.ball;
    if (b.owner || b.z < 0.6 || this.restart) return;
    const v2 = b.vx * b.vx + b.vy * b.vy; if (v2 < 4) return;
    let best = null, bt = 0.6;
    for (const pl of this.players) {
      if (pl.gk || pl.stun > 0 || pl.plant > 0 || (pl.headAnt && this.rt - pl.headAnt < 1.0) || b.last === pl) continue;
      const t = ((pl.x - b.x) * b.vx + (pl.y - b.y) * b.vy) / v2;
      if (t < 0.14 || t > bt) continue;
      const lx = b.x + b.vx * t - pl.x, ly = b.y + b.vy * t - pl.y, z = b.z + b.vz * t - 0.5 * G * t * t;
      if (hyp(lx, ly) > 0.85 || z < 1.3 || z > 2.45) continue;
      bt = t; best = pl;
    }
    if (!best) return;
    const gx = this.goalX(best.side), inBox = Math.abs(best.x - gx) < BOX_D && Math.abs(best.y - WID / 2) < BOX_HW - 2, ours = b.last && b.last.side === best.side;
    let rival = null, rd = 1.6;
    for (const o of this.players) if (o.side !== best.side && !o.gk && !(o.stun > 0)) { const d = hyp(o.x - best.x, o.y - best.y); if (d < rd) { rd = d; rival = o; } }
    best.headAnt = this.rt; best.actLead = bt;
    best.face = [b.vx ? -b.vx : 1, -b.vy];
    // a challenger coming in from the side makes it a side-on aerial duel; a ball dropping over his shoulder from
    // behind (a team-mate's long ball, him facing up-field) is helped on with the back of the head
    const sideOn = rival && Math.abs(((rival.x - best.x) * b.vx + (rival.y - best.y) * b.vy) / ((Math.hypot(b.vx, b.vy) || 1) * (hyp(rival.x - best.x, rival.y - best.y) || 1))) < 0.5;
    const fromBehind = !rival && ours && !inBox && b.vx * this.dirOf(best.side) > 2 && this.r() < 0.6;
    if (fromBehind) best.face = [this.dirOf(best.side), 0];
    this.anim(best, rival ? (sideOn ? 'aerial_side_win' : 'aerial_win') : fromBehind ? 'header_back' : ours && !inBox ? 'flick_on' : inBox && ours ? (this.r() < 0.4 ? 'header_down' : 'header_attack') : 'header_defend');
    best.headAntName = best.act;
  }
  headers() {
    const b = this.ball;
    this.headerAnticipate();
    if (b.owner || b.z < 1.3 || b.z > 2.5 || b.vz > 2) return;
    let best = null, bd = 1e9;
    const bsp = hyp(b.vx, b.vy) || 1;
    for (const pl of this.players) {
      if (pl.gk || pl.stun > 0 || (b.last === pl && pl.cd > 0)) continue;
      const d = hyp(pl.x - b.x, pl.y - b.y);
      const reach = 0.9 + (pl.s.speed + pl.s.defense) / 600;
      if (d >= reach || d >= bd) continue;
      // the ball must be coming at the player (he can see it) ...
      const tx = (pl.x - b.x) / (d || 1), ty = (pl.y - b.y) / (d || 1);
      if ((b.vx * tx + b.vy * ty) / bsp < 0.15 && d > 0.35) continue;
      // ... and he must not be running away from it
      const ps = hyp(pl.vx, pl.vy);
      if (ps > 1.5 && (pl.vx * -tx + pl.vy * -ty) / ps < -0.2) continue;
      bd = d; best = pl;
    }
    if (!best) return;
    best.face = [b.x - best.x, b.y - best.y];
    const gx = this.goalX(best.side), dg = this.dirOf(best.side);
    const inBox = Math.abs(best.x - gx) < BOX_D && Math.abs(best.y - WID / 2) < BOX_HW - 2;
    best.cd = 0.5; b.pass = null;
    const diving = b.z < 1.15 && bd > 1.05;          // a low cross met at full stretch
    const scorp = diving && !(inBox && b.last && b.last.side === best.side) && best.s.dribble > 72 && this.r() < 0.3;
    let rival = null, rd = 1.6;
    for (const o of this.players) if (o.side !== best.side && !o.gk && !(o.stun > 0)) { const d = hyp(o.x - best.x, o.y - best.y); if (d < rd) { rd = d; rival = o; } }
    const pre = best.headAnt && this.rt - best.headAnt < 0.75;       // already rising for it (anticipated): keep that animation
    if (pre && !diving) { if (rival && /aerial_(side_)?win/.test(best.headAntName || '')) { rival.face = [b.x - rival.x, b.y - rival.y]; this.anim(rival, best.headAntName === 'aerial_side_win' ? 'aerial_side_lose' : 'aerial_lose'); rival.stun = Math.max(rival.stun, 0.7); } }
    else if (rival && !diving) {                           // they both go up: the winner rises higher, the loser is bumped
      rival.face = [b.x - rival.x, b.y - rival.y];
      this.anim(best, 'aerial_win'); this.anim(rival, 'aerial_lose'); rival.stun = Math.max(rival.stun, 0.7);
    } else if (!diving && !scorp && b.last && b.last.side === best.side && !inBox) this.anim(best, 'flick_on');                   // flicked on
    else if (scorp) this.anim(best, 'scorpion_clear'); else this.anim(best, diving ? (inBox && b.last && b.last.side === best.side ? 'diving_header' : 'diving_clear') : inBox && b.last && b.last.side === best.side ? 'header_attack' : 'header_defend');
    if (inBox && b.last && b.last.side === best.side) {
      // attacking header at goal
      const ty = WID / 2 + (this.r() - 0.5) * (GOAL_W - 1), aim = Math.atan2(ty - b.y, gx - b.x) + ((1 - best.s.shoot / 100) * 0.3 + 0.06) * this.r.norm(0, 1);
      const sp = 11 + best.s.shoot / 12;
      b.vx = Math.cos(aim) * sp; b.vy = Math.sin(aim) * sp; b.vz = -1 + this.r() * 2.5;
      b.shot = { by: best, assist: b.last !== best ? b.last : null, t: this.clock };
      b.last = best; this.stats.shots[best.side]++;
      const hm = this.unlocked(best, 'shots').find(m => m === 'diving_header' || m === 'header_power');
      this.log('shot', best.side, best, `${best.p.name} rises for the header!`, { move: hm || null });
      if (hm && this.hlCooldown <= 0 && this.r() < 0.5) this.queueHighlight('shot', best, hm);
      return;
    }
    // defensive / midfield header: back the way it came, always away from our own goal
    let ox = -b.vx / bsp * 0.7 + dg * 0.9, oy = -b.vy / bsp * 0.7 + this.r.norm(0, 0.35);
    const ol = hyp(ox, oy) || 1; ox /= ol; oy /= ol;
    if (ox * dg < 0.35) { ox = dg * 0.6; oy = Math.sign(oy || 1) * 0.8; }
    const sp = 8 + this.r() * 7;
    b.vx = ox * sp; b.vy = oy * sp; b.vz = 3 + this.r() * 4; b.shot = null;
    b.last = best;
    this.log('header', best.side, best, `${best.p.name} heads it away.`);
  }

  controls() {
    const b = this.ball;
    this.headers();
    if (b.owner || b.z > 1.6) return;
    // a pass whistling past a defender just out of reach: he sticks a leg out (and misses)
    if (b.pass && b.pass.by && b.z < 0.5 && hyp(b.vx, b.vy) > 6) for (const o of this.players) {
      if (o.side === b.pass.by.side || o.gk || o.stun > 0 || o.lungeAt === b.pass.t || (this.pad && this.pad.cur === o)) continue;
      const d = hyp(o.x - b.x, o.y - b.y);
      if (d > 0.9 && d < 1.7 && (b.vx * (o.x - b.x) + b.vy * (o.y - b.y)) > 0) { o.lungeAt = b.pass.t; if (this.r() < 0.55) { o.face = [b.x - o.x, b.y - o.y]; this.anim(o, 'block_lunge_pass'); o.stun = 0.35; } }
    }
    const bs = hyp(b.vx, b.vy);
    let best = null, bd = 1e9;
    const plan = b.shot && b.shot.plan;
    const pass = b.pass;
    for (const pl of this.players) {
      if (pl.cd > 0.15 && b.last === pl) continue;
      if (plan && pl === plan.gk) continue;               // the keeper's fate is decided by resolveSave
      if (pl.stun > 0) continue;
      if (pass && pass.untouchable && pl.side !== pass.by.side) continue;
      if (b.shot && b.shot.sss && !pl.gk && pl.side !== b.shot.by.side && b.z > 0.3) continue;   // an SSS shot flies over and through bodies
      const d = hyp(pl.x - b.x, pl.y - b.y);
      // contact volumes that fit the body: a foot's stretch on the ground, the torso for chest/thigh height,
      // a keeper's arms in his box; a locked pass (Kingmaker etc.) still finds its man
      const kbox = pl.gk && Math.abs(b.x - this.ownGoalX(pl.side)) < BOX_D;
      const reach = pass && pass.lockBy === pl ? 1.8 : kbox ? (b.z < 2.2 ? 1.5 : 1.0) : b.z < 0.45 ? 0.82 : b.z < 1.0 ? 0.6 : 0.45;
      if (d < reach && d < bd) { bd = d; best = pl; }
    }
    if (!best) return;
    // a keeper beyond his box can't use his hands: with someone closing in he slides it clear
    if (best.gk && Math.abs(b.x - this.ownGoalX(best.side)) > BOX_D + 0.3 && this.opps(best).some(o => hyp(o.x - b.x, o.y - b.y) < 5)) {
      const dd = this.dirOf(best.side), a = (dd > 0 ? 0 : Math.PI) + (b.y < WID / 2 ? -0.5 : 0.5) + this.r.norm(0, 0.25);
      best.face = [b.x - best.x, b.y - best.y]; this.anim(best, 'gk_sweep');
      b.vx = Math.cos(a) * 16; b.vy = Math.sin(a) * 16; b.vz = 2.8; b.last = best; b.pass = null; best.cd = 0.8;
      this.log('clear', best.side, best, this.say(`${best.p.name} races out and slides it clear!`, `Sweeper-keeper! ${best.p.name} clears outside his box.`));
      return;
    }
    // fast balls can bounce off
    const skill = best.gk ? (best.s.catch || 60) : (best.s.dribble * 0.5 + best.s.pass * 0.5);
    if (bs > 14 && this.r() > skill / 140) { b.vx *= -0.3; b.vy *= -0.3; b.last = best; best.cd = 0.3; return; }
    const prev = b.last;
    // offside: an attacker who was beyond the line when the pass was played becomes involved
    if (false && b.pass && b.pass.offside) {                 // offside removed for 8v8
      this.log('offside', best.side, best, this.say(`Flag up! ${best.p.name} is offside.`, `${best.p.name} strayed offside.`, `Offside against ${best.p.name}.`));
      this.setRestart('freekick', 1 - best.side, best.x, best.y);
      return;
    }
    if (b.shot && best.side !== b.shot.by.side && bs > 12 && this.r() < 0.55) {
      this.log('block', best.side, best, `Blocked by ${best.p.name}!`);
      const a = Math.atan2(b.vy, b.vx) + Math.PI + this.r.norm(0, 1.1);
      b.vx = Math.cos(a) * bs * 0.35; b.vy = Math.sin(a) * bs * 0.35; b.vz = 1 + this.r() * 3; b.last = best; b.shot = null; best.cd = 0.4;
      return;
    }
    if (prev && prev.side === best.side && b.pass) { this.gainSpirit(prev, 2.5); this.gainSpirit(best, 1.5); }
    if (prev && prev.side !== best.side && b.pass && !best.gk) {
      this.log('intercept', best.side, best, this.say(`${best.p.name} intercepts.`, `${best.p.name} reads it and steps in.`, `Cut out by ${best.p.name}.`));
    }
    if (!best.gk) {
      const intercepting = prev && prev.side !== best.side && b.pass;
      if (b.z > 0.7) this.anim(best, 'chest');
      else if (intercepting && bd > 1.35) this.anim(best, 'flying_intercept');
      else if (intercepting && bd > 0.75) this.anim(best, bd > 0.85 && b.z < 0.4 && this.r() < 0.5 ? 'int_dive' : 'intercept');
      else if (hyp(best.vx, best.vy) < 3 && (b.vx * this.dirOf(best.side)) < -2 && this.nearestOpp(best)[1] < 3.5) this.anim(best, 'turn_touch');   // back to goal, man on: turn him
      else if (!intercepting && b.z < 0.4 && hyp(best.vx, best.vy) > 2.2 && (b.vx * best.vx + b.vy * best.vy) < 0 && this.r() < 0.45) { best.face = [best.vx, best.vy]; this.anim(best, 'outside_run'); }   // cushioned with the outside of the boot, in stride
      else if (!intercepting && b.z < 0.4 && hyp(best.vx, best.vy) > 1.8 && hyp(best.vx, best.vy) < 5.5 && b.vx * this.dirOf(best.side) > 1.5 && best.vx * this.dirOf(best.side) > 0.8 && this.r() < 0.55) { best.face = [best.vx, best.vy]; this.anim(best, 'half_turn'); }   // on the half-turn, in stride
      else if (!intercepting && bd > 0.62 && b.z < 0.4 && (b.vx * (b.x - best.x) + b.vy * (b.y - best.y)) > 0.5 * bs * bd && bs > 2) { best.face = [b.x - best.x, b.y - best.y]; this.anim(best, 'ball_chase_stretch'); }   // it was running away from him: a long leg
      else if (!intercepting && b.z < 0.4 && bs < 6.5 && bs > 1.2 && (b.vx * (best.x - b.x) + b.vy * (best.y - b.y)) > 0 && (best.vx * (b.x - best.x) + best.vy * (b.y - best.y)) > 1.2 * bd && this.r() < 0.6) { best.face = [b.x - best.x, b.y - best.y]; this.anim(best, 'come_back_receive'); }   // under-hit: he checks back for it
      else if (bs > 7 && hyp(best.vx, best.vy) < 2.6) this.anim(best, 'trap');                 // a running receiver takes it in stride (the dribble cycle)
    }
    b.owner = best; b.last = best; b.pass = null; b.shot = null; best.cd = 0.45 + this.r() * 0.55 - (best.s.pass + best.s.dribble) / 1000; best.dribble = null;
  }

  tackles(dt) {
    const b = this.ball, o = b.owner;
    if (!o || o.gk) return;
    for (const pl of this.opps(o)) {
      if (pl.gk || pl.cd > 0 || pl.stun > 0) continue;
      if (this.pad && this.pad.cur === pl) continue;                // you make your own challenges
      const d = hyp(pl.x - o.x, pl.y - o.y);
      if (d > 1.25) continue;
      pl.cd = 0.55;
      if (this.foulCheck(pl, o, d)) return;
      // abilities: the carrier's dribble ability against the tackler's defensive one
      const oAb = this.r() < 0.55 ? this.ready(o, 'dribble') : null, dAb = this.r() < 0.45 ? this.ready(pl, 'defend') : null;
      let p = clamp(0.32 + (pl.s.defense - o.s.dribble) / 110 + (o.s.speed < pl.s.speed ? 0.05 : 0), 0.08, 0.8);
      if (o.gauntlet && this.clock < o.gauntlet.until) p = Math.max(o.gauntlet.sss ? 0.01 : 0.04, p - (o.gauntlet.sss ? 0.7 : o.gauntlet.ego ? 0.4 : 0.22));
      // Domain: an elite defender's Ego (or SSS) wins the ball outright
      if (!(o.gauntlet && o.gauntlet.sss) && this.domainCheck(pl, o)) p = 0.97;
      if (oAb && dAb) {
        const result = this.clash(o, oAb, pl, dAb);
        this.fireClash(o, oAb, pl, dAb, result, () => this.duel(pl, o, d, result === 'lock', oAb, dAb));
        break;
      }
      if (oAb) { this.spend(o, oAb); const won = oAb.tier === 'B' ? this.r() < p - oAb.fx.evade : false; this.fire(o, oAb, () => this.duel(pl, o, d, won, oAb, null), pl); break; }
      if (dAb) { this.spend(pl, dAb); const won = dAb.tier === 'B' ? this.r() < p + dAb.fx.tackle : true; this.fire(pl, dAb, () => this.duel(pl, o, d, won, null, dAb), o); break; }
      this.duel(pl, o, d, this.r() < p, null, null);
      break;
    }
  }

  duel(pl, o, d, won, oAb, dAb) {
    const b = this.ball;
    if (b.owner !== o) return;                                  // play moved on during a cut-in
    if (won) {
      // the challenge is animated first; the ball is only knocked loose when his boot reaches it on the contact frame,
      // and he steps/lunges in so the boot actually gets there
      const slide = d > 0.9 || this.r() < 0.25;
      const power = dAb && dAb.type === 'power';
      const dive = !power && !slide && Math.abs(o.x - this.goalX(o.side)) < BOX_D && Math.abs(o.y - WID / 2) < BOX_HW && this.r() < 0.18;
      // from behind (the carrier running away from him): a recovery slide; face to face on the ball: a 50/50 block
      const away = (o.vx * (o.x - pl.x) + o.vy * (o.y - pl.y)) > 0.4 * hyp(o.vx, o.vy) * (hyp(o.x - pl.x, o.y - pl.y) || 1);
      const block = !power && !slide && !away && hyp(o.vx, o.vy) > 1 && this.r() < 0.35;
      const an = power ? 'shoulder' : slide ? (away ? 'chase_slide' : 'slide_tackle') : block ? 'block_tackle' : 'poke';
      if (block) { o.face = [pl.x - o.x, pl.y - o.y]; this.anim(o, 'block_tackle'); }
      const lead = power ? 0.22 : slide ? 0.3 : 0.24, reach = slide ? 1.1 : power ? 0.45 : 0.75;
      const dx = b.x - pl.x, dy = b.y - pl.y, dl = Math.hypot(dx, dy) || 1;
      if (dl > reach) pl.lunge = { t0: this.rt || 0, dur: lead, fx: pl.x, fy: pl.y, tx: pl.x + dx / dl * (dl - reach), ty: pl.y + dy / dl * (dl - reach) };
      pl.face = [dx, dy]; pl.actLead = lead; this.anim(pl, an);
      o.cd = Math.max(o.cd, lead + 0.1); pl.cd = lead + 0.5;
      pl.pendingTouch = { t: lead, fn: () => {
        if (b.owner !== o) return;
        b.owner = null; b.last = pl;
        const ang = Math.atan2(o.y - pl.y, o.x - pl.x) + this.r.norm(0, 1.1), kn = 3.5 + this.r() * 4.5;
        b.vx = Math.cos(ang) * kn + pl.vx * 0.3; b.vy = Math.sin(ang) * kn + pl.vy * 0.3;
        o.stun = 0.6; o.cd = 0.6;
        if (power) { if (this.r() < 0.4) { this.anim(o, 'fall'); o.stun = 1.45; } }
        else if (slide) { pl.stun = 0.75; if (this.r() < 0.5) { this.anim(o, 'fall'); o.stun = 1.45; } }
        else if (dive) { this.anim(o, 'sim_dive'); o.stun = 1.6; this.log('appeal', o.side, o, this.say(`${o.p.name} goes down — nothing given!`, `${o.p.name} appeals for a penalty, the ref waves it away.`)); }
      } };
      this.gainSpirit(pl, 8);
      this.log('tackle', pl.side, pl, dAb ? `${pl.p.name} wins it with ${dAb.name}!` : this.say(`${pl.p.name} wins the ball from ${o.p.name}.`, `Superb tackle by ${pl.p.name}!`, `${pl.p.name} dispossesses ${o.p.name}.`, `${o.p.name} is stopped by ${pl.p.name}.`));
    } else {
      // beaten: a skill leaves him dazed, ankles gone; a plain dribble just gets past
      const skill = !!oAb || (o.gauntlet && this.clock < o.gauntlet.until);
      // a gauntlet's 2nd+ victim or an A/S skill breaks ankles: he ends up on the turf
      const brk = skill && ((o.gauntlet && this.clock < o.gauntlet.until && o.gauntlet.beaten >= 1) || (oAb && oAb.tier !== 'B'));
      // the skill the carrier actually performs (what the commentary will name)
      const t = oAb ? oAb.type : ['tech', 'read', 'power', 'speed'][Math.floor(this.r() * 4)];
      const rr = this.r();
      const egoG = o.gauntlet && o.gauntlet.ego && this.clock < o.gauntlet.until;
      const sk = egoG ? 'ego_gauntlet_cut' : oAb && oAb.move ? nesMoveFor(oAb.move, 'dribbles') : {
        tech: rr < 0.2 ? 'stepover' : rr < 0.36 ? 'nutmeg' : rr < 0.5 ? 'la_croqueta' : rr < 0.62 ? 'sombrero_flick' : rr < 0.74 ? 'ball_roll' : rr < 0.86 ? 'drag_back' : 'phantom_step',
        read: rr < 0.45 ? 'crossover' : rr < 0.7 ? 'fake_shot' : 'heel_chop',
        power: rr < 0.4 ? 'cruyff' : rr < 0.7 ? 'scoop_turn' : 'drag_back',
        speed: rr < 0.5 ? 'burst_cut' : 'burst_cut_R' }[t];
      const ST = (this.skillT && this.skillT[sk]) || (egoG ? { beat: 0.22, total: 0.55 } : { beat: 0.42, total: 0.8 });
      // an awakened gauntlet spins defenders round or leaves them reaching at thin air
      const victimOf = { nutmeg: 'nutmegged', sombrero_flick: 'sombreroed', elastico: 'elastico_fall' };
      const react = egoG ? (this.r() < 0.5 ? 'spun' : 'left_behind') : brk ? 'ankle_break' : skill && victimOf[sk] ? victimOf[sk] : skill ? 'crossed' : null;
      const dd = this.dirOf(o.side), lat = Math.sign(o.y - pl.y) || 1;
      const stunAfter = brk ? 1.75 : skill ? 1.15 : 0.7;
      pl.cd = ST.beat + stunAfter; pl.crossed = 0;
      pl.vx *= 0.2; pl.vy *= 0.2;
      const burst = { vx: dd * 4.2, vy: lat * 2.2, boost: skill ? { k: 1.3, t: 0.9 } : oAb && oAb.fx.sprint ? { k: oAb.fx.sprint, t: 1.2 } : null, nutmeg: sk === 'nutmeg', lob: sk === 'sombrero_flick', victim: pl };
      if (this.afterCut) {
        // the close-up already showed the skill: he comes back on screen through, the defender dazed
        pl.stun = stunAfter; pl.crossed = skill ? this.clock + 14 : 0; this.anim(pl, react || 'whiff');
        o.x = clamp(pl.x + dd * 1.4, 1, LEN - 1); o.y = clamp(pl.y + lat * 0.7, 1, WID - 1); b.x = o.x + dd * 0.5; b.y = o.y;
        o.vx = burst.vx; o.vy = burst.vy; if (burst.boost) o.boost = burst.boost;
      } else {
        // 1) the defender commits (lunge or slide), 2) the carrier does the skill on him, 3) at the skill's beat he goes, 4) the carrier bursts away
        // played a touch quicker than the art's base speed, and from his stride: a skill is a sharp thing
        const SR = egoG ? 1 : 1.25, beat = ST.beat / SR;
        pl.stun = beat + stunAfter;
        this.anim(pl, !skill && this.r() < 0.3 ? 'slide_tackle' : 'whiff');
        pl.pendingReact = { t: Math.max(0.05, beat - 0.1), name: react, crossed: skill };
        o.skillFace = [burst.vx, burst.vy]; o.vx *= 0.7; o.vy *= 0.7; o.fromStart = true; o.skillRate = SR; this.anim(o, 'nes:' + sk); o.plant = beat; o.plantK = 0.15; o.cd = beat + 0.1; o.dribble = null;
        o.pendingBurst = { t: beat, ...burst };
      }
      if (o.gauntlet && this.clock < o.gauntlet.until) { o.gauntlet.beaten++; this.log('beaten', o.side, o, o.gauntlet.beaten >= 2 ? `${o.p.name} beats ${o.gauntlet.beaten} in a row!` : `${pl.p.name} is left for dead!`, { victim: pl.p.id, count: o.gauntlet.beaten }); }
      else if (skill) this.log('beaten', o.side, o, `${pl.p.name}'s ankles are gone!`, { victim: pl.p.id, count: 1 });
      this.gainSpirit(o, 6);
      const skName = SKILL_NAME[sk] || sk.replace(/_/g, ' ');
      if (oAb || this.r() < 0.5) this.log('dribble', o.side, o, oAb ? `${o.p.name} skips past ${pl.p.name} — ${oAb.name}!` : sk === 'nutmeg' ? `${o.p.name} nutmegs ${pl.p.name}!` : `${o.p.name} beats ${pl.p.name} with a ${skName}.`, { skill: sk });
    }
  }

  // ---------------------------------------------------------------- penalty shootout (knockout ties level after 90')
  startShootout() {
    const order = side => { const o = this.players.filter(p => p.side === side && !p.gk); return (o.length ? o : this.players.filter(p => p.side === side)).sort((a, c) => c.s.shoot - a.s.shoot); };
    this.so = { kicks: [[], []], order: [order(0), order(1)], n: 0, state: 'walk', t: 0, taker: null };
    const b = this.ball; b.owner = null; b.shot = null; b.pass = null; b.dead = true; b.vx = b.vy = b.vz = 0;
    this.restart = null; this.pendingGoal = null;
  }
  soSpot(pl) {
    const S = this.so, k = S.n % 2, kicker = S.taker;
    if (pl === kicker) return [LEN - PEN_D - 0.6, WID / 2];
    if (pl.gk) return pl.side !== k ? [LEN - 0.3, WID / 2] : [LEN - PEN_D - 2, WID / 2 + 10];
    const i = S.order[pl.side].indexOf(pl);
    return [LEN / 2 + 1.2 + (i % 5) * 1.3, WID / 2 + (pl.side ? 2.2 : -2.2) + Math.floor(i / 5) * (pl.side ? 1.2 : -1.2)];
  }
  penResult(scored) {
    const S = this.so; if (!S || S.state !== 'kick') return;
    const side = S.n % 2;
    S.kicks[side].push(scored);
    this.log('pen', side, S.taker, scored ? `${S.taker.p.name} scores! (${S.kicks[0].filter(Boolean).length}-${S.kicks[1].filter(Boolean).length})` :
      `${S.taker.p.name} misses! (${S.kicks[0].filter(Boolean).length}-${S.kicks[1].filter(Boolean).length})`, { scored });
    S.state = 'after'; S.t = 0; this.ball.dead = true; this.ball.shot = null;
  }
  soDecided() {
    const S = this.so, [a, b] = S.kicks.map(k => k.filter(Boolean).length), na = S.kicks[0].length, nb = S.kicks[1].length;
    if (na <= 5 && nb <= 5) {
      if (a + (5 - na) < b || b + (5 - nb) < a) return true;
      return na === 5 && nb === 5 && a !== b;
    }
    return na === nb && a !== b;
  }
  stepShootout(dt) {
    const S = this.so, b = this.ball;
    S.t += dt;
    for (const pl of this.players) { [pl.tx, pl.ty] = this.soSpot(pl); this.move(pl, dt, 0.6); }
    this.separate(dt);
    if (S.state === 'walk' && S.t > 3) { S.state = 'next'; }
    if (S.state === 'next') {
      if (this.soDecided()) {
        const [a, c] = S.kicks.map(k => k.filter(Boolean).length);
        this.pens = [a, c]; this.done = true;
        this.log('fulltime', 0, null, `${this.teams[a > c ? 0 : 1].name} win ${Math.max(a, c)}-${Math.min(a, c)} on penalties!`);
        return;
      }
      const side = S.n % 2, ord = S.order[side];
      S.taker = ord[Math.floor(S.n / 2) % ord.length];
      Object.assign(b, { x: LEN - PEN_D, y: WID / 2, z: 0, vx: 0, vy: 0, vz: 0, dead: false, owner: null, shot: null });
      S.state = 'setup'; S.t = 0;
    }
    if (S.state === 'setup') {
      const [tx, ty] = this.soSpot(S.taker), P = this.pad, mine = P && S.taker.side === P.side;
      // you take your own penalties (and guess for your keeper): the kick waits for you (a while)
      const waitYou = P && ((mine && !P.penShot) || (!mine && P.penGuess === undefined)) && S.t < 9;
      if (((hyp(S.taker.x - tx, S.taker.y - ty) < 0.4 && S.t > 1.2) || S.t > 6) && !waitYou) {
        S.taker.x = tx; S.taker.y = ty; b.owner = null; b.last = S.taker; S.state = 'kick'; S.t = 0;
        if (mine && P.penShot) S.taker.userAim = { y: P.penShot.y, p: P.penShot.p };
        S.guess = P && !mine ? (P.penGuess ?? null) : null; S.gkBoost = null;
        if (P) { P.penShot = null; P.penGuess = undefined; }
        this.shoot(S.taker, 'penalty');
        const gk = this.keeper(1 - S.n % 2); if (gk) { gk.x = LEN - 0.3; gk.y = WID / 2; }
      }
    }
    if (S.state === 'kick') {
      const gk = this.keeper(1 - S.n % 2);
      if (b.shot && gk && S.guess != null && !S.gkBoost) {
        // your keeper's guess: the right way and he is a wall, the wrong way and he is nowhere
        const way = Math.sign(b.vy) || 0, right = S.guess === way || (S.guess === 0 && Math.abs(b.vy) < 1.2);
        S.gkBoost = { save: gk.s.save, reaction: gk.s.reaction }; gk.s.save = right ? gk.s.save + 30 : gk.s.save - 40; gk.s.reaction = right ? gk.s.reaction + 20 : gk.s.reaction - 30;
      }
      if (b.shot && gk && !b.shot.decided) this.keeperReact(gk);
      if (b.shot && b.shot.plan) { gk.tx = b.shot.plan.dx; gk.ty = b.shot.plan.dy; this.move(gk, dt, 1.25); }
      this.stepBall(dt); this.resolveSave();
      if (b.owner || (!b.shot && S.state === 'kick' && !(S.taker && S.taker.pendingKick) && !this.highlight) || S.t > 4) this.penResult(false);
    }
    if (S.state === 'after' && S.gkBoost) { const gk = this.keeper(1 - S.n % 2); if (gk) Object.assign(gk.s, S.gkBoost); S.gkBoost = null; }
    if (S.state === 'after' && S.t > 1.6) { S.n++; S.state = 'next'; b.owner = null; }
    if (S.state === 'after') { b.owner = null; const k = Math.max(0, 1 - dt * 3); b.vx *= k; b.vy *= k; b.x += b.vx * dt; b.y += b.vy * dt; }
  }

  // support play: from the shape spot, drift to a nearby point that is open and has a clear lane from the carrier
  findSpace(pl, tx, ty, carrier) {
    if (pl.spaceT && this.clock - pl.spaceT < 5 && pl.space) return [clamp(tx + pl.space[0], 2, LEN - 2), clamp(ty + pl.space[1], 2, WID - 2)];
    pl.spaceT = this.clock + this.r() * 2;
    const mates = this.mates(pl).filter(m => m !== pl && m !== carrier && !m.gk);
    let best = [tx, ty], bs = -1e9;
    for (let i = 0; i < 9; i++) {
      const a = (i / 9) * Math.PI * 2, r = i === 0 ? 0 : 3 + (i % 3) * 2;
      const cx = clamp(tx + Math.cos(a) * r, 2, LEN - 2), cy = clamp(ty + Math.sin(a) * r * 0.9, 2, WID - 2);
      let open = 9;
      for (const o of this.opps(pl)) open = Math.min(open, hyp(o.x - cx, o.y - cy));
      // passing lane from the carrier
      const L = Math.max(1, hyp(cx - carrier.x, cy - carrier.y));
      let lane = 0;
      for (const o of this.opps(pl)) {
        const t = clamp(((o.x - carrier.x) * (cx - carrier.x) + (o.y - carrier.y) * (cy - carrier.y)) / (L * L), 0, 1);
        const dd = hyp(o.x - (carrier.x + (cx - carrier.x) * t), o.y - (carrier.y + (cy - carrier.y) * t));
        lane += Math.exp(-(dd * dd) / 2);
      }
      const prog = (cx - carrier.x) * this.dirOf(pl.side) / 22;
      let crowd = 0;
      for (const m of mates) { const dm = hyp((m.stx ?? m.x) - cx, (m.sty ?? m.y) - cy); if (dm < 6) crowd += (6 - dm) / 6; }
      const sc = open * 0.4 - lane * 1.2 + prog * 0.6 - r * 0.06 - crowd * 0.9 - (L < 5 ? 1 : 0) - (L > 28 ? 0.8 : 0);
      if (sc > bs) { bs = sc; best = [cx, cy]; }
    }
    pl.space = [best[0] - tx, best[1] - ty];
    return best;
  }

  // where players stand for corners, free kicks and penalties (null = normal shape)
  setPieceSpot(pl, R) {
    const [px, py] = R.spot, gx = this.goalX(R.side), dg = this.dirOf(R.side);
    if (R.wall) { const w = R.wall.find(w => w.p === pl); if (w) return [w.x, w.y]; }
    if (R.kind === 'penalty') {
      if (pl.gk && pl.side !== R.side) return [gx + dg * 0.3, WID / 2];
      if (pl.gk) return null;
      const lineX = gx - dg * (BOX_D + 1);                       // everybody outside the box, around the arc
      const i = (pl.p.id * 7) % 8;
      return [lineX - dg * (i % 3) * 1.5, WID / 2 + (i - 3.5) * 2.6];
    }
    if (R.kind === 'corner' && !pl.gk) {
      const att = pl.side === R.side;
      const ord = this.players.filter(p => p.side === pl.side && !p.gk).sort((a, c) => att ? c.fy - a.fy : a.fy - c.fy).indexOf(pl);
      if (ord > (att ? 3 : 4)) return null;
      const spots = [[4.5, -2], [6.5, 2], [9, 0], [5.5, 4.5], [9.5, -4], [2.5, 1], [4, -3.5]];
      const [ax, ay] = spots[ord];
      return [gx - dg * (ax + (att ? 0 : -1)), WID / 2 + (py < WID / 2 ? -1 : 1) * ay + (att ? 0 : 0.8)];
    }
    // everyone else keeps 9.15 m from the ball
    if (pl.side !== R.side && R.kind !== 'throw') {
      const [sx_, sy_] = this.shape(pl, px, py, false);
      const d = hyp(sx_ - px, sy_ - py);
      if (d < CIRCLE_R + 0.4) { const k = (CIRCLE_R + 0.4) / Math.max(d, 0.1); return [px + (sx_ - px) * k, py + (sy_ - py) * k]; }
    }
    return null;
  }

  // a challenge can be a foul: free kick, or a penalty inside the box; cards for the worst
  foulCheck(pl, o, d, force = false) {
    const risk = 0.045 + Math.max(0, o.s.dribble - pl.s.defense) / 900 + (d > 1 ? 0.03 : 0) + (this.ment[pl.side] > 0 ? 0.01 : 0);
    if (!force && this.r() >= risk) return false;
    this.stats.fouls[pl.side]++;
    const gx = this.ownGoalX(pl.side), inBox = Math.abs(o.x - gx) < BOX_D && Math.abs(o.y - WID / 2) < BOX_HW;
    // not every foul is a hack: a cynical shirt-pull on a runner, otherwise the late slide
    if (hyp(o.vx, o.vy) > 4 && this.r() < 0.3) { this.anim(pl, 'shirt_tug'); this.anim(o, 'shirt_tugged'); o.stun = 0.8; pl.stun = 0.6; }
    else { this.anim(pl, 'slide_tackle'); this.anim(o, 'fall'); o.stun = 1.45; pl.stun = 0.9; }
    this.log('foul', pl.side, pl, this.say(`Foul by ${pl.p.name} on ${o.p.name}.`, `${pl.p.name} goes through the back of ${o.p.name}. Whistle.`, `${o.p.name} is brought down by ${pl.p.name}.`));
    const cr = this.r();
    if (cr < 0.007 && !pl.gk) this.card(pl, 'red');
    else if (cr < 0.2 + (inBox ? 0.15 : 0)) this.card(pl, 'yellow');
    if (this.r() < 0.035 && !o.injured) {
      o.injured = 1 + Math.floor(this.r() * 4); o.stamina = Math.min(o.stamina, 0.3); o.stun = Math.max(o.stun || 0, 3.2);
      this.injuries.push({ id: o.p.id, weeks: o.injured });
      this.log('injury', o.side, o, `${o.p.name} is hurt and is struggling to continue.`);
    }
    if (!inBox) {
      const b = this.ball, attHalf = (o.x - this.ownGoalX(o.side)) * this.dirOf(o.side) > LEN * 0.5;
      const mate = this.mates(o).filter(m => !m.gk && m !== o && !(m.stun > 0)).sort((p, q) => hyp(p.x - b.x, p.y - b.y) - hyp(q.x - b.x, q.y - b.y))[0];
      if (attHalf && mate && hyp(mate.x - b.x, mate.y - b.y) < 8 && this.nearestOpp(mate)[1] > 3 && this.r() < 0.6) {
        b.owner = null; b.last = o; b.vx = (mate.x - b.x) * 1.5; b.vy = (mate.y - b.y) * 1.5; b.vz = 0; b.pass = { by: o, to: mate, t: this.clock, offside: null };
        this.log('advantage', o.side, mate, this.say('Advantage! The referee waves play on.', 'Play on — advantage!'));
        return true;
      }
    }
    if (inBox) this.setRestart('penalty', o.side, 0, 0, o);
    else this.setRestart('freekick', o.side, o.x, o.y, o);
    return true;
  }
  card(pl, kind) {
    // tiny formats can't lose a player: a sending-off becomes a booking
    if (this.size <= 4 || this.players.filter(x => x.side === pl.side && !x.gk).length <= 1) {
      pl.yellow = Math.min(pl.yellow + 1, 1); this.stats.yellows[pl.side]++;
      this.cards.push({ id: pl.p.id, kind: 'yellow', t: this.clock });
      this.log('yellow', pl.side, pl, `Yellow card: ${pl.p.name}.`);
      return;
    }
    if (kind === 'yellow') {
      pl.yellow++; this.stats.yellows[pl.side]++;
      this.cards.push({ id: pl.p.id, kind: 'yellow', t: this.clock });
      this.log('yellow', pl.side, pl, `Yellow card: ${pl.p.name}${pl.yellow > 1 ? ' — second yellow!' : '.'}`);
      if (pl.yellow < 2) return;
    }
    this.stats.reds[pl.side]++;
    this.cards.push({ id: pl.p.id, kind: 'red', t: this.clock });
    this.log('red', pl.side, pl, `RED CARD! ${pl.p.name} is sent off.`);
    pl.sentOff = true;
    this.players = this.players.filter(x => x !== pl);
    this.offPitch = (this.offPitch || []).concat(pl);
    if (this.ball.owner === pl) this.ball.owner = null;
  }

  keeperReact(gk) {
    const b = this.ball, s = b.shot, gx = this.ownGoalX(gk.side);
    const tx = (gx - b.x) / (b.vx || 1e-6);
    if (tx < 0 || tx > 1.4) return;
    s.decided = true;
    const yAt = b.y + b.vy * tx, zAt = Math.max(0, b.z + b.vz * tx - 0.5 * G * tx * tx);
    if (Math.abs(yAt - WID / 2) > GOAL_W / 2 + 0.3 || zAt > GOAL_H + 0.2) return;        // going wide: let it go
    const st = gk.s, dist = hyp(yAt - gk.y, (zAt - 1) * 0.6);
    const reach = 1.0 + (st.save / 100) * 1.8 + (st.reaction / 100) * 0.8;
    const pos = (st.position || 60) / 100;
    const shooter = s.by.s.shoot / 100;
    const speed = hyp(b.vx, b.vy);
    let p = clamp(1 - (dist - reach * 0.35) / (reach * 1.05), 0, 1) * (0.61 + this.smallK * 0.13 - this.bigK * 0.045 + pos * 0.2 + st.reaction / 400) - shooter * 0.1 - (speed - 24) * 0.008 + (hyp(s.by.x - gx, s.by.y - WID / 2) - 10) * 0.012;
    p = clamp(p, 0.03, 0.9) * (s.pen ? 0.4 : 1) * (s.abKeeper || 1);
    let kAbx = null;
    if (s.result === 'break') p *= 0.45;
    else if (s.result === 'lock' && s.clashBy === gk) p = 1;
    else if (!s.result) {
      const kAb = this.ready(gk, 'keeper');
      if (kAb && this.r() < 0.55) { this.spend(gk, kAb); p = clamp(p * kAb.fx.save, 0, 0.95); kAbx = kAb; }
    }
    // the keeper's Ego (The Wall) or SSS (Absolute Wall)
    if (gk.sss === 'absolute' && this.sssReady(gk) && !s.pen) { p = s.sss ? 0.5 : 0.98; this.startEgo(gk, 'absolute', true); this.flagCut(gk, true); }
    else if (gk.ego === 'wall' && this.egoReady(gk) && this.egoMoment(gk) && p < 0.8 && !s.sss && this.r() < 0.5) { p = Math.min(0.94, p + 0.4); this.startEgo(gk, 'wall'); this.flagCut(gk, false); this.anim(gk, 'fortress_set'); }
    else if (gk.ego === 'endure' && this.egoReady(gk) && this.egoMoment(gk) && !s.sss && this.r() < 0.5) { p = Math.min(0.92, p + 0.3); gk.endureUntil = this.clock + 600; this.startEgo(gk, 'endure'); this.flagCut(gk, false); }
    const save = this.r() < p;
    if (s.sss) { gk.sssShot = { save }; this.anim(gk, 'sss_brace'); }
    else if (tx > 0.45 && !gk.diveFly) this.anim(gk, 'set_hop');                        // he sets himself as it is struck
    const hold = save && (gk.endureUntil > this.clock || this.r() < (st.catch || 60) / 130) && zAt < 2.4;      // Unbreakable: he holds everything
    // the keeper moves across his line toward where the ball will cross it (dives if it is far)
    const lineX = gx + this.dirOf(gk.side) * 0.5;
    const reachY = save ? yAt : gk.y + clamp(yAt - gk.y, -reach * 0.8, reach * 0.8) * 0.7;
    s.plan = { gk, save, hold, yAt, zAt, dx: (gk.x + lineX) / 2, dy: reachY, km: null };
    if (Math.abs(yAt - gk.y) > 1.2 && !s.sss) {
      // the dive is launched late enough that the glove meets the ball on the art's contact frame (~0.42 s in),
      // after a set step toward it: no floaty slow-motion dives, no early flop
      gk.diveDir = Math.sign(yAt - gk.y); gk.diveHigh = zAt > 1.3; gk.flying = Math.abs(yAt - gk.y) > 2.3 && zAt > 1.0; gk.penDive = !!s.pen;
      // he meets it where he dives to, not on the goal line: time the flight to the ball reaching that point
      const kx = (gk.x + lineX) / 2, tK = clamp((kx - b.x) / (b.vx || 1e-6), 0.12, tx);
      const to = clamp(reachY - gk.diveDir * 0.35, WID / 2 - GOAL_W / 2 - 0.6, WID / 2 + GOAL_W / 2 + 0.6), now = this.rt || 0, lead = Math.min(tK, 0.42);
      gk.pendingDive = { at: now + Math.max(0, tK - lead), arrive: now + tK, tx: kx, ty: to };
    }
    const kms = this.unlocked(gk, 'keeper');
    let km = null;
    if (zAt > 1.8) km = kms.find(m => m === 'keeper_tip_post') || kms.find(m => m === 'keeper_fingertip');
    else if (dist < 1.2) km = kms.find(m => m === 'keeper_star_block') || null;
    else km = kms.find(m => m === 'keeper_low_dive') || kms.find(m => m === 'keeper_fingertip');
    if (st.save >= 92 && this.r() < 0.4) km = 'keeper_aura_wall';
    // an ability's signature save only when the shot suits it (a star block is for close, low shots at his body)
    const fits = !kAbx || !kAbx.move || !/star|smother/.test(kAbx.move) || (dist < 1.4 && zAt < 1.6);
    s.plan.km = kAbx && kAbx.move && fits ? kAbx.move : km;
    if (kAbx) {
      s.plan.kAb = kAbx; this.log('ability', gk.side, gk, `${gk.p.name}: ${kAbx.name}!`, { ability: kAbx.id, tier: kAbx.tier, abType: kAbx.type });
      // a keeper's A/S save gets the close-up: you watch him fly at the ball and meet it (or not)
      if (kAbx.tier !== 'B' && !this.highlight && this.hlCooldown <= 200) { this.highlight = { kind: 'ability', player: gk, ability: kAbx, move: kAbx.move, other: s.by }; this.hlCooldown = 240; }
    }
  }

  resolveSave() {
    const b = this.ball, s = b.shot;
    if (!s || !s.plan || s.plan.done) return;
    const P = s.plan, gk = P.gk;
    if (Math.abs(b.x - gk.x) > 0.9 && (b.x - gk.x) * this.dirOf(gk.side) > 0) return;   // not there yet
    P.done = true;
    if (s.sss && gk.sssShot) { const sv = gk.sssShot.save; gk.sssShot = null; if (!sv) { this.anim(gk, 'blown_back'); gk.stun = Math.max(gk.stun, 2.2); } else { this.anim(gk, 'sss_hold'); P.sssHeld = true; } }
    if (!P.save && !s.sss && P.zAt > 1.7 && Math.abs(gk.x - this.ownGoalX(gk.side)) > 2.5) this.anim(gk, 'gk_chipped');   // lobbed: he turns to watch it drop in
    if (!P.save) return;                                    // beaten: the ball carries on into the net
    // a save needs his gloves on it: body + arm reach (more when he is in full flight), the ball's height within his jump
    const lat = Math.abs(b.y - gk.y), reachNow = (gk.diveFly ? 2.45 : 1.35) + (gk.s.save || 60) / 250, hz = b.z;
    if (lat > reachNow || hz > 2.9 + (gk.diveFly ? 0.2 : 0)) { P.save = false; return; }   // he couldn't get there: no phantom save
    if (P.sssHeld) P.hold = true;                           // he survives an SSS shot: driven back, but it stays in his hands
    if (P.hold) {
      b.vx = b.vy = b.vz = 0; b.z = 0;
      b.owner = gk; b.last = gk; gk.cd = 1.4; b.shot = null;
      if (!P.sssHeld) this.anim(gk, P.zAt > 1.5 ? 'catch_high' : P.zAt > 0.6 ? 'catch_chest' : 'catch_low');
      { const routine = /catch/.test(P.km || '') && !(P.kAb); this.log('save', gk.side, gk, routine ? this.say(`${gk.p.name} gathers it safely.`, `Comfortable for ${gk.p.name}.`) : this.say(`Great save! ${gk.p.name} holds on.`, `Smothered by ${gk.p.name}!`, `What hands from ${gk.p.name}!`), { move: P.km, routine }); }
    } else {
      const behind = this.r() < 0.4;
      const out = this.dirOf(gk.side) * (behind ? -(2 + this.r() * 2) : 4 + this.r() * 4);
      b.vx = out; b.vy = (b.y > WID / 2 ? 1 : -1) * (5 + this.r() * 6); b.vz = 2 + this.r() * 3; b.last = gk;
      if (Math.abs(P.yAt - gk.y) < 1.3) this.anim(gk, P.zAt > 1.6 ? (this.players.filter(q => !q.gk && hyp(q.x - gk.x, q.y - gk.y) < 3).length >= 2 ? 'gk_punch1' : 'punch') : 'parry');
      this.log('save', gk.side, gk, this.say(`Parried away by ${gk.p.name}!`, `${gk.p.name} beats it away!`, `Fingertips! ${gk.p.name} denies them!`), { move: P.km });
      s.plan = null; b.shot = null;
    }
    this.gainSpirit(gk, 10);
    if (P.kAb && P.kAb.tier !== 'B' && P.km && this.hlCooldown <= 0) { this.highlight = { kind: 'ability', player: gk, move: P.km, ability: P.kAb, other: s.by }; this.hlCooldown = 240; }

  }

  // 6.0 baseline, built from involvement: goals, assists, shots, saves, tackles, interceptions, fouls, cards
  ratings() {
    const R = {};
    const all = this.players.concat(this.offPitch || []);
    for (const pl of all) R[pl.p.id] = 6.0;
    const add = (id, v) => { if (id != null && R[id] != null) R[id] += v; };
    for (const e of this.events) {
      const w = { goal: 1.1, save: 0.35, tackle: 0.12, intercept: 0.08, shot: 0.1, dribble: 0.2, block: 0.2, foul: -0.15, yellow: -0.3, red: -1.5, header: 0.05, cross: 0.05, clear: 0.05 }[e.type];
      if (w) add(e.player, w);
      if (e.type === 'goal' && e.assist != null) add(e.assist, 0.6);
    }
    for (const side of [0, 1]) {
      const conceded = this.score[1 - side], scored = this.score[side];
      for (const pl of all.filter(p => p.side === side)) {
        if (pl.gk || ROLE_GROUP[pl.role] === 'DF') add(pl.p.id, conceded === 0 ? 0.6 : -0.25 * conceded);
        add(pl.p.id, scored > conceded ? 0.3 : scored < conceded ? -0.3 : 0);
      }
    }
    for (const k in R) R[k] = Math.max(3, Math.min(10, Math.round(R[k] * 10) / 10));
    return R;
  }

  result() {
    const tp = this.stats.poss[0] + this.stats.poss[1] || 1;
    for (const sd of [0, 1]) this.stats.onTarget[sd] = Math.min(this.stats.shots[sd], this.events.filter(e => !e.so && ((e.type === 'goal' && e.team === sd) || (e.type === 'save' && e.team === 1 - sd))).length);
    return { hg: this.score[0], ag: this.score[1], events: this.events, scorers: this.scorers, cards: this.cards, injuries: this.injuries, live: true, pens: this.pens || null,
      lineups: this.teams.map((t, i) => this.players.concat(this.offPitch || []).filter(p => p.side === i).map(p => p.p.id)),
      ratings: this.ratings(),
      stats: { possession: [Math.round(100 * this.stats.poss[0] / tp), Math.round(100 * this.stats.poss[1] / tp)], shots: this.stats.shots, onTarget: this.stats.onTarget,
        corners: this.stats.corners, fouls: this.stats.fouls, yellows: this.stats.yellows, reds: this.stats.reds, passes: this.stats.passes } };
  }
}

// run a whole match without rendering (for tuning and quick sims)
export function runHeadless(home, away, seed, dt = 1 / 30) {
  const e = new Engine(home, away, seed);
  let guard = 0;
  while (!e.done && guard++ < 400000) { if (e.highlight) e.clearHighlight(); e.step(dt); }
  return e;
}
