// The Academy: five matches on a ladder from 3v3 to 7v7. Win and you go up a rung and sign one player from the
// team you beat; lose and you drop a rung and the winners take one of your team-mates. Lose your opening 3v3 and
// the run is over -- unless the winners sign YOU (on your rating and key plays). A perfect run is
// 3v3 / 4v4 / 5v5 / 6v6 / 7v7, and winning that last 7v7 makes you Academy champion.
// You only control your own player; the rest have personalities.
import { sssFor, SSS_CHANCE } from './ego.js';
import { BUILDS, defaultBuild, pointCost, USE_CAP, shapeHero, fixLoadout, isCore } from './builds.js';
import { PERSONA_KEYS } from './personas.js';
import { RNG, B_CUT, liftToB, makePlayer, makeTeam, autoLineup, formationsFor, overall, OUTFIELD_STATS, GK_STATS, ROLE_BOOST, CITY_NAMES, KIT_COLOURS, PATTERNS } from './data.js';

export const STAGES = [3, 4, 5, 6, 7];
export const MATCHES = 5;                        // every run is exactly five matches
export const PHASES = [6, 7, 8, 9, 10];          // phases per half on each rung
export const TEAMS_LEFT = [32, 16, 8, 4, 2];
export const FINISH = ['Never got out of 3v3', 'Reached 4v4', 'Reached 5v5', 'Reached 6v6', 'Reached the 7v7', 'Academy champion'];
export const ROLES = ['GK', 'CB', 'FB', 'DM', 'CM', 'AM', 'W', 'ST'];
export const HERO_POS = [['GK', 'Keeper'], ['CB', 'Defender'], ['CM', 'Midfielder'], ['ST', 'Striker']];   // the four you can pick
const ACADEMY = ['Premier Academy', 'Elite Academy', 'Prospects', 'Youth Elite', 'High Performance', 'Select', 'Future Stars', 'Next Gen'];
const SQUAD_NAMES = ['Blue Rebels', 'Last Light', 'Zero Hour', 'Wildcards', 'Underdogs', 'Night Owls', 'Iron Kids', 'Free Agents'];
const rnd = () => RNG((Math.random() * 1e9) >>> 0);

// ---------------------------------------------------------------- experience and levels
// your player's growth: a win pays 8, a loss 4, a big performance up to 3 more -- worth more the further you go.
// One growth point = 3 stat points to spend. Tuned so the finish decides the rank you graduate at (see FINISH).
export const RUNG_K = [0.75, 1, 1.55, 1.8, 2.6];
export function heroGrowth(rung, win, rating = 6.4) {
  const perf = rating >= 7.5 ? 3 : rating >= 7 ? 2 : rating >= 6.5 ? 1 : 0;
  return { g: ((win ? 8 : 4) + perf) * RUNG_K[Math.min(rung, RUNG_K.length - 1)], perf };
}
export const XP_NEED = lv => 60 + 8 * lv;          // experience from level lv to lv + 1
export const POINTS_PER_LEVEL = 8;
export const BREAKTHROUGH_EVERY = 5, BREAKTHROUGH_POINTS = 5;
export const MAX_LEVEL = 45;
// what a match pays: bigger formats pay more, a loss still pays a little
export function matchXP(rung, win, rating = 6.4, goals = 0, motm = false) {
  const base = (90 + 21 * rung) * (win ? 1 : 0.5);
  return Math.round(base + Math.max(0, Math.min(40, (rating - 6) * 15)) + goals * 10 + (motm ? 20 : 0));
}
function addXP(p, xp) {
  p.level = p.level || 1; p.xp = (p.xp || 0) + xp;
  const ups = [];
  while (p.level < MAX_LEVEL && p.xp >= XP_NEED(p.level)) { p.xp -= XP_NEED(p.level); p.level++; ups.push(p.level); }
  if (p.level >= MAX_LEVEL) p.xp = 0;
  return ups;
}
// stats a player actually used in the match grow on their own (the hero gets this on top of his points)
const USE = {
  shot: ['shoot'], goal: ['shoot', 'offense'], solo: ['dribble', 'speed'], gauntlet: ['dribble', 'dribble'], dribble: ['dribble'], beaten: ['dribble'],
  dash: ['speed'], through: ['pass', 'offense'], cross: ['pass'], link: ['pass'], vision: ['pass', 'offense'], header: ['offense'],
  tackle: ['defense'], intercept: ['defense'], block: ['defense'], clear: ['defense'],
  save: ['save', 'reaction'], catch: ['catch'], punch: ['block'], smother: ['position'], claim: ['catch', 'position'],
};
function usageGrowth(p, events) {
  if (p.locked) return {};                                 // stats lock at graduation
  const keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS, n = {};
  for (const e of events || []) {
    if (e.player !== p.id) continue;
    for (const k of USE[e.type] || []) if (keys.includes(k)) n[k] = (n[k] || 0) + 1;
  }
  if (p.role === 'GK') n.coaching = (n.coaching || 0) + 1;     // organising the back line every match
  const grew = {};
  let budget = 2;
  for (const [k, c] of Object.entries(n).sort((a, b) => b[1] - a[1])) {
    const g = Math.min(1, Math.floor(c / 3), budget);
    if (g <= 0) continue;
    const before = p.stats[k];
    p.stats[k] = Math.max(before, Math.min(statCap(p, k), USE_CAP + (isCore(p, k) ? 5 : 0), p.stats[k] + g));
    if (p.stats[k] > before) { grew[k] = p.stats[k] - before; budget -= grew[k]; }
    if (budget <= 0) break;
  }
  return grew;
}
// rookies' ceilings come from their potential (core stats of their build go higher); the hero has no ceiling below 100
export function statCap(p, k) {
  if (p.hero) return 100;
  const core = isCore(p, k) || (ROLE_BOOST(p.role)[k] || 0) > 0;
  return Math.min(100, Math.max(60, (p.potential || 70) + (core ? 8 : -4)));
}

