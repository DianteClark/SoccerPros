// Team-shape metrics: node tools/game/shape.js [matches]
// Samples every 0.5 s of live open play and reports how a side is spread around the ball.
import { newWorld } from '../../js/data.js';
import { Engine, LEN, WID } from '../../js/engine.js';
const N = +process.argv[2] || 6;
const w = newWorld(12345);
const acc = { inP: [], outP: [] };
const push = (k, o) => acc[k].push(o);
for (let i = 0; i < N; i++) {
  const h = w.teams[i % 16], a = w.teams[(i * 7 + 3) % 16];
  if (h === a) continue;
  const e = new Engine(h, a, 2000 + i);
  let t = 0, guard = 0;
  while (!e.done && guard++ < 400000) {
    if (e.highlight) e.clearHighlight();
    e.step(1 / 30); t += 1 / 30;
    if (t < 0.5) continue; t = 0;
    const b = e.ball;
    if (e.restart || e.pendingGoal || !b.owner) continue;
    for (const side of [0, 1]) {
      const P = e.players.filter(p => p.side === side && !p.gk);
      const xs = P.map(p => p.x).sort((x, y) => x - y), ys = P.map(p => p.y).sort((x, y) => x - y);
      const near = P.filter(p => Math.hypot(p.x - b.x, p.y - b.y) < 8).length;
      let nn = 0, clump = 0;
      for (const p of P) {
        let m = 1e9; for (const q of P) if (q !== p) m = Math.min(m, Math.hypot(q.x - p.x, q.y - p.y));
        nn += m; if (m < 3.5) clump++;
      }
      // how many of our players are in the 15 m around the ball (both teams' bunching)
      push(b.owner.side === side ? 'inP' : 'outP', { width: ys[ys.length - 1] - ys[0], length: xs[xs.length - 1] - xs[0], near, nn: nn / P.length, clump });
    }
  }
}
const avg = (arr, k) => arr.reduce((s, o) => s + o[k], 0) / arr.length;
for (const [k, label] of [['inP', 'in possession'], ['outP', 'out of possession']]) {
  const A = acc[k];
  console.log(`${label.padEnd(18)} width ${avg(A, 'width').toFixed(1)} m  length ${avg(A, 'length').toFixed(1)} m  within 8 m of ball ${avg(A, 'near').toFixed(2)}  nearest team-mate ${avg(A, 'nn').toFixed(1)} m  clumped (<3.5 m) ${avg(A, 'clump').toFixed(2)}  samples ${A.length}`);
}
console.log(`pitch ${LEN}x${WID}`);
