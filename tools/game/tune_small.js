// Headless tuning for small-sided formats: node tools/game/tune_small.js [n players per side] [matches]
import { newWorld, formationsFor, autoLineup } from '../../js/data.js';
import { runHeadless } from '../../js/engine.js';
const n = +process.argv[2] || 3, N = +process.argv[3] || 20;
const w = newWorld(4242);
let goals = 0, shots = 0, clash = 0, draws = 0;
for (let i = 0; i < N; i++) {
  const mk = t => { const c = JSON.parse(JSON.stringify(t)); c.formation = formationsFor(n)[i % formationsFor(n).length]; autoLineup(c); return c; };
  const h = mk(w.teams[i % 16]), a = mk(w.teams[(i * 7 + 3) % 16]);
  const r = runHeadless(h, a, 900 + i).result();
  goals += r.hg + r.ag; shots += r.stats.shots[0] + r.stats.shots[1]; if (r.hg === r.ag) draws++;
  clash += r.events.filter(e => e.type === 'clash').length;
}
console.log(`${n}v${n}: goals/match ${(goals / N).toFixed(2)}  shots ${(shots / N).toFixed(1)}  clashes ${(clash / N).toFixed(1)}  draws ${draws}/${N}`);