// a fresh rookie: base stats, real potential
export function rookie(role, level = 52, r = rnd()) {
  const p = makePlayer(r, role, level, null, r.int(2, 39));
  p.age = r.int(16, 18); p.potential = Math.min(97, overall(p) + r.int(20, 38)); p.rookie = true; p.level = 1; p.xp = 0; p.build = defaultBuild(role);
  return p;
}
export function newHero(role, build = null) {
  const r = rnd(), p = makePlayer(r, role, 55, null, 10);
  p.build = build && BUILDS[build] ? build : defaultBuild(role);
  // every hero starts on the same footing (overall 55, a D): the build shapes the spread, not the total
  shapeHero(p);
  p.age = 17; p.potential = 100; p.hero = true; p.rookie = true; p.level = 1; p.xp = 0; p.points = 0;
  fixLoadout(p, overall(p));
  return p;
}
export function setBuild(p, build) { p.build = build; shapeHero(p); p.loadout = null; fixLoadout(p, overall(p)); }
export function rerollLook(p) { const q = makePlayer(rnd(), p.role, 50, null, p.num); p.look = q.look; }
export function rerollName(p) { p.name = makePlayer(rnd(), p.role, 50, null, 1).name; }

function squadTeam(run) {
  const n = STAGES[Math.min(run.stage, STAGES.length - 1)], m = Math.min(run.squad.length, n);
  const shapes = formationsFor(Math.max(2, m));
  const t = { id: 900, name: run.name, short: run.name.replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase() || 'YOU', kit: run.kit, crest: run.crest,
    formation: run.formation && shapes.includes(run.formation) ? run.formation : shapes[0], mentality: run.mentality || 'balanced', players: run.squad, lineup: [] };
  autoLineup(t);
  t.lineup = t.lineup.slice(0, m);
  return t;
}
export function runTeam(run) { return squadTeam(run); }

