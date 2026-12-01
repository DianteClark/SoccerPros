// Career systems: player values, transfers, the knockout cup, season rollover.
import { overall, RNG, ROLE_GROUP, autoLineup, makePlayer, syncPID, teamStrength } from './data.js';
import { simulate } from './sim.js';

// ---------------------------------------------------------------- money
export function value(p) {
  const o = overall(p);
  const base = Math.pow(Math.max(0, o - 40) / 45, 3) * 18e6;
  const age = p.age < 21 ? 1.45 : p.age < 24 ? 1.25 : p.age < 29 ? 1 : p.age < 32 ? 0.7 : 0.4;
  const pot = Math.max(0, p.potential - o) * (p.age < 24 ? 0.018 : 0.006);
  return Math.max(50e3, Math.round(base * age * (1 + pot) / 1e4) * 1e4);
}
export const money = v => v >= 1e6 ? `£${(v / 1e6).toFixed(v >= 1e7 ? 0 : 1)}M` : `£${Math.round(v / 1e3)}K`;

// players other clubs are willing to sell: not in their best XI unless the fee is big, squad above 12
export function market(W, myId, filter = {}) {
  const list = [];
  for (const t of W.teams) {
    if (t.id === myId || t.players.length <= 12) continue;
    for (const p of t.players) {
      const starter = t.lineup.includes(p.id);
      const fee = Math.round(value(p) * (starter ? 1.6 : 1.15) / 1e4) * 1e4;
      list.push({ p, t, fee, starter });
    }
  }
  return list.filter(x => (!filter.group || ROLE_GROUP[x.p.role] === filter.group) && (!filter.max || x.fee <= filter.max))
    .sort((a, b) => overall(b.p) - overall(a.p));
}

export function buy(W, myId, item) {
  const me = W.teams.find(t => t.id === myId), { p, t, fee } = item;
  if (me.budget < fee) return 'Not enough budget.';
  if (me.players.length >= 20) return 'Squad is full (20).';
  if (t.players.length <= 12) return `${t.name} won't sell: squad too small.`;
  me.budget -= fee; t.budget += fee;
  t.players = t.players.filter(x => x !== p); me.players.push(p);
  p.num = freeNumber(me, p.num);
  autoLineup(t);
  W.news.push(`Transfer: ${p.name} joins ${me.name} from ${t.name} for ${money(fee)}.`);
  return null;
}

// selling: the richest club that needs the position pays up to 90% of value
export function sellOffer(W, myId, p) {
  const v = value(p);
  const buyers = W.teams.filter(t => t.id !== myId && t.players.length < 18 && t.budget >= v * 0.7)
    .sort((a, b) => b.budget - a.budget);
  if (!buyers.length) return null;
  const t = buyers[(p.id * 7) % Math.min(3, buyers.length)];
  return { t, fee: Math.min(t.budget, Math.round(v * (0.75 + ((p.id * 13) % 16) / 100) / 1e4) * 1e4) };
}
export function sell(W, myId, p, offer) {
  const me = W.teams.find(t => t.id === myId);
  if (me.players.length <= 11) return 'Keep at least 11 players.';
  me.players = me.players.filter(x => x !== p); offer.t.players.push(p);
  me.budget += offer.fee; offer.t.budget -= offer.fee;
  p.num = freeNumber(offer.t, p.num);
  autoLineup(me); autoLineup(offer.t);
  W.news.push(`Transfer: ${p.name} sold to ${offer.t.name} for ${money(offer.fee)}.`);
  return null;
}
function freeNumber(t, want) {
  const used = new Set(t.players.map(p => p.num));
  if (!used.has(want)) return want;
  for (let n = 2; n < 99; n++) if (!used.has(n)) return n;
  return want;
}

// ---------------------------------------------------------------- the cup (16 teams, knockout, one leg, penalties on a draw)
export const CUP_WEEKS = [4, 11, 18, 25];                  // after league weeks 5, 12, 19, 26
export const CUP_ROUNDS = ['Round of 16', 'Quarter-final', 'Semi-final', 'Final'];
export const CUP_NAME = 'Pixel Cup';

export function newCup(W) {
  const r = RNG(W.seed * 31 + W.season);
  const ids = W.teams.map(t => t.id);
  for (let i = ids.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [ids[i], ids[j]] = [ids[j], ids[i]]; }
  const ties = [];
  for (let i = 0; i < ids.length; i += 2) ties.push({ home: ids[i], away: ids[i + 1] });
  W.cup = { season: W.season, round: 0, rounds: [ties], winner: null };
}

