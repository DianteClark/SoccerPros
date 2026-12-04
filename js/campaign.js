// The Academy: a 96-player knockout. 32 teams of three in a 3v3 cage; every round halves the field and adds a man
// (4v4 16 teams, 5v5 8, 6v6 4, the 7v7 final 2). Beat a team and you sign one of its players. Lose and the winners
// may sign YOU (on your rating and key plays) -- otherwise they take one of your team-mates; from 4v4 up you drop a
// rung into a second-chance match, and a win there brings you back as a wildcard. At 3v3, or in a second chance,
// a loss nobody signs you from ends the run. You only control your own player; the rest have personalities.
import { sssFor, SSS_CHANCE } from './ego.js';
import { BUILDS, defaultBuild, pointCost, USE_CAP, shapeHero, fixLoadout, isCore } from './builds.js';
import { PERSONA_KEYS } from './personas.js';
import { RNG, B_CUT, liftToB, makePlayer, makeTeam, autoLineup, formationsFor, overall, OUTFIELD_STATS, GK_STATS, ROLE_BOOST, CITY_NAMES, KIT_COLOURS, PATTERNS } from './data.js';

export const STAGES = [3, 4, 5, 6, 7];
export const MATCHES = 7;                        // a fixed run: five rounds, room for one stumble and a wildcard
export const PHASES = [6, 7, 8, 9, 10];          // phases per half on each rung
export const TEAMS_LEFT = [32, 16, 8, 4, 2];
export const FINISH = ['Out in the 3v3 cage', 'Lost at 4v4', 'Lost at 5v5', 'Lost at 6v6', 'Lost the final', 'Academy champion'];
export const ROLES = ['GK', 'CB', 'FB', 'DM', 'CM', 'AM', 'W', 'ST'];
const ACADEMY = ['Premier Academy', 'Elite Academy', 'Prospects', 'Youth Elite', 'High Performance', 'Select', 'Future Stars', 'Next Gen'];
const SQUAD_NAMES = ['Blue Rebels', 'Last Light', 'Zero Hour', 'Wildcards', 'Underdogs', 'Night Owls', 'Iron Kids', 'Free Agents'];
const rnd = () => RNG((Math.random() * 1e9) >>> 0);