export function startRun(W, hero) {
  const r = rnd();
  const need = hero.role === 'GK' ? ['CM', 'ST'] : ['GK', hero.role === 'ST' || hero.role === 'W' ? 'CB' : 'ST'];
  hero.persona = hero.persona || 'team';
  const c1 = r.int(0, KIT_COLOURS.length - 1); let c2 = r.int(0, KIT_COLOURS.length - 1); if (c2 === c1) c2 = (c1 + 3) % KIT_COLOURS.length;
  W.run = {
    v: 4, stage: 0, top: 0, played: 0, hero: hero.id, squad: [hero, ...need.map(ro => withPersona(rookie(ro, 50, r), r))], record: [], name: r.pick(SQUAD_NAMES),
    kit: { jersey: c1, trim: c2, pattern: r.pick(PATTERNS.slice(0, 8)), shorts: r.pick([c1, c2, 2, 3]), sock: r.pick([c1, c2, 2]) },
    crest: { shape: r.int(0, 4), c1, c2, initial: 'A' }, points: 0, phase: 'lobby', opp: null, seed: (Math.random() * 1e9) >>> 0,
  };
  // your team's colours and name, if you have made one
  const mc = myClub(W); if (mc) { W.run.name = mc.name; W.run.kit = { ...mc.kit }; W.run.crest = { ...mc.crest }; }
  W.run.opp = makeOpponent(W, 0);
}
function withPersona(p, r) { p.persona = p.persona || r.pick(PERSONA_KEYS); return p; }
// runs saved before the ladder: carry on with the new rules
export function migrateRun(run) {
  if (!run) return;
  const h = run.squad.find(p => p.hero);
  if (h && !h.build) { h.build = defaultBuild(h.role); h.points = (h.points || 0) + (run.points || 0); run.points = 0; fixLoadout(h, overall(h)); }
  for (const p of run.squad) { if (!p.build) p.build = defaultBuild(p.role); p.level = p.level || 1; p.xp = p.xp || 0; }
  if (run.v === 4) return;
  // older Academy rules: carry on in the five-match ladder with this squad
  run.v = 4; run.stage = Math.min(run.stage || 0, STAGES.length - 1); run.top = Math.min(run.top || 0, STAGES.length - 1);
  run.played = Math.min(run.played ?? run.record.length, MATCHES - 1); delete run.second; delete run.lostAt; delete run.usedSecond;
  if (run.phase === 'draft') run.phase = 'lobby';
  if (run.phase === 'graduation') run.finish = run.finish ?? run.top ?? 0;
  const r = rnd(); for (const p of run.squad) if (!p.hero) withPersona(p, r);
  run.squad = [h, ...run.squad.filter(p => p !== h)].filter(Boolean).slice(0, STAGES[run.stage]);
}

export function makeOpponent(W, stage) {
  const run = W.run, r = RNG(run.seed + stage * 977 + run.played * 131), n = STAGES[stage];
  // rivals get tougher with the rung and with every match played (your squad grows too)
  const level = 48 + stage * 3.5 + run.played * 0.6 + r.int(-2, 2);
  const t = makeTeam(r, r.int(0, 40), level);
  const city = r.pick(CITY_NAMES());
  t.id = 950 + stage; t.name = `${city} ${r.pick(ACADEMY)}`; t.short = city.slice(0, 3).toUpperCase();
  t.formation = r.pick(formationsFor(n)); t.mentality = 'balanced';
  autoLineup(t);
  // the academy's ace: one player a notch above the rest
  const ace = t.lineup.map(id => t.players.find(p => p.id === id)).filter(p => p.role !== 'GK').sort((a, b) => overall(b) - overall(a))[0];
  if (ace) for (const k of Object.keys(ace.stats)) ace.stats[k] = Math.min(99, ace.stats[k] + 4 + Math.round(stage * 0.8));
  // a rare elite academy: its ace has awakened an SSS skill (only near the top of the ladder, late in the run)
  if (ace && stage >= 3 && run.played >= 3 && r.chance(0.08)) {
    for (const k of Object.keys(ace.stats)) ace.stats[k] = Math.max(ace.stats[k], 84);
    ace.sss = sssFor(ace); const key = { field_shot: 'shoot', flash_step: 'speed', zero_pass: 'pass', metavision: 'pass', phantom: 'dribble', domain: 'defense' }[ace.sss];
    if (key) ace.stats[key] = Math.max(ace.stats[key], 94);
  }
  t.lineup = t.lineup.slice(0, n);
  for (const id of t.lineup) withPersona(t.players.find(p => p.id === id), r);
  return t;
}

