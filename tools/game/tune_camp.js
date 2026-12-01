// Simulate whole Academy runs headlessly: node tools/game/tune_camp.js [runs]
import { newWorld, syncPID, OUTFIELD_STATS, GK_STATS } from '../../js/data.js';
import { Engine } from '../../js/engine.js';
import * as C from '../../js/campaign.js';
const N = +process.argv[2] || 20;
const W = newWorld(77); syncPID(W);
const stageW = [0, 0, 0, 0, 0, 0], ends = [];
for (let i = 0; i < N; i++) {
  const hero = C.newHero(C.ROLES[i % C.ROLES.length]); C.startRun(W, hero);
  while (W.run && W.run.phase !== 'graduation') {
    const run = W.run;
    for (let k = 0; run.points > 0 && k < 50; k++) { const ks = hero.role === 'GK' ? GK_STATS : OUTFIELD_STATS; const opts = ks.filter(s => (hero.stats[s] || 0) < 99).sort((a, b) => (hero.stats[b] || 0) - (hero.stats[a] || 0)); if (!opts.length || !C.spendPoint(run, opts[run.points % Math.min(2, opts.length)])) break; }
    const t = C.runTeam(run), stage = run.stage;
    const E = new Engine(t, run.opp, 1000 + i * 31 + stage, { knockout: true });
    let g = 0; while (!E.done && g++ < 500000) { E.clearHighlight(); E.step(1 / 30); }
    const res = E.result();
    const out = C.afterMatch(W, res, 0);
    if (out.win) stageW[stage]++;
    if (W.run && W.run.phase === 'draft') C.draftPick(W.run, W.run.draft[0]);
  }
  ends.push(W.run.squad.length); W.run = null;
}
console.log('win% by stage', stageW.map(w => Math.round(100 * w / N)).join(' '), ' avg survivors', (ends.reduce((a, b) => a + b, 0) / N).toFixed(1), ' dist', ends.sort((a, b) => a - b).join(','));
