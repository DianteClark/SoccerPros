// Simulate whole Academy ladder runs headlessly: node tools/game/tune_camp.js [runs] [mode]
// mode: real (engine decides) | win (every match won) | lose30 (30% wins) ; spend: balanced or focused (core two stats first)
import { newWorld, syncPID, OUTFIELD_STATS, GK_STATS, overall, grade, ROLE_BOOST } from '../../js/data.js';
import { Engine } from '../../js/engine.js';
import * as C from '../../js/campaign.js';
const N = +process.argv[2] || 10, MODE = process.argv[3] || 'real', SPEND = process.argv[4] || 'balanced';
const W = newWorld(77); syncPID(W);
const ends = [], wins = [], tops = [], lv = [], sq = []; let sssN = 0;
for (let i = 0; i < N; i++) {
  const hero = C.newHero(C.ROLES[(i * 3 + 1) % C.ROLES.length]); C.startRun(W, hero);
  let w = 0;
  const keys = hero.role === 'GK' ? GK_STATS : OUTFIELD_STATS, prof = ROLE_BOOST(hero.role);
  const core = keys.slice().sort((a, b) => (prof[b] || 0) - (prof[a] || 0)).slice(0, 2);
  while (W.run && W.run.phase !== 'graduation') {
    const run = W.run;
    for (let k = 0; hero.points > 0 && k < 400; k++) {
      let opts = keys.filter(s => hero.stats[s] < 100);
      if (SPEND === 'focused') { const c = core.filter(s => hero.stats[s] < 99); if (c.length) opts = c; }
      opts.sort((a, b) => hero.stats[a] - hero.stats[b]);
      if (!opts.length || !C.spendPoint(hero, opts[0])) break;
    }
    const t = C.runTeam(run), stage = run.stage;
    let res;
    if (MODE === 'real') {
      const E = new Engine(t, run.opp, 1000 + i * 31 + run.played, { knockout: true });
      let g = 0; while (!E.done && g++ < 500000) { E.clearHighlight(); E.step(1 / 30); }
      res = E.result();
    } else {
      const win = MODE === 'win' || (MODE === 'lose30' && Math.random() < 0.3);
      const ev = [];
      for (const p of t.lineup) for (let k = 0; k < 6; k++) ev.push({ player: p, type: ['dribble', 'shot', 'tackle', 'link', 'save', 'dash'][(k + p) % 6] });
      res = { hg: win ? 2 : 0, ag: win ? 0 : 2, events: ev, scorers: [], ratings: Object.fromEntries(t.lineup.map(id => [id, win ? 7 : 6.2])), lineups: [t.lineup, []] };
    }
    const out = C.afterMatch(W, res, 0); if (out.sss) sssN++;
    if (out.win) w++;
    if (W.run && W.run.phase === 'draft') C.draftPick(W.run, W.run.draft[0]);
  }
  const run = W.run;
  ends.push(overall(hero)); wins.push(w); tops.push(run.stage); lv.push(hero.level);
  sq.push(Math.round(run.squad.filter(p => !p.hero).reduce((a, p) => a + overall(p), 0) / Math.max(1, run.squad.length - 1)));
  W.run = null;
}
const avg = a => (a.reduce((x, y) => x + y, 0) / a.length).toFixed(1);
console.log(`${MODE}/${SPEND}: hero overall avg ${avg(ends)} [${ends.map(v => grade(v) + v).join(' ')}]  wins ${avg(wins)}/18  final rung ${avg(tops)}  level ${avg(lv)}  rookies avg ${avg(sq)}  SSS awakenings ${sssN} in ${N} runs`);