// what each new level gives: points for the hero, automatic growth for everyone else
function levelRewards(p, ups, log, r) {
  for (const lv of ups) {
    const brk = lv % BREAKTHROUGH_EVERY === 0;
    const pts = POINTS_PER_LEVEL + (brk ? BREAKTHROUGH_POINTS : 0);
    if (!p.hero && !p.locked) grow(p, pts - 1, r);                  // the hero's points come from results (afterMatch)
    log.push({ p, lv, breakthrough: brk });
  }
}
// SSS awakening: only S-rank players (overall 90+), only at big milestones, and the chance is slim.
// No cap per squad: build enough stars over enough runs and you will collect a few.
export function awaken(squad, res, side, win, levels, r) {
  const ratings = res.ratings || {}, ego = new Set((res.events || []).filter(e => e.type === 'ego' && e.team === side).map(e => e.player));
  for (const p of squad.slice().sort((a, b) => overall(b) - overall(a))) {
    if (overall(p) < 90) break;
    if (p.sss) continue;
    const rolls = (ego.has(p.id) ? 1 : 0) + (levels.some(l => l.p === p && l.breakthrough) ? 1 : 0) + (win && (ratings[p.id] ?? 0) >= 8 ? 1 : 0);
    for (let i = 0; i < rolls; i++) if (r() < SSS_CHANCE) { p.sss = sssFor(p); return { p, kind: p.sss }; }
  }
  return null;
}
// rookies spend their own level-up points, mostly on what their position needs
function grow(p, amount, r) {
  const keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS, prof = ROLE_BOOST(p.role);
  for (let i = 0; i < amount; i++) {
    const open = keys.filter(k => p.stats[k] < statCap(p, k));
    if (!open.length) return;
    const w = open.map(k => Math.max(0.4, 1 + (prof[k] || 0) / 8) * (isCore(p, k) ? 2.2 : 1));
    let x = r() * w.reduce((a, b) => a + b, 0), k = open[0];
    for (let j = 0; j < open.length; j++) { x -= w[j]; if (x <= 0) { k = open[j]; break; } }
    p.stats[k]++;
  }
}
export function afterMatch(W, res, ourSide) {
  const run = W.run, r = rnd(), us = ourSide;
  const gf = us === 0 ? res.hg : res.ag, ga = us === 0 ? res.ag : res.hg;
  let win = gf > ga, draw = gf === ga;
  if (draw) { const pp = res.pens || [r.int(2, 5), r.int(2, 5)]; if (pp[0] === pp[1]) pp[us] += 1; win = pp[us] > pp[1 - us]; res.pens = res.pens || pp; }
  const ratings = res.ratings || {}, played = new Set(res.lineups ? res.lineups[us] : run.squad.map(p => p.id));
  const motmId = Object.entries(ratings).filter(([id]) => run.squad.some(p => p.id === +id)).sort((a, b) => b[1] - a[1])[0]?.[0];
  const rung = run.stage;
  const out = { win, gf, ga, pens: draw ? res.pens : null, grew: [], levels: [], usage: {}, poached: null, stage: rung, xp: {} };
  for (const p of run.squad) {
    const rt = ratings[p.id] ?? 6.4, before = overall(p);
    const goals = (res.scorers || []).filter(s => s.id === p.id).length;
    const xp = matchXP(rung, win, played.has(p.id) ? rt : 6, goals, +motmId === p.id) * (played.has(p.id) ? 1 : 0.5);
    out.xp[p.id] = Math.round(xp);
    const ups = addXP(p, Math.round(xp));
    if (played.has(p.id)) { const u = usageGrowth(p, res.events); if (p.hero) out.usage = u; }
    if (p.hero) { const hg = heroGrowth(rung, win, rt); const pts = Math.round(hg.g * 3); p.points = (p.points || 0) + pts; out.heroPts = pts; out.perf = hg.perf; if (hg.perf === 3) run.perf3 = (run.perf3 || 0) + 1; }
    levelRewards(p, ups, out.levels, r);
    if (p.hero) fixLoadout(p, overall(p));
    if (overall(p) > before) out.grew.push({ p, d: overall(p) - before });
  }
  out.sss = awaken(run.squad, res, us, win, out.levels, r);
  run.record.push({ stage: rung, n: STAGES[rung], opp: run.opp.name, gf, ga, win, pens: out.pens });
  run.played++;
  const hero = run.squad.find(p => p.hero), opp = run.opp, oppXI = opp.lineup.map(id => opp.players.find(p => p.id === id)).filter(Boolean);
  const last = run.played >= MATCHES;
  run.top = Math.max(run.top || 0, rung);
  if (win) {
    if (rung === STAGES.length - 1 && last) {
      // the title is worth a final push; a flawless run (five wins, a 7.5+ rating every time) is what makes a 100
      const bonus = 40 + (run.perf3 >= MATCHES ? 60 : 0);
      run.champion = true; run.flawless = run.perf3 >= MATCHES; hero.points = (hero.points || 0) + bonus; out.heroPts = (out.heroPts || 0) + bonus; out.flawless = run.flawless;
    }
    out.bracket = rung === STAGES.length - 1 ? (last ? 'champion' : 'hold') : 'up';
    run.next = Math.min(STAGES.length - 1, rung + 1);
    // sign one of the team you beat (not on the last day: there is no next match)
    if (!last) { run.draft = oppXI.filter(p => p.role !== 'GK' || !run.squad.some(q => q.role === 'GK')).slice(0, 7); run.phase = 'draft'; }
    else run.stage = run.next;
  } else {
    const opening = run.played === 1;
    if (opening) {
      // lost the opening 3v3: would the winners sign you? your rating and the plays you made
      const rt = ratings[hero.id] ?? 6.2, key = (res.events || []).filter(e => e.player === hero.id && ['goal', 'save', 'tackle', 'intercept', 'dribble', 'block'].includes(e.type)).length;
      const assists = (res.scorers || []).filter(g => g.assist === hero.id).length;
      out.pickChance = Math.max(0.03, Math.min(0.8, 0.08 + (rt - 6.2) * 0.22 + (key + assists * 2) * 0.05));
      if (r() < out.pickChance) {
        // you go with them, up to 4v4
        run.name = opp.name; run.kit = opp.kit; run.crest = opp.crest;
        run.squad = [hero, ...oppXI].slice(0, STAGES[1]);
        for (const p of run.squad) if (!p.hero) { p.persona = p.persona || 'team'; p.rookie = true; }
        run.stage = 1; out.bracket = 'signed';
      } else { run.phase = 'graduation'; out.bracket = 'out'; }
    } else {
      // the winners take one of your team-mates; you drop a rung
      const mates = run.squad.filter(p => !p.hero).sort((a, b) => overall(b) - overall(a));
      if (mates.length) { const gone = mates[r() < 0.6 ? 0 : r.int(0, mates.length - 1)]; run.squad = run.squad.filter(p => p !== gone); out.taken = gone; }
      run.stage = Math.max(0, rung - 1); out.bracket = 'down';
    }
    if (run.phase !== 'graduation') run.phase = 'lobby';
  }
  out.next = run.next ?? run.stage; out.moved = out.next - rung;
  if (last || run.phase === 'graduation') { run.finish = run.champion ? 5 : run.top; run.phase = 'graduation'; return out; }
  if (run.phase === 'lobby') { padSquad(run); run.opp = makeOpponent(W, run.stage); }
  return out;
}
// short of bodies for this rung (a team-mate was taken, or you came down): an Academy walk-on fills in
function padSquad(run) {
  const r = rnd(), n = STAGES[run.stage];
  while (run.squad.length < n) {
    const roles = run.squad.some(p => p.role === 'GK') ? ['CB', 'CM', 'ST', 'W', 'FB'] : ['GK'];
    run.squad.push(withPersona(rookie(r.pick(roles), 50 + run.played * 2, r), r));
  }
}
// the old rookie draft (kept for saves mid-draft): three rookies
export function draftPool(run) {
  const r = rnd(), have = new Set(run.squad.map(p => p.role));
  const roles = ROLES.slice().sort(() => r() - 0.5);
  if (!have.has('GK') && !roles.slice(0, 3).includes('GK')) roles.unshift('GK');
  return roles.slice(0, 3).map(ro => { const p = rookie(ro, 48 + run.played * 1.1 + r.int(-2, 4), r); p.level = Math.max(1, Math.round(run.played * 0.8)); return p; });
}
export function draftPick(run, p, W) {
  p.rookie = true; p.persona = p.persona || 'team'; run.squad.push(p); run.draft = null; run.phase = 'lobby';
  if (run.next != null) { run.stage = run.next; run.next = null; }
  run.top = Math.max(run.top || 0, run.stage);
  padSquad(run);
  if (W) run.opp = makeOpponent(W, run.stage);
}

