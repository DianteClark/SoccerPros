// Headless engine tuning: node tools/game/tune.js [matches]
import { newWorld } from '../../js/data.js';
import { runHeadless } from '../../js/engine.js';
const N = +process.argv[2] || 20;
const w = newWorld(12345);
let goals = 0, shots = 0, onT = 0, draws = 0, homeW = 0, t0 = Date.now(), hist = {};
const evc = {};
for (let i = 0; i < N; i++) {
  const h = w.teams[i % 16], a = w.teams[(i * 7 + 3) % 16];
  if (h === a) continue;
  const e = runHeadless(h, a, 1000 + i);
  const r = e.result();
  goals += r.hg + r.ag; shots += r.stats.shots[0] + r.stats.shots[1]; onT += r.stats.onTarget[0] + r.stats.onTarget[1];
  if (r.hg === r.ag) draws++; if (r.hg > r.ag) homeW++;
  hist[`${r.hg}-${r.ag}`] = (hist[`${r.hg}-${r.ag}`] || 0) + 1;
  for (const ev of r.events) evc[ev.type] = (evc[ev.type] || 0) + 1;
}
console.log(`matches ${N}  goals/match ${(goals / N).toFixed(2)}  shots ${(shots / N).toFixed(1)}  onT ${(onT / N).toFixed(1)}  draws ${draws}  homeW ${homeW}  ${((Date.now() - t0) / N).toFixed(0)}ms/match`);
console.log(Object.entries(evc).map(([k, v]) => `${k}:${(v / N).toFixed(1)}`).join('  '));
console.log(Object.entries(hist).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, v]) => k + ' x' + v).join(', '));