// ---------------------------------------------------------------- experience and levels
// your player's growth: a win pays 8, a loss 4, a big performance up to 3 more -- worth more the further you go.
// One growth point = 3 stat points to spend. Tuned so the finish decides the rank you graduate at (see FINISH).
export const RUNG_K = [1, 1.3, 1.6, 1.7, 2.6];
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
    v: 3, stage: 0, top: 0, played: 0, hero: hero.id, squad: [hero, ...need.map(ro => withPersona(rookie(ro, 50, r), r))], record: [], name: r.pick(SQUAD_NAMES), second: false, lostAt: null,
    kit: { jersey: c1, trim: c2, pattern: r.pick(PATTERNS.slice(0, 8)), shorts: r.pick([c1, c2, 2, 3]), sock: r.pick([c1, c2, 2]) },
    crest: { shape: r.int(0, 4), c1, c2, initial: 'A' }, points: 0, phase: 'lobby', opp: null, seed: (Math.random() * 1e9) >>> 0,
  };
  W.run.opp = makeOpponent(W, 0);
}
function withPersona(p, r) { p.persona = p.persona || r.pick(PERSONA_KEYS); return p; }
// runs saved before the ladder: carry on with the new rules
export function migrateRun(run) {
  if (!run) return;
  const h = run.squad.find(p => p.hero);
  if (h && !h.build) { h.build = defaultBuild(h.role); h.points = (h.points || 0) + (run.points || 0); run.points = 0; fixLoadout(h, overall(h)); }
  for (const p of run.squad) { if (!p.build) p.build = defaultBuild(p.role); p.level = p.level || 1; p.xp = p.xp || 0; }
  if (run.v === 3) return;
  // the old 9-rung ladder: carry on in the bracket with this squad
  run.v = 3; run.stage = Math.min(run.stage || 0, STAGES.length - 1); run.top = Math.min(run.top || 0, STAGES.length - 1);
  run.played = Math.min(run.played ?? run.record.length, MATCHES - 1); run.second = false; run.lostAt = null;
  if (run.phase === 'draft' || run.phase === 'graduation') run.phase = 'lobby';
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
    if (p.hero) { const hg = heroGrowth(rung, win, rt); const pts = Math.round(hg.g * 3); p.points = (p.points || 0) + pts; out.heroPts = pts; out.perf = hg.perf; }
    levelRewards(p, ups, out.levels, r);
    if (p.hero) fixLoadout(p, overall(p));
    if (overall(p) > before) out.grew.push({ p, d: overall(p) - before });
  }
  out.sss = awaken(run.squad, res, us, win, out.levels, r);
  run.record.push({ stage: rung, n: STAGES[rung], opp: run.opp.name, gf, ga, win, pens: out.pens, second: run.second });
  run.played++;
  const hero = run.squad.find(p => p.hero), opp = run.opp, oppXI = opp.lineup.map(id => opp.players.find(p => p.id === id)).filter(Boolean);
  const final = rung === STAGES.length - 1;
  out.bracket = null;
  if (win) {
    if (final) { run.finish = 5; run.phase = 'graduation'; out.bracket = 'champion'; return out; }
    // sign one of the team you beat; then up a rung (or, from a second chance, back where you fell as a wildcard)
    run.draft = oppXI.filter(p => p.role !== 'GK' || !run.squad.some(q => q.role === 'GK')).slice(0, 7);
    run.next = run.second ? run.lostAt : rung + 1; out.bracket = run.second ? 'wildcard' : 'up';
    run.second = false; run.lostAt = null; run.phase = 'draft';
  } else {
    // would the winners sign you? your rating and the plays you made
    const rt = ratings[hero.id] ?? 6.2, key = (res.events || []).filter(e => e.player === hero.id && ['goal', 'save', 'tackle', 'intercept', 'dribble', 'block'].includes(e.type)).length;
    const assists = (res.scorers || []).filter(g => g.assist === hero.id).length;
    out.pickChance = Math.max(0.03, Math.min(0.8, 0.08 + (rt - 6.2) * 0.22 + (key + assists * 2) * 0.05));
    if (!final && r() < out.pickChance) {
      // you go with them: their side plus you, one rung up
      run.name = opp.name; run.kit = opp.kit; run.crest = opp.crest;
      run.squad = [hero, ...oppXI.slice(0, STAGES[rung])].slice(0, STAGES[rung + 1]);
      for (const p of run.squad) if (!p.hero) { p.persona = p.persona || 'team'; p.rookie = true; }
      run.stage = rung + 1; run.second = false; run.lostAt = null; out.bracket = 'signed';
    } else {
      // they take one of your team-mates instead
      const mates = run.squad.filter(p => !p.hero).sort((a, b) => overall(b) - overall(a));
      if (mates.length) { const gone = mates[r() < 0.6 ? 0 : r.int(0, mates.length - 1)]; run.squad = run.squad.filter(p => p !== gone); out.taken = gone; }
      if (final) { run.finish = 4; run.phase = 'graduation'; out.bracket = 'runner-up'; return out; }
      if (rung === 0 || run.second || run.usedSecond) { run.finish = run.second ? run.lostAt : rung; run.phase = 'graduation'; out.bracket = 'out'; return out; }
      run.lostAt = rung; run.second = true; run.usedSecond = true; run.stage = rung - 1; out.bracket = 'second';
    }
    run.phase = 'lobby';
  }
  run.top = Math.max(run.top || 0, run.stage, run.next ?? 0);
  out.next = run.next ?? run.stage; out.moved = out.next - rung;
  if (run.played >= MATCHES) { run.finish = run.finish ?? Math.max(0, (run.top || 0)); run.phase = 'graduation'; return out; }
  if (run.phase === 'lobby') run.opp = makeOpponent(W, run.stage);
  return out;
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
export function graduate(W, how, { name, clubId } = {}) {
  const run = W.run, all = run.squad.map(p => ({ ...p, rookie: false, locked: true, points: 0 }));
  // the B cut: nobody under B (70) is signed -- your own player included
  const players = all.filter(p => overall(p) >= B_CUT);
  (W.released = W.released || []).push(...all.filter(p => overall(p) < B_CUT).map(p => p.name));
  W.clubs = W.clubs || []; W.pool = W.pool || [];
  // graduation day: every S-rank graduate gets one last, slim chance to awaken
  const r = rnd(); W.news = W.news || [];
  for (const p of players) if (!p.sss && overall(p) >= 90 && r() < SSS_CHANCE * 1.7) { p.sss = sssFor(p); W.news.push(`AWAKENING! ${p.name} graduated with an SSS skill.`); (W.lastAwaken = W.lastAwaken || []).push(p.id); }
  (W.runs = W.runs || []).push({ name: run.name, record: run.record, hero: all.find(p => p.hero)?.name, survivors: players.length, finish: run.finish });
  if (!players.length) how = 'none';
  if (how === 'club') {
    // a new club: the graduates plus B-rank signings to make up a squad of ten
    const fill = RNG(run.seed + 5), kit = run.kit;
    while (players.length < 10) { const ro = ['GK', 'CB', 'CB', 'FB', 'CM', 'CM', 'W', 'ST', 'AM', 'DM'][players.length]; const q = makePlayer(fill, players.some(x => x.role === 'GK') && ro === 'GK' ? 'CB' : ro, 72, kit, 20 + players.length); liftToB(q, fill); q.locked = true; players.push(q); }
    const id = 1000 + W.clubs.length + (W.runs.length * 10);
    const t = { id, name: name || run.name, short: (name || run.name).replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase(), kit: run.kit, crest: run.crest,
      formation: formationsFor(Math.min(11, Math.max(2, players.length)))[0], mentality: 'balanced', players, lineup: [], budget: 0, mine: true };
    autoLineup(t); t.lineup = t.lineup.slice(0, 11); W.clubs.push(t);
  } else if (how === 'join') {
    const t = W.clubs.find(c => c.id === clubId) || (W.teams || []).find(c => c.id === clubId);
    if (t) { t.players.push(...players); if (W.clubs.includes(t)) fitClub(t); else autoLineup(t); }
  } else if (how === 'pool') W.pool.push(...players);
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