// spend a hero's points on a stat: cost depends on the build (see builds.js)
export function spendPoint(p, stat) {
  if (!p || p.locked) return false;
  const c = pointCost(p, stat);
  if (!isFinite(c) || (p.points || 0) < c) return false;
  p.stats[stat] = (p.stats[stat] || 50) + 1; p.points -= c; fixLoadout(p, overall(p)); return true;
}

// graduation: survivors found a club, join one, or wait in the pool
// ---- your team: made from the main menu (name, kit, crest); every Academy graduate of yours lands here
export const ROSTER_MAX = 12;
export const FRANCHISE_MIN = 8;
export function myClub(W) { return (W.clubs || []).find(c => c.primary) || (W.teams || []).find(c => c.primary) || null; }
export function createMyClub(W, name = 'My Club') {
  W.clubs = W.clubs || [];
  const r = RNG((Math.random() * 1e9) >>> 0), c1 = r.int(0, KIT_COLOURS.length - 1); let c2 = r.int(0, KIT_COLOURS.length - 1); if (c2 === c1) c2 = (c1 + 3) % KIT_COLOURS.length;
  const id = 1000 + W.clubs.length + 700 + r.int(0, 199);
  const kit = { jersey: c1, trim: c2, pattern: 'plain', shorts: c2, sock: c1 };
  const t = { id, name, short: name.replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase() || 'MYC', kit, crest: { shape: 0, c1, c2, initial: name[0] || 'M', art: r.int(0, 191) },
    formation: '2-3-1', mentality: 'balanced', players: [], lineup: [], budget: 0, mine: true, primary: true };
  // it starts empty: every player in it is one you took through the Academy (or signed from free agency)
  W.clubs.unshift(t);
  return t;
}
// franchise mode: your team takes a league place (the weakest club's), keeping its fixtures; its old players
// become free agents
export function startFranchise(W) {
  const mc = myClub(W); if (!mc || mc.players.length < FRANCHISE_MIN || !W.clubs.includes(mc)) return false;
  const i = W.teams.map((t, k) => [k, t.players.reduce((a, p) => a + overall(p), 0) / Math.max(1, t.players.length)]).sort((a, b) => a[1] - b[1])[0][0];
  const old = W.teams[i];
  W.pool = (W.pool || []).concat(old.players);
  mc.id = old.id; mc.budget = old.budget || 0; mc.trophies = mc.trophies || []; mc.formation = '2-3-1';
  autoLineup(mc);
  W.teams[i] = mc; W.clubs = W.clubs.filter(c => c !== mc);
  W.myTeam = mc.id;
  (W.news = W.news || []).push(`${mc.name} take ${old.name}'s place in the league; ${old.name}'s players become free agents.`);
  return true;
}
// free agents: any league club can sign them (a full club lets its weakest reserve go to make room)
export const SQUAD_MAX = 18;                    // a league squad; signing one more pushes someone out
export function poolPickups(W, chance = 0.5) {
  const r = rnd(), out = [], replaced = [];
  W.pool = (W.pool || []).filter(p => {
    if (overall(p) < B_CUT || r() > chance || !W.teams.length) return true;
    const t = r.pick(W.teams.filter(x => x.id !== W.myTeam)); if (!t) return true;
    if (t.players.length >= SQUAD_MAX) {                            // a full club only signs a man better than its weakest reserve
      const lineup = new Set(t.lineup || []), worst = t.players.filter(q => !lineup.has(q.id)).sort((a, b) => overall(a) - overall(b))[0];
      if (worst && overall(p) <= overall(worst)) return true;
    }
    t.players.push(p); out.push(`${p.name} signs for ${t.name}.`);
    // a full squad lets its weakest man go: he becomes a free agent
    if (t.players.length > SQUAD_MAX) {
      const lineup = new Set(t.lineup || []), gone = t.players.filter(q => q !== p && !lineup.has(q.id)).sort((a, b) => overall(a) - overall(b))[0];
      if (gone) { t.players = t.players.filter(q => q !== gone); replaced.push(gone); out.push(`${t.name} release ${gone.name} to free agency.`); }
    }
    return false;
  });
  W.pool.push(...replaced);
  (W.news = W.news || []).push(...out);
  return out;
}
export function releasePlayer(W, club, id) {
  const p = club.players.find(q => q.id === id); if (!p) return null;
  club.players = club.players.filter(q => q !== p); club.lineup = club.lineup.filter(x => x !== id);
  W.pool = W.pool || []; W.pool.push(p); if (club.players.length >= 2) autoLineup(club);
  const picked = poolPickups(W, 0.35).find(t => t.startsWith(p.name));        // he may be snapped up straight away
  return picked || `${p.name} is a free agent.`;
}
export function signFromPool(W, club, id) {
  const p = (W.pool || []).find(q => q.id === id); if (!p || club.players.length >= ROSTER_MAX) return false;
  W.pool = W.pool.filter(q => q !== p); club.players.push(p); if (club.players.length >= 2) autoLineup(club); return true;
}
// graduation: your player goes straight to your team (if he made B); team-mates who made B become free agents,
// where league clubs pick them up. Under B (70) nobody signs, your player included. Stats lock here.
export function graduate(W) {
  const run = W.run, all = run.squad.map(p => ({ ...p, rookie: false, locked: true, points: 0 }));
  const ok = all.filter(p => overall(p) >= B_CUT), hero = ok.find(p => p.hero);
  W.released = all.filter(p => overall(p) < B_CUT).map(p => p.name);
  W.clubs = W.clubs || []; W.pool = W.pool || [];
  const r = rnd(); W.news = W.news || [];
  for (const p of ok) if (!p.sss && overall(p) >= 90 && r() < SSS_CHANCE * 1.7) { p.sss = sssFor(p); W.news.push(`AWAKENING! ${p.name} graduated with an SSS skill.`); (W.lastAwaken = W.lastAwaken || []).push(p.id); }
  (W.runs = W.runs || []).push({ name: run.name, record: run.record, hero: all.find(p => p.hero)?.name, survivors: ok.length, finish: run.finish });
  const note = [];
  if (hero) {
    const club = myClub(W) || createMyClub(W, run.name);
    club.players.push(hero);
    if (club.players.length > ROSTER_MAX) note.push(`The squad is over ${ROSTER_MAX}: release someone on My team.`);
    if (club.players.length >= 2) autoLineup(club);
    note.unshift(`${hero.name} joins ${club.name} (${club.players.length} player${club.players.length === 1 ? '' : 's'}${club.players.length < FRANCHISE_MIN ? ` — ${FRANCHISE_MIN - club.players.length} more to unlock franchise mode` : ''}).`);
  }
  W.pool.push(...ok.filter(p => !p.hero));
  note.push(...poolPickups(W, 0.5));
  W.gradNote = note;
  W.run = null;
}
// a club picks the biggest shape it can field (up to the format, 11 by default) from fit, uninjured players
export function fitClub(t, max = 11) {
  const avail = t.players.filter(p => !(p.injured > 0)).length || t.players.length;
  const n = Math.max(2, Math.min(max, avail));
  if (!formationsFor(n).includes(t.formation)) t.formation = formationsFor(n)[0];
  autoLineup(t); t.lineup = t.lineup.slice(0, n);
}
// no subs on a thin squad: fitness only comes back when a player sits a match out
export function clubAfterMatch(t, res, side = 0) {
  const played = new Set(res.lineups ? res.lineups.flat() : t.lineup);
  // graduates keep growing at their club: full-size matches pay top-rung experience
  const gf = side === 0 ? res.hg : res.ag, ga = side === 0 ? res.ag : res.hg, r = rnd(), lv = [];
  for (const p of t.players) {
    if (!played.has(p.id)) continue;
    const goals = (res.scorers || []).filter(s => s.id === p.id).length;
    const ups = addXP(p, matchXP(STAGES.length - 1, gf > ga, (res.ratings || {})[p.id] ?? 6.4, goals) * (gf === ga ? 0.75 : 1) | 0);
    usageGrowth(p, res.events); levelRewards(p, ups, lv, r); if (p.hero) fixLoadout(p, overall(p));
  }
  res.levelUps = (res.levelUps || []).concat(lv);
  const aw = awaken(t.players.filter(p => played.has(p.id)), res, side, gf > ga, lv, r);
  if (aw) res.awakenings = (res.awakenings || []).concat(aw);
  for (const p of t.players) {
    if (played.has(p.id)) p.fitness = Math.max(40, (p.fitness ?? 100) - 16);
    else p.fitness = Math.min(100, (p.fitness ?? 100) + 25);
    if (p.injured > 0 && !played.has(p.id)) p.injured--;
  }
  for (const inj of res.injuries || []) { const p = t.players.find(x => x.id === inj.id); if (p) p.injured = inj.weeks; }
}
export function restClubs(W, except = null) {
  for (const t of W.clubs || []) if (t !== except) for (const p of t.players) { p.fitness = Math.min(100, (p.fitness ?? 100) + 12); if (p.injured > 0) p.injured--; }
}