function shootout(r, home, away) {
  let h = 0, a = 0;
  const kp = t => { const k = t.players.find(p => p.id === t.lineup[0]); return k && k.stats.save ? k.stats.save : 65; };
  const shooters = t => t.lineup.slice(1).map(id => t.players.find(p => p.id === id)).sort((x, y) => (y.stats.shoot || 0) - (x.stats.shoot || 0));
  const hs = shooters(home), as = shooters(away);
  for (let k = 0; k < 20; k++) {
    const pH = 0.78 + ((hs[k % hs.length].stats.shoot || 60) - kp(away)) / 250, pA = 0.78 + ((as[k % as.length].stats.shoot || 60) - kp(home)) / 250;
    if (r() < pH) h++; if (r() < pA) a++;
    if (k === 4 && h !== a) break;
    if (k > 4 && h !== a) break;
    if (k < 4 && (h > a + (5 - k - 1) || a > h + (5 - k - 1))) break;
  }
  return [h, a];
}

// play this week's cup round if there is one; myResult (optional) is the user's own tie already played
export function playCupRound(W, team, myResult = null) {
  const C = W.cup;
  if (!C || C.winner != null || C.season !== W.season) return null;
  const ri = CUP_WEEKS.indexOf(W.week);
  if (ri < 0 || ri !== C.round) return null;
  const ties = C.rounds[ri];
  const r = RNG(W.seed * 97 + W.season * 13 + ri);
  const winners = [];
  for (const tie of ties) {
    const H = team(tie.home), A = team(tie.away);
    autoLineupIfAI(W, H); autoLineupIfAI(W, A);
    const mine = tie.home === W.myTeam || tie.away === W.myTeam;
    const res = mine && myResult ? myResult : simulate(H, A, (W.seed * 7 + W.season * 101 + ri * 17 + tie.home * 3 + tie.away) >>> 0, { detail: false });
    tie.hg = res.hg; tie.ag = res.ag;
    if (res.hg === res.ag) { const [ph, pa] = res.pens || shootout(r, H, A); tie.pens = [ph, pa]; tie.win = ph > pa ? tie.home : tie.away; }
    else tie.win = res.hg > res.ag ? tie.home : tie.away;
    winners.push(tie.win);
    if (mine) W.news.push(`${CUP_NAME} ${CUP_ROUNDS[ri]}: ${H.name} ${tie.hg}-${tie.ag} ${A.name}${tie.pens ? ` (${tie.pens[0]}-${tie.pens[1]} pens)` : ''} — ${tie.win === W.myTeam ? 'through!' : 'knocked out.'}`);
  }
  if (winners.length === 1) {
    C.winner = winners[0];
    const t = team(C.winner); t.budget += 5e6; t.trophies = (t.trophies || []).concat(`${CUP_NAME} S${W.season}`);
    W.news.push(`🏆 ${t.name} win the ${CUP_NAME}!`);
  } else {
    const next = [];
    for (let i = 0; i < winners.length; i += 2) next.push({ home: winners[i], away: winners[i + 1] });
    C.rounds.push(next); C.round++;
    for (const id of winners) team(id).budget += [4e5, 8e5, 1.5e6][ri] || 0;
  }
  return ties;
}
function autoLineupIfAI(W, t) { if (t.id !== W.myTeam) autoLineup(t); }

// the user's next cup tie (if this week has one and they're still in)
export function myCupTie(W) {
  const C = W.cup;
  if (!C || C.winner != null || C.season !== W.season) return null;
  const ri = CUP_WEEKS.indexOf(W.week);
  if (ri < 0 || ri !== C.round) return null;
  return C.rounds[ri].find(t => t.home === W.myTeam || t.away === W.myTeam) || null;
}

// ---------------------------------------------------------------- season end: prize money, retirements, youth intake
export function seasonPrizes(W, tableRows, team) {
  tableRows.forEach((row, i) => {
    const t = team(row.id);
    t.budget += Math.round((16 - i) * 6e5 + (i === 0 ? 8e6 : 0));
    if (i === 0) { t.trophies = (t.trophies || []).concat(`League S${W.season}`); W.news.push(`🏆 ${t.name} are league champions!`); }
  });
}

