// Ego / SSS sanity: node tools/game/tune_ego.js [matches]
// home side gets elite players (one per Ego type) and an SSS squad; away is a normal league side.
import { newWorld } from '../../js/data.js';
import { runHeadless } from '../../js/engine.js';
const N = +process.argv[2] || 10, w = newWorld(4242), ev = {}, by = {};
let goals = [0, 0];
for (let i = 0; i < N; i++) {
  const h = JSON.parse(JSON.stringify(w.teams[i % 16])), a = w.teams[(i + 5) % 16];
  const xi = h.lineup.map(id => h.players.find(p => p.id === id));
  const set = (p, st, sss, build) => { for (const k of st) p.stats[k] = 92; if (sss) p.sss = sss; if (build) p.build = build; };
  const f = xi.filter(p => p.role !== 'GK');
  set(f[f.length - 1], ['shoot', 'offense'], i % 2 ? 'field_shot' : null, 'fw_sniper');
  set(f[f.length - 2], ['dribble', 'speed'], i % 3 === 0 ? 'phantom' : null, 'fw_dribbler');
  set(f[f.length - 3], ['speed', 'offense'], i % 3 === 1 ? 'flash_step' : null, 'fw_speedster');
  set(f[f.length - 4], ['pass', 'offense'], i % 3 === 2 ? 'metavision' : 'zero_pass', 'mf_visionary');
  set(f[0], ['defense', 'speed'], null, 'df_iron');
  const g = xi.find(p => p.role === 'GK'); set(g, ['save', 'reaction'], i % 4 === 0 ? 'absolute' : null, 'gk_iron');
  const e = runHeadless(h, a, 900 + i), r = e.result();
  goals[0] += r.hg; goals[1] += r.ag;
  for (const x of r.events) if (['ego', 'sss', 'sss_chain'].includes(x.type)) { const k = x.type + ':' + (x.sss || x.kind); ev[k] = (ev[k] || 0) + 1; }
  for (const x of r.events) if (x.type === 'goal') { const sh = r.events.filter(y => y.t <= x.t && ['ego', 'sss'].includes(y.type) && x.t - y.t < 60 && y.team === x.team).pop(); if (sh) { const k = sh.type + ':' + (sh.sss || sh.kind); by[k] = (by[k] || 0) + 1; } }
}
console.log(`goals home(elite) ${(goals[0] / N).toFixed(2)} away ${(goals[1] / N).toFixed(2)}`);
console.log('moments/match', Object.entries(ev).map(([k, v]) => `${k} ${(v / N).toFixed(2)}`).join('  '));
console.log('goals within 60 match-s of a moment', JSON.stringify(by));
