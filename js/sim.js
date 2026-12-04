// Match engine: minute-by-minute, stat-driven. Produces a result and an event log the viewer can play back.
import { RNG, formationRoles, ROLE_GROUP, unlockedMoves, prettyMove } from './data.js';
import { runWegoHeadless } from './wego.js';
import { as7 } from './data.js';

const avg = a => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);

export function xi(t) {
  const roles = formationRoles(t.formation);
  return t.lineup.map((id, i) => ({ p: t.players.find(p => p.id === id), slot: i, role: roles[i] }));
}

function ratings(t) {
  const L = xi(t);
  const outf = L.filter(x => x.role !== 'GK').map(x => x.p);
  const g = grp => { const ps = L.filter(x => ROLE_GROUP[x.role] === grp).map(x => x.p); return ps.length ? ps : outf; };   // 8v8 shapes can skip a line
  const fit = p => 0.85 + 0.15 * (p.fitness / 100);
  const fw = g('FW').concat(L.filter(x => x.role === 'AM').map(x => x.p));
  const mf = g('MF'), df = g('DF');
  const gk = L.find(x => x.role === 'GK').p;
  const att = avg(fw.map(p => (p.stats.offense * 0.45 + p.stats.shoot * 0.3 + p.stats.dribble * 0.15 + p.stats.speed * 0.1) * fit(p)));
  const mid = avg(mf.map(p => (p.stats.pass * 0.45 + p.stats.dribble * 0.2 + p.stats.defense * 0.2 + p.stats.offense * 0.15) * fit(p)));
  const def = avg(df.map(p => (p.stats.defense * 0.6 + p.stats.speed * 0.25 + p.stats.pass * 0.15) * fit(p))) + (gk.stats.coaching - 60) * 0.06;
  const gkr = (gk.stats.save * 0.3 + gk.stats.block * 0.2 + gk.stats.catch * 0.1 + gk.stats.position * 0.2 + gk.stats.reaction * 0.2);
  const ment = { defensive: [0.85, 0.82], balanced: [1, 1], attacking: [1.15, 1.18] }[t.mentality || 'balanced'];
  return { L, att, mid, def, gk, gkr, ment };
}

function weighted(r, items, w) {
  const tot = items.reduce((a, x) => a + Math.max(0.01, w(x)), 0);
  let k = r() * tot;
  for (const x of items) { k -= Math.max(0.01, w(x)); if (k <= 0) return x; }
  return items[items.length - 1];
}

function pickMove(r, p, cat, flashy = 0.5) {
  const ms = unlockedMoves(p.stats ? p : p, cat);
  if (!ms.length) return null;
  // later entries in MOVE_UNLOCKS are flashier; bias toward them for great players
  return r() < flashy ? ms[ms.length - 1 - Math.floor(r() * Math.min(3, ms.length))] : r.pick(ms);
}