// ---------------------------------------------------------------- rollover: retirements and youth intake
export function seasonRollover(W) {
  syncPID(W);
  const r = RNG(W.seed * 71 + W.season * 7);
  const groups = { GK: ['GK'], DF: ['CB', 'FB'], MF: ['DM', 'CM', 'AM'], FW: ['W', 'ST'] };
  const want = { GK: 3, DF: 7, MF: 7, FW: 5 };
  for (const t of W.teams) {
    const retired = t.players.filter(p => p.age >= 36 || (p.age >= 33 && r() < (p.age - 31) * 0.18));
    t.players = t.players.filter(p => !retired.includes(p));
    if (t.id === W.myTeam && retired.length) W.news.push(`Retired: ${retired.map(p => p.name).join(', ')}. Thank you!`);
    autoLineup(t);
    const lvl = Math.max(45, teamStrength(t) - 12);
    const intake = [];
    const need = () => Object.keys(want).sort((a, b) => (t.players.filter(p => ROLE_GROUP[p.role] === a).length - want[a]) - (t.players.filter(p => ROLE_GROUP[p.role] === b).length - want[b]))[0];
    while (t.players.length < 14 || intake.length < (t.id === W.myTeam ? 2 : 1)) {
      const g = need(), role = groups[g][Math.floor(r() * groups[g].length)];
      const used = new Set(t.players.map(p => p.num));
      let num = 2; while (used.has(num)) num++;
      const p = makePlayer(r, role, lvl, t.kit, num);
      p.age = 16 + Math.floor(r() * 3); p.potential = Math.min(99, overall(p) + 10 + Math.floor(r() * 22));
      t.players.push(p); intake.push(p);
      if (t.players.length >= 18) break;
    }
    if (t.id === W.myTeam) W.news.push(`Academy graduates: ${intake.map(p => `${p.name} (${p.role}, pot ${p.potential})`).join(', ')}.`);
    autoLineup(t);
  }
}

// AI clubs do business too (a couple of deals every few weeks)
export function aiTransfers(W) {
  if (W.week % 4 !== 2) return;
  const r = RNG(W.seed * 17 + W.season * 101 + W.week);
  const ai = W.teams.filter(t => t.id !== W.myTeam);
  for (let k = 0; k < 2; k++) {
    const buyer = ai.filter(t => t.players.length < 18).sort((a, b) => b.budget - a.budget)[Math.floor(r() * 4)];
    if (!buyer) continue;
    const opts = market(W, buyer.id, { max: buyer.budget }).filter(x => x.t.id !== W.myTeam && x.t !== buyer && overall(x.p) > teamStrength(buyer) - 4);
    if (!opts.length) continue;
    const pick = opts[Math.floor(r() * Math.min(6, opts.length))];
    buy(W, buyer.id, pick);
    autoLineup(buyer);
  }
}

// ---------------------------------------------------------------- the board
export function boardTarget(W) {
  const rank = W.teams.slice().sort((a, b) => teamStrength(b) - teamStrength(a)).findIndex(t => t.id === W.myTeam) + 1;
  const target = rank <= 2 ? 1 : rank <= 4 ? 4 : rank <= 8 ? 8 : rank <= 12 ? 12 : 14;
  const text = { 1: 'Win the league', 4: 'Finish in the top 4', 8: 'Finish in the top half', 12: 'Finish 12th or better', 14: 'Avoid the bottom two' }[target];
  return { target, text, rank };
}
export function newBoard(W) {
  const b = boardTarget(W);
  W.board = { season: W.season, target: b.target, text: b.text, confidence: Math.max(55, W.board ? W.board.confidence : 60), sacked: false };
}
// after each league result of the user's team
export function boardReact(W, res, home, away, pos) {
  const B = W.board; if (!B) return;
  const mine = home.id === W.myTeam ? 0 : 1;
  const [f, a] = mine ? [res.ag, res.hg] : [res.hg, res.ag];
  const opp = mine ? home : away, me = mine ? away : home;
  const diff = (teamStrength(opp) - teamStrength(me)) / 4;           // credit for beating stronger sides
  let d = f > a ? 3 + Math.max(0, diff) : f === a ? 0.5 + diff * 0.4 : -4 + Math.max(0, diff) * 0.5;
  d += (B.target - pos) * 0.25;                                       // where we sit vs the target
  B.confidence = Math.max(0, Math.min(100, Math.round(B.confidence + d)));
  if (B.confidence <= 8 && W.week > 6) B.sacked = true;
}
export function boardSeasonEnd(W, pos) {
  const B = W.board; if (!B) return;
  const d = (B.target - pos) * 6 + (pos <= B.target ? 12 : -8);
  B.confidence = Math.max(0, Math.min(100, B.confidence + d));
  W.news.push(pos <= B.target ? `The board is delighted: target (${B.text.toLowerCase()}) achieved.` : `The board is disappointed: target was to ${B.text.toLowerCase()}.`);
  if (B.confidence <= 15) B.sacked = true;
}
export function jobOffers(W) {
  const mine = W.teams.find(t => t.id === W.myTeam);
  return W.teams.filter(t => t.id !== W.myTeam && teamStrength(t) < teamStrength(mine)).sort((a, b) => teamStrength(a) - teamStrength(b)).slice(0, 3);
}