// every fixture is played 7v7 by the simultaneous-turn engine (AI on both sides, no playback): one game, one set of rules
export function simulate(home, away, seed, { detail = true, engine = null } = {}) {
  const e = runWegoHeadless(as7(home), as7(away), seed, engine || {});
  const res = e.result();
  const byId = id => home.players.find(p => p.id === id) || away.players.find(p => p.id === id);
  for (const g of res.scorers) { if (g.id != null && byId(g.id)) byId(g.id).goals++; if (g.assist != null && byId(g.assist)) byId(g.assist).assists++; }
  const r = RNG(seed * 3 + 1);
  for (const ids of res.lineups) for (const id of ids) { const p = byId(id); if (!p) continue; p.apps++; p.fitness = Math.max(55, p.fitness - 18 - Math.floor(r() * 8)); }
  if (!detail) res.events = res.events.filter(ev => ev.type === 'goal');
  res.live = false;
  return res;
}
export function simulateOld(home, away, seed, { detail = true } = {}) {
  const r = RNG(seed);
  const H = ratings(home), A = ratings(away);
  const side = [{ t: home, R: H, goals: 0, shots: 0, onT: 0, poss: 0 }, { t: away, R: A, goals: 0, shots: 0, onT: 0, poss: 0 }];
  const events = [];
  const ev = (min, type, team, extra = {}) => { if (detail || type === 'goal') events.push({ min, type, team, ...extra }); };
  ev(0, 'kickoff', 0, { text: `Kick-off! ${home.name} vs ${away.name}` });
  for (let min = 1; min <= 90; min++) {
    if (min === 46) ev(45, 'halftime', 0, { text: `Half-time: ${side[0].goals}-${side[1].goals}` });
    const pm = [H.mid ** 1.4 * 1.04, A.mid ** 1.4];
    const pi = r() < pm[0] / (pm[0] + pm[1]) ? 0 : 1;
    const S = side[pi], O = side[1 - pi];
    S.poss++;
    const ratio = (S.R.att / O.R.def);
    const pChance = 0.25 * Math.pow(ratio, 1.35) * S.R.ment[0] * (O.R.ment[1] < 1 ? 0.92 : O.R.ment[1] > 1 ? 1.08 : 1);
    if (r() >= pChance) {
      if (detail && r() < 0.18) {
        const p = weighted(r, S.R.L.filter(x => x.role !== 'GK'), x => x.p.stats.pass).p;
        ev(min, 'build', pi, { player: p.id, move: pickMove(r, p, 'passes', 0.3), text: '' });
      }
      continue;
    }
    // a chance: creator, finisher, maybe a duel first
    // tiny formats may have no midfield or no back line: fall back to whoever is out there
    const nonGK = L => L.filter(x => x.role !== 'GK'), or = (a, b) => (a.length ? a : b.length ? b : null);
    const attackers = or(S.R.L.filter(x => ['FW', 'MF'].includes(ROLE_GROUP[x.role])), nonGK(S.R.L)) || S.R.L;
    const creator = weighted(r, attackers, x => x.p.stats.pass ** 2).p;
    const shooter = weighted(r, or(attackers.filter(x => x.p !== creator), attackers) || attackers, x => (x.p.stats.offense * (x.p.stats.shoot || 40)) * (ROLE_GROUP[x.role] === 'FW' ? 1.6 : 0.8)).p;
    const defender = weighted(r, or(O.R.L.filter(x => ROLE_GROUP[x.role] === 'DF' || x.role === 'DM'), nonGK(O.R.L)) || O.R.L, x => x.p.stats.defense || 50).p;
    const passMove = pickMove(r, creator, 'passes', creator.stats.pass / 140);
    ev(min, 'pass', pi, { player: creator.id, to: shooter.id, move: passMove, text: `${creator.name} picks out ${shooter.name}${passMove && passMove !== 'short_pass' ? ' with a ' + prettyMove(passMove).toLowerCase() : ''}.` });
    if (r() < 0.45) {
      const duel = (shooter.stats.dribble + shooter.stats.speed * 0.4) - (defender.stats.defense + defender.stats.speed * 0.3) + r.norm(0, 14);
      if (duel < 0) {
        const dm = pickMove(r, defender, 'defense', defender.stats.defense / 130);
        ev(min, 'tackle', 1 - pi, { player: defender.id, victim: shooter.id, move: dm, text: `${defender.name} wins it back${dm ? ' — ' + prettyMove(dm) + '!' : '.'}` });
        continue;
      }
      const mv = pickMove(r, shooter, 'dribbles', shooter.stats.dribble / 120);
      ev(min, 'dribble', pi, { player: shooter.id, victim: defender.id, move: mv, text: `${shooter.name} skins ${defender.name}${mv ? ' with a ' + prettyMove(mv) + '!' : '!'}` });
    }
    S.shots++;
    const shotMove = pickMove(r, shooter, 'shots', shooter.stats.shoot / 115);
    const q = 0.30 + (shooter.stats.shoot - O.R.gkr) * 0.011 + (shooter.stats.offense - 70) * 0.003 + r.norm(0, 0.07);
    const onTarget = r() < 0.2 + shooter.stats.shoot * 0.004;
    ev(min, 'shot', pi, { player: shooter.id, move: shotMove, text: `${shooter.name} shoots${shotMove ? ' — ' + prettyMove(shotMove) + '!' : '!'}` });
    if (!onTarget) { ev(min, 'miss', pi, { player: shooter.id, text: 'Just wide!' }); continue; }
    S.onT++;
    if (r() < Math.max(0.07, Math.min(0.55, q / 1.3))) {
      S.goals++;
      shooter.goals++; creator.assists++;
      ev(min, 'goal', pi, { player: shooter.id, assist: creator.id, move: shotMove, score: [side[0].goals, side[1].goals],
        text: `GOAL! ${shooter.name} (${S.t.short}) — ${side[0].goals}-${side[1].goals}` });
    } else {
      const km = pickMove(r, O.R.gk, 'keeper', O.R.gk.stats.save / 120);
      ev(min, 'save', 1 - pi, { player: O.R.gk.id, shooter: shooter.id, move: km, text: `Saved by ${O.R.gk.name}${km ? ' — ' + prettyMove(km) + '!' : '!'}` });
    }
  }
  ev(90, 'fulltime', 0, { text: `Full-time: ${home.name} ${side[0].goals}-${side[1].goals} ${away.name}` });
  for (const s of side) for (const x of s.R.L) { x.p.apps++; x.p.fitness = Math.max(55, x.p.fitness - 18 - Math.floor(r() * 8)); }
  const tot = side[0].poss + side[1].poss || 1;
  return { hg: side[0].goals, ag: side[1].goals, events,
    stats: { possession: [Math.round(100 * side[0].poss / tot), Math.round(100 * side[1].poss / tot)], shots: [side[0].shots, side[1].shots], onTarget: [side[0].onT, side[1].onT] } };
}

// weekly recovery + training growth
export function weeklyUpdate(world, r, focus = {}) {
  for (const t of world.teams) for (const p of t.players) {
    p.fitness = Math.min(100, p.fitness + 22);
    if (p.injured > 0) p.injured--;
    const youth = p.age < 24 ? 1 : p.age < 29 ? 0.5 : 0.15;
    const keys = Object.keys(p.stats);
    const f = focus[t.id];
    const growth = Math.max(0, (p.potential - avg(keys.map(k => p.stats[k]))) / 40) * youth;
    for (const k of keys) {
      let ch = growth * 0.35 * r();
      if (f && f === k) ch *= 3;
      if (p.age > 31) ch -= 0.08 * r();
      p.stats[k] = Math.max(20, Math.min(99, p.stats[k] + ch));
    }
  }
}
