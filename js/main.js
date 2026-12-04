// SoccerPros — app shell, screens, saving.
import { RNG, newWorld, table, autoLineup, overall, rating, grade, OUTFIELD_STATS, OUTFIELD_LABELS, GK_STATS, GK_LABELS,
  FORMATIONS, LEGACY_FORMATION, formationRoles, formationsFor, ROLE_GROUP, unlockedMoves, prettyMove, KIT_COLOURS, PATTERNS, teamStrength, syncPID, makePlayer, SQUAD_ROLES, HAIR_COL, BOOTS, SKIN, MOVE_UNLOCKS, as7, SEVEN, liftToB, B_CUT, posLabel, POS_LABEL } from './data.js';
import { crestImage } from './sprites.js';
import { keepAwake } from './awake.js';
import { VERSION, BUILD } from './version.js';
import { nesReady, nesAtlas, nesFrame, nesLook, nesMoveFor, HAIR_SHAPES } from './nes3.js';
import { simulate, weeklyUpdate } from './sim.js';
import { LiveMatch } from './live.js';
import { ARENAS } from './engine.js';
import { ArcadeUI } from './arcadeui.js';
import * as RUN from './run.js';
import { PERSONAS, PERSONA_KEYS } from './personas.js';
import { abilitiesOf, nextAbility, TIERS, TYPES, checkEvolutions, ABILITY_BY_ID } from './abilities.js';
import { EGO, SSS, egoKind, sssFor, egoStatFor } from './ego.js';
import { BUILDS, buildsFor, buildOf, pointCost, isCore, TRAITS, activeOptions, passiveOptions, fixLoadout, slotCount, slotDesc, lockedTraits } from './builds.js';
import * as CAMP from './campaign.js';
import { value, money, market, buy, sellOffer, sell, newCup, playCupRound, myCupTie, CUP_WEEKS, CUP_ROUNDS, CUP_NAME, seasonPrizes, seasonRollover, aiTransfers, newBoard, boardReact, boardSeasonEnd, jobOffers } from './career.js';

const $ = s => document.querySelector(s);
const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v; else if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'html') e.innerHTML = v; else e.setAttribute(k, v);
  }
  for (const k of kids.flat()) if (k != null) e.append(k.nodeType ? k : document.createTextNode(k));
  return e;
};
const SAVE = 'soccerpros-save-v1';
let W = null;            // world
let view = null;         // running match view
const rgb = c => `rgb(${c.join(',')})`;
const team = id => W.teams.find(t => t.id === id) || (W.clubs || []).find(t => t.id === id);
const me = () => team(W.myTeam);
const abChip = (a, full = false) => el('span', { class: `abchip t-${a.tier}`, title: `${a.tier} · ${TYPES[a.type].name} · ${a.desc}` },
  el('b', {}, a.tier), ` ${TYPES[a.type].icon} `, full ? a.name : a.name.split(' ')[0]);
const sssChip = (p, full = false) => p && p.sss && SSS[p.sss] ? el('span', { class: 'abchip t-SSS', title: SSS[p.sss].desc }, el('b', {}, 'SSS'), ' ', full ? SSS[p.sss].name.replace('SSS: ', '') : SSS[p.sss].short.split(' ')[0]) : '';
const gradeEl = v => el('span', { class: 'grade g-' + grade(v) }, grade(v));
const save = () => localStorage.setItem(SAVE, JSON.stringify(W));

// ---------------------------------------------------------------- crest (procedural until the art set lands)
function crest(t, size = 28) {
  const c = el('canvas', { width: 32, height: 32, class: 'crest', style: `width:${size}px;height:${size}px;image-rendering:pixelated` });
  const c1 = KIT_COLOURS[t.crest.c1], c2 = KIT_COLOURS[t.crest.c2];
  const light = x => 0.3 * x[0] + 0.59 * x[1] + 0.11 * x[2] > 170;
  const bases = { primary: c1, secondary: c2, emblem: light(c1) ? (light(c2) ? [30, 30, 36] : c2) : [245, 245, 240],
    metal: (t.id % 3) ? [240, 190, 40] : [200, 200, 210] };
  const idx = t.crest.art ?? ((t.id * 37 + t.crest.shape * 11 + t.crest.c1) % 128);
  crestImage(idx, bases).then(img => { const g = c.getContext('2d'); g.clearRect(0, 0, 32, 32); g.drawImage(img, 0, 0); }).catch(() => {});
  return c;
}
const kitSwatch = t => el('span', { class: 'kit', style: `background:linear-gradient(90deg, ${rgb(KIT_COLOURS[t.kit.jersey])} 60%, ${rgb(KIT_COLOURS[t.kit.trim])} 60%)` });

// ---------------------------------------------------------------- portraits
async function portrait(p, t, px = 3, dir = 'S', crop = true) {
  // NES3 bust: the idle frame's head and shoulders, scaled up in whole pixels
  const a = await nesAtlas('idle');
  const fr = await nesFrame(a, dir, 0, nesLook(p, t));
  const [sx, sy, w, h] = crop ? [2, 0, 18, 20] : [0, 0, a.frame_w, a.frame_h];
  const k = Math.max(1, Math.round(px * (crop ? 2 : 1)));
  const c = el('canvas', { class: 'portrait', style: `width:${w * k}px;height:${h * k}px;image-rendering:pixelated` });
  c.width = w; c.height = h;
  if (fr) c.getContext('2d').drawImage(fr, sx, sy, w, h, 0, 0, w, h);
  return c;
}

// title screen: an NES3 winger dribbling across the splash with a defender on his heels
function splashRun() {
  const c = el('canvas', { class: 'splashrun', width: 480, height: 44 });
  const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
  const [ta, tb] = W.teams, pa = ta.players.find(p => p.role !== 'GK'), pb = tb.players.find(p => p.role !== 'GK');
  Promise.all([nesAtlas('dribble'), nesAtlas('run'), nesAtlas('crossover')]).then(([dr, rn]) => {
    if (!dr || !rn) return;
    const la = nesLook(pa, ta), lb = nesLook(pb, tb), t0 = performance.now();
    const ball = new Image(); ball.src = 'assets/sprites_nes3/ball.png';
    const tick = async () => {
      if (!c.isConnected) return;
      const t = (performance.now() - t0) / 1000, x = ((t * 40) % 540) - 30;
      const fa = await nesFrame(dr, 'E', Math.floor(t * 10) % dr.frames, la), fb = await nesFrame(rn, 'E', Math.floor(t * 11) % rn.frames, lb);
      g.clearRect(0, 0, 480, 44);
      g.fillStyle = 'rgba(0,0,0,0.35)';
      for (const xx of [x, x - 24]) g.fillRect(Math.round(xx) - 5, 38, 11, 2);
      if (fb) g.drawImage(fb, Math.round(x - 24) - dr.origin.E[0], 39 - dr.origin.E[1]);
      if (fa) g.drawImage(fa, Math.round(x) - dr.origin.E[0], 39 - dr.origin.E[1]);
      if (ball.complete) g.drawImage(ball, (Math.floor(t * 8) % 2) * 5, 0, 5, 5, Math.round(x + 8), 34, 5, 5);
      setTimeout(tick, 1000 / 30);
    };
    tick();
  });
  return c;
}

// ---------------------------------------------------------------- hexagon
function hexagon(p, size = 240) {
  const keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS, labels = p.role === 'GK' ? GK_LABELS : OUTFIELD_LABELS;
  const c = el('canvas', { width: size * 2, height: size * 2, style: `width:${size}px;height:${size}px` });
  const g = c.getContext('2d'); g.scale(2, 2);
  const cx = size / 2, cy = size / 2 + 4, R = size * 0.32;
  const pt = (i, r) => [cx + Math.sin(i * Math.PI / 3) * r, cy - Math.cos(i * Math.PI / 3) * r];
  g.strokeStyle = '#2e3a48';
  for (const k of [0.25, 0.5, 0.75, 1]) { g.beginPath(); for (let i = 0; i < 6; i++) { const [x, y] = pt(i, R * k); i ? g.lineTo(x, y) : g.moveTo(x, y); } g.closePath(); g.stroke(); }
  g.beginPath();
  keys.forEach((k, i) => { const [x, y] = pt(i, R * p.stats[k] / 100); i ? g.lineTo(x, y) : g.moveTo(x, y); });
  g.closePath(); g.fillStyle = '#39d06e55'; g.fill(); g.strokeStyle = '#39d06e'; g.lineWidth = 2; g.stroke();
  g.font = 'bold 11px monospace'; g.textAlign = 'center';
  keys.forEach((k, i) => {
    const [x, y] = pt(i, R + 26);
    g.fillStyle = '#8a9aab'; g.fillText(labels[k].toUpperCase(), x, y - 6);
    const v = Math.round(p.stats[k]), gr = grade(v);
    g.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--' + gr) || '#fff';
    g.font = 'bold 15px monospace'; g.fillText(`${gr} ${v}`, x, y + 10); g.font = 'bold 11px monospace';
  });
  return c;
}

// ---------------------------------------------------------------- navigation
const SCREENS = { hub: 'Club', kit: 'Kit', squad: 'Squad', tactics: 'Tactics', league: 'League', cup: 'Cup', fixtures: 'Fixtures', training: 'Training', transfers: 'Transfers', moves: 'Moves', exhibition: 'Friendly', campaign: 'Academy', clubs: 'My team', guide: 'Stats guide' };
const ICONS = ['club', 'squad', 'tactics', 'league', 'cup', 'fixtures', 'training', 'transfers', 'kit', 'moves', 'play', 'settings', 'back', 'sound_on', 'sound_off', 'speed', 'drawer', 'fullscreen', 'skip'];
const SCREEN_ICON = { hub: 'club', guide: 'training', kit: 'kit', squad: 'squad', tactics: 'tactics', league: 'league', cup: 'cup', fixtures: 'fixtures', training: 'training', transfers: 'transfers', moves: 'moves', exhibition: 'play', campaign: 'training', clubs: 'squad' };
const icon = (name, cls = '') => el('i', { class: 'ico ' + cls, style: `--ix:${ICONS.indexOf(name)}` });
// tiny UI blip (created on first tap)
let uiCtx = null;
function blip(f = 660, d = 0.05) {
  try {
    if (localStorage.getItem('soccerpros-muted') === '1') return;
    uiCtx = uiCtx || new (window.AudioContext || window.webkitAudioContext)();
    const o = uiCtx.createOscillator(), g = uiCtx.createGain(), t = uiCtx.currentTime;
    o.type = 'square'; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f * 1.5, t + d);
    g.gain.setValueAtTime(0.04, t); g.gain.exponentialRampToValueAtTime(0.0001, t + d + 0.03);
    o.connect(g); g.connect(uiCtx.destination); o.start(t); o.stop(t + d + 0.05);
  } catch (e) { /* no audio */ }
}
document.addEventListener('pointerdown', e => { if (e.target.closest('button')) blip(e.target.closest('button.primary, button.gold') ? 880 : 620); }, { passive: true });
function nav(active) {
  const n = $('#nav'); n.innerHTML = '';
  const CAREER = ['hub', 'kit', 'squad', 'tactics', 'league', 'cup', 'fixtures', 'training', 'transfers', 'moves', 'player', 'look'];
  if (W && !(W.myTeam != null && CAREER.includes(active))) {
    // the v1 rail (an old Season save keeps its own rail inside the Season screens)
    document.body.classList.remove('no-rail'); $('#clubchip').innerHTML = '';
    for (const [k, label, ic] of [["start", "Home", "club"], ["run", "Run", "cup"], ["exhibition", "Quick match", "play"], ["hall", "Hall of Fame", "league"], ["guide", "How to play", "tactics"], ...(W.myTeam != null ? [["hub", "Season", "club"]] : [])])
      n.append(el('button', { class: 'railbtn' + (k === active ? ' active' : ''), onclick: () => show(k) }, icon(ic), el('span', {}, label)));
    return;
  }
  document.body.classList.toggle('no-rail', !W);
  n.append(el('button', { class: 'railbtn', onclick: () => show('start') }, icon('back'), el('span', {}, 'Home')));
  for (const [k, label] of Object.entries(SCREENS).filter(([k]) => CAREER.includes(k))) n.append(el('button', { class: 'railbtn' + (k === active ? ' active' : ''), onclick: () => show(k) }, icon(SCREEN_ICON[k] || 'club'), el('span', {}, label)));
  const t = me();
  const chip = $('#clubchip'); chip.innerHTML = '';
  chip.append(crest(t, 22), el('span', {}, t.name), el('span', { class: 'pill' }, W.week >= W.fixtures.length ? `Season ${W.season} · complete` : `Season ${W.season} · Week ${W.week + 1}/${W.fixtures.length}`));
}
function show(screen, arg) {
  exitMatchMode();
  if (view) { view.stop(); view = null; }
  nav(screen);
  const s = $('#screen'); s.innerHTML = '';
  s.classList.remove('enter'); void s.offsetWidth; s.classList.add('enter');
  ({ start: screenStart, guide: screenGuide, hub: screenHub, squad: screenSquad, player: screenPlayer, tactics: screenTactics, league: screenLeague,
     fixtures: screenFixtures, training: screenTraining, match: screenMatch, transfers: screenTransfers, cup: screenCup, kit: screenKit, look: screenLook, moves: screenMoves, exhibition: screenExhibition, campaign: screenCampaign, clubs: screenClubs, run: screenRun, hall: screenHall, locker: screenLocker })[screen](s, arg);
  window.scrollTo(0, 0);
}

// ---------------------------------------------------------------- screens
function screenStart(s) {
  s.append(el('div', { class: 'hero splash' }, el('img', { class: 'splashimg', src: 'assets/ui/splash_2x.png', alt: '' }),
    el('div', { class: 'herotext' }, el('img', { class: 'logo big', src: 'assets/ui/logo_2x.png', alt: 'SOCCERPROS' }), el('div', {}, 'Five-a-side. Real time. You on the ball.')), splashRun()));
  const run = W.trun, hof = (W.hall || []).length;
  const tile = (ic, title, line, btn, go, cls = '') => el('button', { class: 'modetile ' + cls, onclick: go },
    icon(ic), el('span', { class: 'mt-title' }, title), el('span', { class: 'mt-line' }, line), el('span', { class: 'mt-go' }, btn));
  s.append(el('div', { class: 'modegrid' },
    tile('cup', 'Tournament Run', run ? `${RUN.heroOf(run).name} · ${RUN.ROUNDS[Math.min(run.round, 5)].name}` : 'Six knockout rounds. Perk cards. One life.', run ? 'Continue' : 'Start a run', () => show('run'), 'hot'),
    tile('cup', 'Daily Run', W.dailyDone && W.dailyDone[RUN.dailyKey()] ? `Today: ${W.dailyDone[RUN.dailyKey()].champion ? 'champions!' : 'out in round ' + (W.dailyDone[RUN.dailyKey()].finish + 1)}` : 'Same run for everyone today. One go.', run ? 'Finish your run first' : 'Play today\u2019s', () => { if (run) show('run'); else { runDraft = null; show('run', { daily: true }); } }),
    tile('play', 'Quick Match', 'Any two teams, 5v5 or 7v7. You control the man on the ball.', 'Play', () => show('exhibition')),
    tile('league', 'Hall of Fame', hof ? `${hof} run${hof === 1 ? '' : 's'} remembered · ${W.legend || 0} legend points` : 'Your best runs end up here.', 'Open', () => show('hall')),
    tile('tactics', 'How to play', 'Stick, three buttons, and Focus.', 'Learn', () => show('guide')),
    W.myTeam != null ? tile('club', 'Season', `${me().name} · season ${W.season}`, 'Continue', () => show('hub')) : ''));
  s.append(el('div', { class: 'ver-home dim' }, `SoccerPros v${VERSION} · ${BUILD}`));
  s.append(el('div', { class: 'credits' }, 'Font: BoldPixels by YukiPixels (', el('a', { href: 'https://creativecommons.org/licenses/by-sa/4.0/', target: '_blank' }, 'CC BY-SA 4.0'), ') · Sprites built on the NES Soccer asset pack'));
}

// ---------------------------------------------------------------- Tournament Run
let runDraft = null;
const UIV1 = 'assets/ui/v1/';
const img = (src, size, cls = '') => el('img', { class: 'pix ' + cls, src: UIV1 + src, width: size, height: size, alt: '', onerror: e => { e.target.style.visibility = 'hidden'; } });
const coins = n => el('span', { class: 'coins' }, img('coin_16.png', 16), ` ${n}`);
const heatChip = h => h ? el('span', { class: 'heatchip' }, img(`heat_${h}.png`, 24), ` Heat ${h}`) : '';
const roundBadge = (i, size = 40) => el('img', { class: 'rbadge', src: `${UIV1}round_${RUN.ROUNDS[i].key}.png`, width: size, height: size, alt: '', onerror: e => { e.target.replaceWith(el('span', { class: 'rbadge txt', style: `width:${size}px;height:${size}px` }, String(i + 1))); } });
const perkCard = (k, onpick = null, small = false, extra = null) => {
  const P = RUN.PERKS[k];
  return el(onpick ? 'button' : 'div', { class: `perk ${P.rarity}${small ? ' small' : ''}`, onclick: onpick || null },
    el('img', { src: `${UIV1}perk_${k}.png`, alt: '', onerror: e => { e.target.style.visibility = 'hidden'; } }),
    el('b', {}, P.name), small ? '' : el('span', { class: 'prar' }, P.rarity), small ? '' : el('span', { class: 'pdesc' }, P.desc), extra || '');
};
const sigBox = opp => opp.sig ? el('div', { class: 'sigbox' }, img(`sig_${opp.sig}.png`, 40), el('div', {}, el('b', {}, 'BOSS · ' + RUN.SIGS[opp.sig].name), el('div', { class: 'dim' }, RUN.SIGS[opp.sig].desc))) : '';
const ladder = run => el('div', { class: 'ladder' }, ...RUN.ROUNDS.map((R, i) => el('div', { class: 'lrung' + (i < run.round ? ' done' : i === run.round ? ' now' : '') },
  roundBadge(i, 34), el('span', { class: 'lname' }, R.name), (() => { const m = run.record.find(x => x.round === i && x.win); return m ? el('span', { class: 'dim' }, `${m.hg}-${m.ag}${m.pens ? ' p' : ''}`) : ''; })())));
const runHead = (run, title) => el('div', { class: 'runhead' }, el('h1', { class: 'screentitle' }, title),
  el('div', { class: 'runmeta' }, run.daily ? el('span', { class: 'heatchip' }, img('daily.png', 20), ' Daily') : '', heatChip(run.heat), coins(run.coins || 0)));
function screenRun(s, arg) {
  const run = RUN.migrateRun(W.trun);
  if (!run) return runCreate(s, !!(arg && arg.daily));
  const go = { reward: runReward, recruit: runRecruit, camp: runCamp, market: runMarket, starter: runStarter, over: runEnd, champion: runEnd }[run.phase] || runLobby;
  return go(s);
}
function runCreate(s, daily = false) {
  if (!runDraft) { runDraft = { hero: CAMP.newHero('ST'), team: '', jersey: 1, heat: W.heatMax || 0, daily, gold: false }; runDraft.hero.persona = 'team'; }
  const H = runDraft.hero, D = runDraft;
  const doneToday = W.dailyDone && W.dailyDone[RUN.dailyKey()];
  const draw = () => {
    s.innerHTML = '';
    s.append(el('h1', { class: 'screentitle' }, D.daily ? 'Daily Run' : 'Tournament Run'),
      el('div', { class: 'panel campintro' }, el('ul', { class: 'rules' },
        el('li', {}, el('b', {}, '6 knockout rounds'), ': Park Kickabout up to The Final. The last three are bosses.'),
        el('li', {}, el('b', { class: 'good' }, 'Win'), ': coins, a perk card, sign one of the beaten, then a stop at camp'),
        el('li', {}, el('b', { class: 'bad' }, 'Lose'), ': the run is over. Draws go to penalties.'),
        D.daily ? el('li', {}, 'Same opponents, weather and cards for everyone today, at Heat 1. One go a day.') : '')));
    // mode row: normal / daily, and the heat you play at
    const modes = el('div', { class: 'row', style: 'gap:6px;flex-wrap:wrap;margin-bottom:8px' },
      el('button', { class: 'small' + (!D.daily ? ' on' : ''), onclick: () => { D.daily = false; draw(); } }, 'Normal run'),
      el('button', { class: 'small' + (D.daily ? ' on' : ''), onclick: () => { D.daily = true; draw(); } }, img('daily.png', 18), ' Daily run', doneToday ? ' (played)' : ''),
      !D.daily && (W.heatMax || 0) > 0 ? el('span', { class: 'row', style: 'gap:4px' }, el('span', { class: 'dim' }, ' Heat'),
        ...RUN.HEAT.filter(h => h.n <= (W.heatMax || 0)).map(h => el('button', { class: 'small heatbtn' + (D.heat === h.n ? ' on' : ''), title: h.desc, onclick: () => { D.heat = h.n; draw(); } }, h.n ? img(`heat_${h.n}.png`, 18) : '', String(h.n)))) : '');
    const heatLine = !D.daily && D.heat ? el('div', { class: 'dim' }, RUN.HEAT[D.heat].desc) : '';
    const roles = [['ST', 'Striker'], ['W', 'Winger'], ['CM', 'Playmaker'], ['CB', 'Defender']];
    const kitRow = el('div', { class: 'row', style: 'gap:4px;flex-wrap:wrap' }, el('span', { class: 'dim' }, 'Colours'),
      ...[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => el('button', { class: 'swatch' + (D.jersey === i && !D.gold ? ' on' : ''), style: `background:rgb(${KIT_COLOURS[i].join(',')})`, onclick: () => { D.jersey = i; D.gold = false; draw(); } }, ' ')),
      W.unlocks && W.unlocks.gold_kit ? el('button', { class: 'swatch goldkit' + (D.gold ? ' on' : ''), title: 'Golden Kit', onclick: () => { D.gold = true; draw(); } }, ' ') : '');
    const blocked = D.daily && doneToday;
    const card = el('div', { class: 'panel herobuild' }, modes, heatLine, el('h2', {}, 'Your player'),
      el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px' }, el('span', { class: 'dim' }, 'Position'),
        ...roles.map(([ro, lbl]) => el('button', { class: 'small' + (H.role === ro ? ' on' : ''), onclick: () => { const nm = H.name, lk = H.look; D.hero = CAMP.newHero(ro); D.hero.name = nm; D.hero.look = lk; draw(); } }, lbl))),
      el('div', { class: 'row', style: 'gap:14px;margin-top:10px;align-items:flex-start;flex-wrap:wrap' },
        el('div', {}, pcard(D.hero, { kit: { jersey: D.gold ? 4 : D.jersey, trim: D.gold ? 3 : 2, pattern: 'plain', shorts: 3, sock: D.gold ? 4 : D.jersey } }),
          el('div', { class: 'startstats' }, ...Object.keys(D.hero.stats).map(k => el('div', {}, `${(OUTFIELD_LABELS[k] || GK_LABELS[k])} `, gradeEl(D.hero.stats[k]), ` ${D.hero.stats[k]}${W.unlocks && W.unlocks.pro_hero ? ' +3' : ''}`)))),
        el('div', {}, el('div', { class: 'dim' }, 'Name'), renameBox(D.hero, null),
          el('div', { class: 'row', style: 'gap:6px;margin-top:8px' }, el('button', { class: 'small', onclick: () => { CAMP.rerollLook(D.hero); draw(); } }, '🎲 New look'), el('button', { class: 'small', onclick: () => { CAMP.rerollName(D.hero); draw(); } }, '🎲 New name')),
          el('div', { class: 'dim', style: 'margin-top:8px' }, 'Team name'),
          el('input', { class: 'rename', placeholder: 'leave blank for a random one', value: D.team, maxlength: 22, oninput: e => { D.team = e.target.value; } }),
          el('div', { style: 'margin-top:8px' }, kitRow),
          blocked ? el('div', { class: 'bad', style: 'margin-top:12px' }, 'You have played today’s Daily Run. A new one opens tomorrow.')
            : el('button', { class: 'gold big', style: 'margin-top:12px', onclick: () => { RUN.startRun(W, D.hero, { name: D.team.trim() || null, jersey: D.jersey, heat: D.daily ? 1 : D.heat, daily: D.daily, gold: D.gold }); runDraft = null; save(); show('run'); } }, D.daily ? 'Start the Daily Run ▶' : 'Start the run ▶'))));
    s.append(card);
  };
  draw();
}
function runStarter(s) {
  const run = W.trun;
  s.append(runHead(run, 'Lucky Draw'), el('p', { class: 'lede' }, 'Pick a common card to start with.'),
    el('div', { class: 'perkrow big' }, ...(run.offer || []).map(k => perkCard(k, () => { RUN.takeCard(run, k); blip(880); save(); show('run'); }))));
}
function runLobby(s) {
  const run = W.trun, R = RUN.ROUNDS[run.round], me = RUN.runTeam(run), opp = run.opp;
  s.append(runHead(run, R.name), run.saved ? el('p', { class: 'lede good' }, 'Second Chance used: you live to fight on.') : '');
  run.saved = false;
  const oppAce = opp.players.find(p => p.ace) || opp.players.slice().sort((a, b) => overall(b) - overall(a)).find(p => p.role !== 'GK');
  const wx = opp.wx ? el('div', { class: 'dim' }, '☁ ', RUN.WX_LABEL[opp.wx] || opp.wx) : '';
  s.append(el('div', { class: 'grid2' },
    el('div', { class: 'panel' }, el('h2', {}, 'The road'), ladder(run),
      run.cards.length ? el('div', {}, el('div', { class: 'dim', style: 'margin:8px 0 4px' }, 'Your cards'), el('div', { class: 'perkrow' }, ...run.cards.map(k => perkCard(k, null, true)))) : el('div', { class: 'dim', style: 'margin-top:8px' }, 'No cards yet: win a round to pick one.')),
    el('div', { class: 'panel', style: 'text-align:center' }, el('h2', {}, 'Next up'),
      el('div', { class: 'row', style: 'justify-content:center;gap:16px;align-items:center' },
        el('div', {}, crest(me, 52), el('div', {}, me.name), el('div', { class: 'dim' }, 'strength ', gradeEl(teamStrength(me)), ` ${teamStrength(me)}`)),
        el('div', { class: 'score' }, 'VS'),
        el('div', {}, crest(opp, 52), el('div', {}, opp.name), el('div', { class: 'dim' }, 'strength ', gradeEl(teamStrength(opp)), ` ${teamStrength(opp)}`))),
      sigBox(opp), wx,
      oppAce ? el('div', { class: 'dim', style: 'margin-top:6px' }, 'Their star: ', el('b', {}, oppAce.name), ` (${posLabel(oppAce.role)}, ${overall(oppAce)})`, run.scouted ? el('span', { class: 'good' }, ' · scouted') : '') : '',
      el('button', { class: 'gold big', style: 'margin-top:12px', onclick: () => show('match', { watch: true, fixture: { home: RUN.runTeam(run), away: JSON.parse(JSON.stringify(opp)), trun: true, size: 5, arena: opp.arena || R.arena, wx: opp.wx || null } }) }, icon('play', 'sm'), ' Kick off'),
      el('div', { style: 'margin-top:8px' }, el('button', { class: 'small', onclick: () => { if (confirm('Give up this run? It goes into the Hall of Fame as it stands.')) { run.phase = 'over'; run.finish = run.round; RUN.closeRun(W); save(); show('hall'); } } }, 'Abandon run')))));
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Your five'), el('div', { class: 'pcards' }, ...me.lineup.map(id => pcard(me.players.find(p => p.id === id), me)))));
}
function runReward(s) {
  const run = W.trun;
  s.append(runHead(run, `${RUN.ROUNDS[run.round].name}: won!`),
    run.lastPay ? el('p', { class: 'lede' }, coins('+' + run.lastPay), ' earned. Now pick a card: it lasts for the rest of the run.') : el('p', { class: 'lede' }, 'Pick a card. It lasts for the rest of the run.'),
    el('div', { class: 'perkrow big' }, ...(run.offer || []).map(k => perkCard(k, () => { RUN.takeCard(run, k); blip(880); save(); show('run'); }))),
    el('div', { style: 'text-align:center;margin-top:10px' }, el('button', { class: 'small', onclick: () => { run.coins += 15; RUN.takeCard(run, null); save(); show('run'); } }, 'Skip (+15 coins)')));
}
function runRecruit(s) {
  const run = W.trun, beaten = run.beaten; let pickIn = null;
  const draw = () => {
    s.innerHTML = '';
    s.append(runHead(run, 'Sign a player?'), el('p', { class: 'lede' }, pickIn == null ? `Pick one of ${beaten.name}'s five to join you.` : 'Now pick who makes way (never you).'));
    if (pickIn == null) s.append(el('div', { class: 'pcards' }, ...beaten.players.map(p => el('div', { class: 'pick', onclick: () => { pickIn = p.id; draw(); } }, pcard(p, beaten)))));
    else s.append(el('div', { class: 'pcards' }, ...run.squad.filter(p => p.id !== run.hero).map(p => el('div', { class: 'pick', onclick: () => { RUN.recruit(run, pickIn, p.id); save(); show('run'); } }, pcard(p, RUN.runTeam(run), [el('div', { class: 'bad' }, 'release')])))));
    s.append(el('div', { style: 'text-align:center;margin-top:10px' }, el('button', { class: 'small', onclick: () => { RUN.recruit(run, null, null); save(); show('run'); } }, 'Keep my team')));
  };
  draw();
}
function runCamp(s) {
  const run = W.trun, opts = run.camp || RUN.campOffer(run);
  s.append(runHead(run, 'Camp'), el('p', { class: 'lede' }, `One stop before the ${RUN.ROUNDS[run.round].name}. Pick one.`),
    el('div', { class: 'camprow' }, ...opts.map(k => el('button', { class: 'campcard', onclick: () => { RUN.doCamp(run, k); blip(660); save(); show('run'); } },
      img(`camp_${k === 'rest' ? 'rest' : k}.png`, 64), el('b', {}, RUN.CAMP[k].name), el('span', {}, RUN.CAMP[k].desc)))));
  s.append(el('div', { class: 'panel', style: 'margin-top:10px' }, el('h2', {}, 'Next up: ' + run.opp.name), sigBox(run.opp), run.opp.wx ? el('div', { class: 'dim' }, '☁ ', RUN.WX_LABEL[run.opp.wx]) : ''));
}
function runMarket(s) {
  const run = W.trun, shop = run.shop; let buying = null;
  const draw = () => {
    s.innerHTML = '';
    s.append(runHead(run, 'Transfer Market'), el('p', { class: 'lede' }, buying == null ? 'Spend what you like, then head out.' : 'Who makes way for him? (never you)'));
    if (buying != null) {
      s.append(el('div', { class: 'pcards' }, ...run.squad.filter(p => p.id !== run.hero).map(p => el('div', { class: 'pick', onclick: () => { RUN.buyPlayer(run, buying, p.id); blip(990); buying = null; save(); draw(); } }, pcard(p, RUN.runTeam(run), [el('div', { class: 'bad' }, 'release')])))),
        el('div', { style: 'text-align:center;margin-top:8px' }, el('button', { class: 'small', onclick: () => { buying = null; draw(); } }, 'Cancel')));
      return;
    }
    s.append(el('h2', {}, 'Players'), el('div', { class: 'pcards' }, ...shop.players.map((c, i) => el('div', { class: 'shopitem' + (c.sold ? ' sold' : '') }, pcard(c.p, RUN.runTeam(run)),
      c.sold ? el('div', { class: 'dim' }, 'signed') : el('button', { class: 'small' + (run.coins >= c.price ? ' gold' : ''), disabled: run.coins < c.price, onclick: () => { buying = i; draw(); } }, coins(c.price))))));
    s.append(el('h2', { style: 'margin-top:10px' }, 'Cards'), el('div', { class: 'perkrow' }, ...shop.cards.map((c, i) => c.sold ? perkCard(c.k, null, false, el('div', { class: 'dim' }, 'bought'))
      : perkCard(c.k, run.coins >= c.price ? () => { RUN.buyCard(run, i); blip(990); save(); draw(); } : null, false, el('div', { class: 'price' + (run.coins >= c.price ? '' : ' bad') }, coins(c.price))))));
    s.append(el('div', { style: 'text-align:center;margin-top:12px' }, el('button', { class: 'gold big', onclick: () => { RUN.leaveMarket(run); save(); show('run'); } }, 'Leave the market ▶')));
  };
  draw();
}
function runEnd(s) {
  const run = W.trun, champ = run.phase === 'champion', hero = RUN.heroOf(run);
  const nextHeat = champ && !run.daily && (run.heat || 0) >= (W.heatMax || 0) && (run.heat || 0) < 5;
  s.append(el('div', { class: 'runend ' + (champ ? 'win' : 'loss') },
    el('img', { src: `${UIV1}title_${champ ? 'champions' : 'eliminated'}.png`, alt: champ ? 'CHAMPIONS' : 'ELIMINATED', class: 'endtitle', onerror: e => { e.target.replaceWith(el('div', { class: 'campverdict' }, champ ? 'CHAMPIONS!' : 'ELIMINATED')); } }),
    el('p', {}, champ ? `${hero.name} and ${run.name} win the whole thing.` : `Out in the ${RUN.ROUNDS[run.round].name}.`),
    nextHeat ? el('div', {}, el('img', { class: 'endtitle', src: UIV1 + 'title_heat_up.png', alt: 'HEAT UP!', onerror: e => { e.target.replaceWith(el('div', { class: 'campverdict' }, 'HEAT UP!')); } }), el('p', { class: 'good' }, `Heat ${(run.heat || 0) + 1} is open: ${RUN.HEAT[(run.heat || 0) + 1].desc}`)) : '',
    ladder(run), el('div', { class: 'perkrow' }, ...run.cards.map(k => perkCard(k, null, true))),
    el('button', { class: 'gold big', style: 'margin-top:12px', onclick: () => { const pts = RUN.closeRun(W); save(); show('hall', { pts }); } }, 'Into the Hall of Fame ▶')));
}
function screenHall(s, arg) {
  const H = W.hall || [];
  s.append(el('h1', { class: 'screentitle' }, 'Hall of Fame'),
    arg && arg.pts ? el('p', { class: 'lede good' }, img('legend_star.png', 20), ` +${arg.pts} legend points`) : '',
    el('div', { class: 'row', style: 'gap:10px;align-items:center;flex-wrap:wrap' }, el('span', { class: 'lede', style: 'margin:0' }, img('legend_star.png', 20), ` ${W.legend || 0} legend points`),
      el('button', { class: 'gold', onclick: () => show('locker') }, img('locker.png', 20), ' Locker'), (W.heatMax || 0) ? heatChip(W.heatMax) : ''));
  if (!H.length) { s.append(el('div', { class: 'panel', style: 'text-align:center' }, 'No runs yet.', el('div', { style: 'margin-top:8px' }, el('button', { class: 'gold', onclick: () => show('run') }, 'Start a run')))); return; }
  s.append(el('div', { class: 'panel' }, el('table', { class: 'hall' }, el('tr', {}, el('th', {}, ''), el('th', {}, 'Player'), el('th', {}, 'Team'), el('th', {}, 'Reached'), el('th', {}, 'Goals'), el('th', {}, 'Cards')),
    ...H.map((h, i) => el('tr', { class: h.champion ? 'champ' : '' }, el('td', {}, h.champion ? '🏆' : `${i + 1}`), el('td', {}, el('b', {}, h.name), ` ${h.ovr}`), el('td', {}, h.team, h.daily ? el('span', { class: 'dim' }, ' · daily ' + h.daily) : '', h.heat ? el('span', { class: 'dim' }, ` · heat ${h.heat}`) : ''),
      el('td', {}, h.champion ? 'Champions' : RUN.ROUNDS[Math.min(h.finish, 5)].name), el('td', {}, h.goals), el('td', { class: 'dim' }, h.cards.map(k => RUN.PERKS[k] ? RUN.PERKS[k].name : k).join(', ')))))));
}
function screenLocker(s) {
  W.unlocks = W.unlocks || {};
  s.append(el('h1', { class: 'screentitle' }, 'Locker'), el('p', { class: 'lede' }, img('legend_star.png', 20), ` ${W.legend || 0} legend points. Every round you win earns one; a title earns five more, and Heat adds on top. What you buy here is yours for good.`),
    el('div', { class: 'camprow' }, ...Object.entries(RUN.UNLOCKS).map(([k, u]) => {
      const owned = W.unlocks[k], afford = (W.legend || 0) >= u.cost;
      return el('div', { class: 'campcard locker' + (owned ? ' owned' : '') }, el('b', {}, u.name), el('span', {}, u.desc),
        owned ? el('div', { class: 'good' }, '✓ yours') : el('button', { class: 'small' + (afford ? ' gold' : ''), disabled: !afford, onclick: () => { if (RUN.buyUnlock(W, k)) { blip(990); save(); show('locker'); } } }, img('legend_star.png', 16), ` ${u.cost}`));
    })));
}

// last five league results for a club, newest last: W / D / L chips
function formOf(id) {
  return W.results.filter(m => m.home === id || m.away === id).slice(-5).map(m => {
    const gf = m.home === id ? m.hg : m.ag, ga = m.home === id ? m.ag : m.hg;
    return gf > ga ? 'W' : gf < ga ? 'L' : 'D';
  });
}
function formChips(id) {
  const f = formOf(id);
  return el('div', { class: 'form' }, ...(f.length ? f : ['–', '–', '–', '–', '–']).map(x => el('span', { class: 'fchip f' + x }, x)));
}
function heroTeam(t, tb) {
  const pos = tb.findIndex(r => r.id === t.id) + 1, sfx = ['st', 'nd', 'rd'][pos - 1] || 'th';
  return el('div', { class: 'heroteam' }, crest(t, 72), el('b', {}, t.name),
    el('span', { class: 'dim', style: 'white-space:nowrap' }, `${W.results.length ? pos + sfx + ' · ' : ''}`, gradeEl(teamStrength(t)), ` ${teamStrength(t)}`),
    formChips(t.id));
}

// ---------------------------------------------------------------- friendly / exhibition
const exSel = { home: null, away: null, hf: null, af: null, hm: 'balanced', am: 'balanced', size: 5, arena: '', wx: '' };
window.__W = () => W; window.__show = (s, a) => show(s, a);
function allTeams() { return W.teams.concat((W.clubs || []).filter(c => c.players.length >= 7)); }
function screenExhibition(s) {
  const T = allTeams().slice().sort((a, b) => teamStrength(b) - teamStrength(a));
  if (exSel.home == null || !T.find(t => t.id === exSel.home)) exSel.home = (W.myTeam != null ? W.myTeam : T[0].id);
  if (exSel.away == null || !T.find(t => t.id === exSel.away) || exSel.away === exSel.home) exSel.away = T.find(t => t.id !== exSel.home).id;
  const pick = (key, fkey, mkey, label) => {
    const t = T.find(x => x.id === exSel[key]);
    const box = el('div', { class: 'panel' }, el('h2', {}, label));
    box.append(el('div', { class: 'row', style: 'gap:10px' }, crest(t, 48), el('div', {}, el('b', {}, t.name), el('div', { class: 'dim' }, 'strength ', gradeEl(teamStrength(t)), ` ${teamStrength(t)}`))));
    const sel = el('select', { onchange: e => { exSel[key] = +e.target.value; exSel[fkey] = null; draw(); } }, ...T.map(x => el('option', x.id === exSel[key] ? { value: x.id, selected: '' } : { value: x.id }, `${x.name} (${teamStrength(x)})`)));
    const shapes = exSel.size === 5 ? ['1-2-1', '2-2'] : SEVEN, cur = shapes.includes(exSel[fkey]) ? exSel[fkey] : shapes.includes(t.seven) ? t.seven : shapes[0];
    const fsel = el('select', { onchange: e => { exSel[fkey] = e.target.value; } }, ...shapes.map(f => el('option', f === cur ? { selected: '' } : {}, f)));
    const msel = el('select', { onchange: e => { exSel[mkey] = e.target.value; } }, ...['defensive', 'balanced', 'attacking'].map(m => el('option', m === exSel[mkey] ? { selected: '' } : {}, m)));
    void msel;
    box.append(el('div', { class: 'row', style: 'margin-top:8px;flex-wrap:wrap;gap:8px' }, el('span', { class: 'dim' }, 'Team'), sel), el('div', { class: 'row', style: 'margin-top:6px;gap:8px' }, el('span', { class: 'dim' }, 'Shape'), fsel));
    return box;
  };
  const draw = () => {
    s.innerHTML = '';
    s.append(el('h1', { class: 'screentitle' }, 'Quick Match'), el('p', { class: 'lede' }, 'Pick two teams. You play for the home side: whoever has the ball, or whoever is nearest it.'),
      el('div', { class: 'row', style: 'justify-content:center;gap:6px;margin:6px 0' }, el('span', { class: 'dim' }, 'Size'),
        ...[5, 7].map(n => el('button', { class: 'small' + (exSel.size === n ? ' on' : ''), onclick: () => { exSel.size = n; draw(); } }, `${n}v${n}`))),
      el('div', { class: 'row', style: 'justify-content:center;gap:6px;margin:6px 0' },
        el('span', { class: 'dim' }, 'Arena'),
        el('select', { onchange: e => { exSel.arena = e.target.value; draw(); } }, el('option', { value: '' }, "Home team's"), ...Object.entries(ARENAS).map(([k, a]) => el('option', exSel.arena === k ? { value: k, selected: '' } : { value: k }, a.name))),
        el('span', { class: 'dim' }, 'Weather'),
        el('select', { onchange: e => { exSel.wx = e.target.value; } }, ...[['', 'Matchday'], ['clear', 'Clear'], ['rain', 'Rain'], ['snow', 'Snow'], ['heat', 'Heat'], ['cold', 'Freezing'], ['fog', 'Fog']].map(([k, l]) => el('option', exSel.wx === k ? { value: k, selected: '' } : { value: k }, l)))),
      exSel.arena ? el('div', { class: 'dim', style: 'text-align:center;font-size:11px' }, ARENAS[exSel.arena].desc) : '',
      el('div', { class: 'grid2' }, pick('home', 'hf', 'hm', 'Home (you)'), pick('away', 'af', 'am', 'Away')),
      el('div', { class: 'row', style: 'justify-content:center;gap:12px;margin-top:8px' },
        el('button', { class: 'gold big', onclick: () => go(true) }, icon('play', 'sm'), ' Kick off'),
        el('button', { onclick: () => go(false) }, icon('skip', 'sm'), ' Quick sim')));
  };
  // friendlies play on copies so fitness, injuries and form in your career are untouched
  const go = watch => {
    const clone = (id, f, m) => {
      const src = allTeams().find(x => x.id === id), mine = (W.clubs || []).includes(src), t = JSON.parse(JSON.stringify(src));
      t.mentality = m;
      if (exSel.size === 5) { t.five = f === '2-2' ? '2-2' : '1-2-1'; const t5 = RUN.as5({ ...t, lineup: [] }); t.formation = t5.formation; t.lineup = t5.lineup; }
      else { t.seven = f && SEVEN.includes(f) ? f : SEVEN.includes(t.seven) ? t.seven : SEVEN[0];
        const t7 = as7({ ...t, formation: t.seven, lineup: [] }); t.formation = t7.formation; t.lineup = t7.lineup; }
      if (mine) { t.players = t.players.filter(p => !(p.injured > 0)); }   // no subs, no rest: your club plays as it is
      else { for (const p of t.players) { p.fitness = 100; p.injured = 0; } autoLineup(t); }
      return t;
    };
    const home = clone(exSel.home, exSel.hf, exSel.hm), away = clone(exSel.away, exSel.af, exSel.am);
    show('match', { watch, fixture: { home, away, exhibition: true, size: exSel.size, arena: exSel.arena || null, wx: exSel.arena === 'dome' ? null : exSel.wx || null } });
  };
  draw();
}


// ---------------------------------------------------------------- stats guide
const STAT_GUIDE = {
  outfield: [
    ['speed', 'Speed', 'Top pace and acceleration. Wins footraces, gets in behind, recovers on defence. Fast players also tire a little slower when sprinting.', 'Wingers, full-backs, strikers who run in behind.'],
    ['offense', 'Offense', 'Attacking brain off the ball: timing runs in behind the last defender, moving again after a pass (give-and-go), getting into the box. Low Offense means runs get mistimed.', 'Strikers, attacking midfielders, wingers.'],
    ['defense', 'Defense', 'Tackling, interceptions and staying with a dribbler. Every tackle is your Defense against their Dribble, so this is what stops skill moves.', 'Centre-backs, defensive midfielders, full-backs.'],
    ['pass', 'Pass', 'Accuracy and weight of passes, how far ahead you lead a runner, threading through balls, long switches and crosses. Higher Pass also means fewer passes picked off.', 'Midfielders, playmakers, ball-playing defenders.'],
    ['shoot', 'Shoot', 'Shot power and accuracy, and how far out you are willing (and able) to shoot from. Decides whether a chance becomes a goal.', 'Strikers, wingers, long-range midfielders.'],
    ['dribble', 'Dribble', 'Close control and skill moves: crossovers, nutmegs, step-overs. Beats a defender when it is higher than their Defense, and unlocks flashier skills as it climbs.', 'Wingers, attacking midfielders, flair strikers.'],
  ],
  gk: [
    ['save', 'Save', 'Shot-stopping reach: how far the keeper can dive and still get a hand to it. The main keeper stat.', 'Every keeper. Iron Wall keepers max it.'],
    ['block', 'Block', 'Smothering one-on-ones and blocking at close range: closing down a dribbler and taking the ball off his feet.', 'Keepers who come off their line.'],
    ['catch', 'Catch', 'Holding the ball instead of parrying it. A high Catch means no rebounds for strikers to tap in.', 'Keepers who face lots of shots.'],
    ['position', 'Position', 'Angles and starting spot. Cuts down the goal before the shot and decides when to rush out for through balls.', 'Sweeper keepers, every keeper behind a high line.'],
    ['reaction', 'Reaction', 'Reflexes and speed off the line: point-blank saves and how quickly the keeper moves around the box.', 'Keepers facing close-range shots and deflections.'],
    ['coaching', 'Coaching', 'Distribution and command: throws, rolls and kicks to start attacks, and organising the defence in front.', 'Keepers who start the play.'],
  ],
};
function screenGuide(s) {
  const bands = GRADES_INFO.map(([g, lo, hi]) => el('div', { class: 'row', style: 'gap:8px' }, gradeEl(lo), el('span', {}, `${g}: ${lo}–${hi}`)));
  const sec = (title, rows) => el('div', { class: 'panel' }, el('h2', {}, title),
    ...rows.map(([k, name, what, who]) => el('div', { class: 'guiderow' }, el('b', {}, name), el('div', {}, what), el('div', { class: 'dim' }, 'Key for: ', who))));
  const how = [
    ['You', 'You are one player at a time: the man on the ball when your team has it, otherwise the man nearest the ball (yellow ring). The ring\'s arc is his stamina.'],
    ['Move', 'Put your thumb anywhere on the left half and drag: the stick appears under it. Push it all the way to sprint (it costs stamina). Keyboard: WASD or arrows, Shift to sprint.'],
    ['On the ball', 'PASS (tap) plays it to the team-mate you point at (he gets a blue dashed ring); hold PASS for a lofted ball over the top. With nobody that way it goes into space. SHOOT: hold to charge, release to strike. The stick\'s up/down picks the corner; with no stick he goes far post. Hold too long and it sails over (the bar turns red). SKILL takes on the man in front of you: do it as he closes in and it is far likelier to come off. Keyboard: J pass, K or Space shoot, L skill.'],
    ['Focus', 'While you charge a shot, time slows down. That burns Focus (the blue bar up top), which refills slowly. Run out and the world is back to full speed.'],
    ['Off the ball', 'TACKLE (tap) when you are on top of him. Hold TACKLE to CONTAIN: you stay goal-side and mirror him, and a tackle from there is likelier to win it. SLIDE goes to ground the way you face: long reach, but from behind it is a foul. SWITCH jumps to the team-mate nearest the ball.'],
    ['Your team', 'The other four play on their own: they make runs, press, cover and pass to each other. When one of them gets the ball, you become him.'],
    ['Tournament Run', 'Six knockout rounds. Draws go to penalties. Win: coins, then pick one of three perk cards (24 in all), then you may sign a player from the team you beat (he replaces one of yours, never you). Lose and the run is over (unless you hold Second Chance). You get better every match, more when you win and score.'],
    ['Camp', 'Between rounds you stop at camp and pick one: Training (your three best stats +3), Team Bonding (your four +2 everywhere), Scout Report (their star -6 against you), Side Hustle (+40 coins) or the Transfer Market (spend coins on players and cards; it is always there every other stop).'],
    ['Bosses', 'The last three rounds are bosses with a signature: Iron Curtain, The Sniper, Press Gang, Fortress, Flair Merchants or Engine Room. Rounds have weather too: rain holds the ball up, snow skids it on.'],
    ['Heat', 'Win a run and the next Heat level opens: opponents get tougher (most of all late on) and new rules bite. Pick your Heat when you start a run.'],
    ['Daily Run', 'One seeded run a day at Heat 1: same opponents, weather, camp and cards for everyone. One go.'],
    ['Locker', 'Every run earns legend points (rounds won, +5 for a title, more at higher Heat). Spend them in the Locker on permanent unlocks: a better start, pocket money, a starter card, better team-mates, a wider camp, a golden kit.'],
    ['Stats', 'Dribble against Defense decides skills and tackles; Pass decides how true a pass runs; Shoot against the keeper\'s Save and Reaction decides a shot; Speed is pace and how long you can sprint. Abilities fire by themselves when their moment comes.'],
  ];
  s.append(
    el('div', { class: 'panel' }, el('h2', {}, 'How a match works'), ...how.map(([k, t]) => el('div', { class: 'guiderow' }, el('b', {}, k), el('div', {}, t)))),
    el('div', { class: 'panel' }, el('h2', {}, 'Stats guide'),
      el('p', {}, 'Every player has six stats shown on their hexagon. Outfield players and goalkeepers use completely different sets. Each stat gets a rank, and so does the overall (the average of all six).'),
      el('div', { class: 'grid2' }, el('div', {}, ...bands.slice(0, 4)), el('div', {}, ...bands.slice(4)))),
    sec('Outfield stats', STAT_GUIDE.outfield),
    sec('Goalkeeper stats', STAT_GUIDE.gk),
    el('div', { class: 'panel' }, el('h2', {}, 'How players grow'),
      el('ul', {},
        el('li', {}, el('b', {}, 'Experience'), ': every match pays XP. Bigger formats pay more, wins pay double a loss, and goals, a high rating and Man of the Match add a bonus.'),
        el('li', {}, el('b', {}, 'Levels'), `: each level gives ${CAMP.POINTS_PER_LEVEL} points to spend anywhere. Every ${CAMP.BREAKTHROUGH_EVERY}th level is a breakthrough worth ${CAMP.BREAKTHROUGH_POINTS} more.`),
        el('li', {}, el('b', {}, 'Use it to grow it'), ': stats you use a lot in a match (dribbles, tackles, shots, saves...) go up by themselves.'),
        el('li', {}, el('b', {}, 'Building'), ': a specialist (two or three stats in the 90s) wins moments; a balanced player has the higher overall. Higher stats also unlock new moves and abilities.'),
        el('li', {}, el('b', {}, 'No fake caps'), ': your own player can reach 100 in every stat. Rookies are limited by their potential. Stats grow from use up to 90 (95 for core stats); beyond that it takes points.'),
        el('li', {}, el('b', {}, 'Point costs'), ': core stats of your build cost 1 point up to 95, then 2. Other stats cost 1 up to 85, 2 up to 95, then 3. A perfect Academy run ends around overall 90; a perfect 100 means carrying on at your club to max level.'))),
    el('div', { class: 'panel' }, el('h2', {}, 'Builds'),
      el('p', { class: 'dim' }, 'Picked when you create your player. A build sets your starting spread, which stats are core (cheap to max), what grows on its own and which traits you unlock.'),
      ...['GK', 'DF', 'MF', 'FW'].map(g => el('div', { class: 'guiderow' }, el('b', {}, { GK: 'Keepers (GK)', DF: 'Defenders (DEF)', MF: 'Midfielders (MID)', FW: 'Strikers (ST)' }[g]),
        ...Object.values(BUILDS).filter(b => b.group === g).map(b => el('div', {}, el('span', { class: 'buildtag' }, b.name), ' ', el('span', { class: 'dim' }, `${b.core.map(k => (OUTFIELD_LABELS[k] || GK_LABELS[k])).join(' + ')}: `), b.desc))))),
    el('div', { class: 'panel' }, el('h2', {}, 'Ability slots'),
      el('ul', {},
        el('li', {}, el('b', {}, 'Active (1)'), ': your signature A or S ability, the one with the cut-in. Unlocked by reaching 80 (A) or 90 (S) in its stat.'),
        el('li', {}, el('b', {}, 'Passive (2, 3 at overall S)'), ': always on. Either a trait from your build (unlocked by level) or a B ability (unlocked at 70 in its stat).'),
        el('li', {}, el('b', {}, 'Counter wheel'), ': ⚡Speed beats 🧠Read beats 🎩Technique beats 💪Power beats ⚡Speed when abilities clash.'))),
    el('div', { class: 'panel' }, el('h2', {}, 'Ego moments'),
      el('p', {}, 'From B rank (70) a player has an Ego: once a match he can act twice in a phase — carry it, then pass or shoot. His style comes from his build:'),
      ...Object.values(EGO).map(e => el('div', { class: 'guiderow' }, el('b', {}, e.name.replace('Ego: ', '')), ' ', el('span', { class: 'dim' }, `(${OUTFIELD_LABELS[e.stat] || GK_LABELS[e.stat]}) `), e.sub))),
    el('div', { class: 'panel' }, el('h2', {}, 'SSS skills'),
      el('p', {}, `Beyond S. Only S-rank players (overall 90+) can awaken one, with a ${Math.round(SSS_CHANCE_UI * 100)}% chance at big milestones (an Ego moment, a breakthrough level, a man-of-the-match win, and graduation day). The chance is slim, but there is no limit per team: keep building stars and you will collect a few. Each can be used once a half, and they chain: a Flash Step runner and a Zero-Error passer on the same team combine.`),
      ...Object.values(SSS).map(e => el('div', { class: 'guiderow' }, el('b', {}, e.name.replace('SSS: ', '')), ' ', e.desc))),
    el('div', { class: 'panel' }, el('h2', {}, 'Traits'),
      ...Object.values(TRAITS).map(t => el('div', { class: 'guiderow' }, el('b', {}, t.name), ' ', el('span', { class: 'dim' }, `Lv ${t.lv} · `), t.desc))));
}
const SSS_CHANCE_UI = 0.03;
const GRADES_INFO = [['S', 90, 100], ['A', 80, 89], ['B', 70, 79], ['C', 60, 69], ['D', 50, 59], ['E', 40, 49], ['F', 30, 39], ['G', 0, 29]];


// ---------------------------------------------------------------- hero panel: build, level, points, loadout (Academy and clubs)
function heroPanel(p, redraw) {
  const b = buildOf(p), keys = p.role === 'GK' ? GK_STATS : OUTFIELD_STATS, labels = p.role === 'GK' ? GK_LABELS : OUTFIELD_LABELS;
  const need = CAMP.XP_NEED(p.level || 1), box = el('div', { class: 'heropanel' });
  box.append(el('div', { class: 'row', style: 'gap:8px;flex-wrap:wrap' }, el('b', {}, `★ ${p.name}`), b ? el('span', { class: 'buildtag' }, el('img', { class: 'buildicon sm', src: `assets/sprites_nes3/ui_builds/${p.build}.png`, alt: '' }), ' ', b.name) : '',
    el('span', {}, gradeEl(overall(p)), ` ${overall(p)}`)),
    (() => { const ek = egoKind(p); return el('div', { class: 'dim', style: 'font-size:11px;margin-top:2px' }, p.role === 'GK' ? 'Ego: outfield only' : overall(p) >= 70 ? ['Ego ⚡ ready: ', el('b', {}, 'act twice once a match'), ek ? ` (${EGO[ek].name.replace('Ego: ', '')})` : ''] : 'Ego: unlocks at B (70)',
      p.persona && PERSONAS[p.persona] ? ` · ${PERSONAS[p.persona].icon} ${PERSONAS[p.persona].name}` : '',
      ' · ', p.sss ? ['SSS: ', sssChip(p, true)] : overall(p) >= 90 ? 'SSS: can awaken in the Academy (big moments)' : 'SSS: Academy only, needs S (90)'); })(),
    el('div', { class: 'xprow' }, el('b', {}, (p.level || 1) >= CAMP.MAX_LEVEL ? 'Lv MAX' : `Lv ${p.level || 1}`), el('div', { class: 'xpbar' }, el('i', { style: `width:${Math.round(100 * (p.xp || 0) / need)}%` })), el('span', { class: 'dim' }, `${p.xp || 0}/${need} XP`)));
  if ((p.points || 0) > 0) {
    const spend = (k, n) => { for (let i = 0; i < n; i++) if (!CAMP.spendPoint(p, k)) break; save(); redraw(); };
    box.append(el('div', { class: 'points' }, el('b', {}, `${p.points} point${p.points > 1 ? 's' : ''} to spend`), ' · ', el('a', { href: '#', onclick: e => { e.preventDefault(); show('guide'); } }, 'what do stats do?'),
      el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px;margin-top:4px' }, ...keys.map(k => { const c = pointCost(p, k);
        return el('span', { class: 'spendgrp' + (isCore(p, k) ? ' core' : '') },
          el('button', { class: 'small', disabled: !isFinite(c) || c > p.points ? '' : null, onclick: () => spend(k, 1) }, `${labels[k]} `, gradeEl(p.stats[k]), ` ${p.stats[k]} `, isFinite(c) ? (c > 1 ? `+1 (${c} pts)` : '+1') : 'MAX'),
          isFinite(c) && p.points >= 5 * c ? el('button', { class: 'small', onclick: () => spend(k, 5) }, '+5') : ''); })),
      el('div', { class: 'dim', style: 'font-size:11px;margin-top:4px' }, b ? `Core stats (${b.core.map(k => labels[k]).join(', ')}) cost 1 point up to 95. Others cost 2 past 85 and 3 past 95.` : '')));
  }
  if (b) {
    fixLoadout(p, overall(p));
    const lo = p.loadout, n = slotCount(p, overall(p)).passive, pOpts = passiveOptions(p), aOpts = activeOptions(p);
    const sel = (val, opts, on, used = []) => el('select', { onchange: e => { on(e.target.value || null); save(); redraw(); } },
      el('option', { value: '' }, '— empty —'), ...opts.map(([v, label]) => el('option', v === val ? { value: v, selected: '' } : used.includes(v) ? { value: v, disabled: '' } : { value: v }, label)));
    const pLabel = x => x.startsWith('t:') ? `◆ ${TRAITS[x.slice(2)].name} (trait)` : `B ${ABILITY_BY_ID[x].name}`;
    const rows = [el('div', { class: 'slotrow' }, el('span', { class: 'slotname act' }, 'ACTIVE'),
      sel(lo.active, aOpts.map(a => [a.id, `${a.tier} ${a.name}`]), v => { lo.active = v; }), el('div', { class: 'dim slotdesc' }, lo.active ? slotDesc(lo.active) : aOpts.length ? '' : 'Reach 80 in a stat to unlock an A ability.'))];
    for (let i = 0; i < 3; i++) {
      if (i >= n) { rows.push(el('div', { class: 'slotrow locked' }, el('span', { class: 'slotname' }, `PASSIVE ${i + 1}`), el('span', { class: 'dim' }, '🔒 opens at overall S (90)'))); continue; }
      rows.push(el('div', { class: 'slotrow' }, el('span', { class: 'slotname' }, `PASSIVE ${i + 1}`),
        sel(lo.passive[i] || null, pOpts.map(x => [x, pLabel(x)]), v => { lo.passive[i] = v; lo.passive = lo.passive.filter(Boolean); }, lo.passive.filter((x, j) => j !== i)),
        el('div', { class: 'dim slotdesc' }, slotDesc(lo.passive[i]))));
    }
    const nextT = lockedTraits(p)[0];
    box.append(el('div', { class: 'loadout' }, el('div', { class: 'dim' }, 'ABILITY SLOTS'), ...rows,
      nextT ? el('div', { class: 'dim', style: 'font-size:11px' }, `Next trait: ${TRAITS[nextT].name} at Lv ${TRAITS[nextT].lv}`) : ''));
  }
  return box;
}

// ---------------------------------------------------------------- Academy (survival campaign)
let heroDraft = null;
const pcard = (p, t, extra = []) => {
  const c = el('div', { class: 'pcard' + (p.hero ? ' hero' : '') });
  portrait(p, t, 1.6).then(cv => c.prepend(cv));
  c.append(el('div', { class: 'pcname' }, p.hero ? '★ ' : '', p.name), el('div', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role)), ' ', gradeEl(overall(p)), ` ${overall(p)}`),
    el('div', { class: 'pcabs' }, sssChip(p), ...abilitiesOf(p).slice(0, p.sss ? 1 : 2).map(a => abChip(a))), ...extra);
  return c;
};
const renameBox = (p, after) => el('input', { class: 'rename', value: p.name, maxlength: 22, onchange: e => { const v = e.target.value.trim(); if (v) { p.name = v; save(); after && after(); } } });
function screenCampaign(s) {
  const run = W.run; CAMP.migrateRun(run);
  if (!run) return campaignCreate(s);
  if (run.phase === 'draft' && run.draft) return campaignDraft(s);
  if (run.phase === 'graduation') return campaignGraduate(s);
  return campaignLobby(s);
}
function campaignCreate(s) {
  const kit = { kit: { jersey: 1, trim: 2, pattern: 'plain', shorts: 2, sock: 1 }, crest: { shape: 0, c1: 1, c2: 2, initial: 'A' } };
  if (!heroDraft) heroDraft = CAMP.newHero('ST');
  const draw = () => {
    s.innerHTML = '';
    s.append(el('div', { class: 'panel campintro' }, el('h2', {}, 'The Academy'),
      el('p', { class: 'lede' }, 'Make one player and take him up the ladder. You control only him; his team-mates have minds of their own.'),
      el('ul', { class: 'rules' },
        el('li', {}, el('b', {}, '5 matches'), ' from 3v3 up to 7v7'),
        el('li', {}, el('b', { class: 'good' }, 'Win'), ': up a rung, sign one of theirs'),
        el('li', {}, el('b', { class: 'bad' }, 'Lose'), ': down a rung, they take a team-mate (lose the first 3v3 and it is over)'),
        el('li', {}, el('b', {}, 'Graduate at B (70)+'), ' and he joins your team. A flawless run can make a 100.'))));
    const roleRow = el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px' }, el('span', { class: 'dim' }, 'Position'),
      ...CAMP.HERO_POS.map(([ro, lbl]) => el('button', { class: 'small' + (ROLE_GROUP[heroDraft.role] === ROLE_GROUP[ro] ? ' on' : ''), onclick: () => { const nm = heroDraft.name, lk = heroDraft.look; heroDraft = CAMP.newHero(ro); heroDraft.name = nm; heroDraft.look = lk; draw(); } }, lbl)));
    const labels = heroDraft.role === 'GK' ? GK_LABELS : OUTFIELD_LABELS;
    const buildRow = el('div', { class: 'buildgrid' }, ...buildsFor(heroDraft.role).map(b => el('div', { class: 'buildcard' + (heroDraft.build === b.id ? ' on' : ''), onclick: () => { CAMP.setBuild(heroDraft, b.id); draw(); } },
      el('div', { class: 'row', style: 'gap:6px' }, el('img', { class: 'buildicon', src: `assets/sprites_nes3/ui_builds/${b.id}.png`, alt: '' }), el('b', {}, b.name)), el('div', { class: 'dim', style: 'font-size:11px' }, 'Core: ', b.core.map(k => labels[k]).join(' + '), ` · grows ${labels[b.support]}`),
      el('div', { style: 'font-size:12px' }, b.desc), el('div', { class: 'dim', style: 'font-size:11px' }, 'Traits: ', b.traits.map(t => `${TRAITS[t].name} (Lv ${TRAITS[t].lv})`).join(', ')))));
    heroDraft.persona = heroDraft.persona || 'team';
    const persRow = el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px;margin-top:8px' }, el('span', { class: 'dim' }, 'Personality'),
      ...PERSONA_KEYS.map(k => el('button', { class: 'small' + (heroDraft.persona === k ? ' on' : ''), title: PERSONAS[k].desc, onclick: () => { heroDraft.persona = k; draw(); } }, `${PERSONAS[k].icon} ${PERSONAS[k].name}`)),
      el('div', { class: 'dim', style: 'width:100%;font-size:11px' }, PERSONAS[heroDraft.persona].desc));
    const card = el('div', { class: 'panel herobuild' }, el('h2', {}, 'Your player'), roleRow, persRow, el('div', { class: 'dim', style: 'margin-top:8px' }, 'Build'), buildRow,
      el('div', { class: 'row', style: 'gap:14px;margin-top:10px;align-items:flex-start' }, el('div', {}, pcard(heroDraft, kit),
        el('div', { class: 'startstats' }, ...Object.keys(heroDraft.stats).map(k => el('div', { class: isCore(heroDraft, k) ? 'core' : '' }, `${labels[k]} `, gradeEl(heroDraft.stats[k]), ` ${heroDraft.stats[k]}`)))),
        el('div', {}, el('div', { class: 'dim' }, 'Name'), renameBox(heroDraft, null),
          el('div', { class: 'row', style: 'gap:6px;margin-top:8px' }, el('button', { class: 'small', onclick: () => { CAMP.rerollLook(heroDraft); draw(); } }, '🎲 New look'), el('button', { class: 'small', onclick: () => { CAMP.rerollName(heroDraft); draw(); } }, '🎲 New name')),
          el('div', { class: 'dim', style: 'margin-top:8px' }, `Every level gives you ${CAMP.POINTS_PER_LEVEL} points to spend (more at breakthroughs), and the stats you use in matches grow by themselves. Rookies level up on their own. `, el('a', { href: '#', onclick: e => { e.preventDefault(); show('guide'); } }, 'Stats guide ›')),
          el('button', { class: 'gold big', style: 'margin-top:10px', onclick: () => { CAMP.startRun(W, heroDraft); heroDraft = null; save(); show('campaign'); } }, 'Enter the Academy ▶'))));
    s.append(card);
    if (W.runs && W.runs.length) s.append(el('div', { class: 'panel' }, el('h2', {}, 'Past runs'),
      ...W.runs.slice(-6).reverse().map(r => el('div', { class: 'row', style: 'gap:8px' }, el('b', {}, r.name), el('span', { class: 'dim' }, `${r.hero} · ${r.record.filter(x => x.win).length}W-${r.record.filter(x => !x.win).length}L · ${r.survivors} graduated`)))));
  };
  draw();
}
function campaignLobby(s) {
  const run = W.run, n = CAMP.STAGES[run.stage], t = CAMP.runTeam(run), opp = run.opp, hero = run.squad.find(p => p.hero);
  s.append(el('div', { class: 'ladder' }, ...Array.from({ length: CAMP.MATCHES }, (_, i) => {
    const r = run.record[i], now = i === run.played, k = r ? r.n : now ? n : null;
    return el('div', { class: 'rung' + (r ? (r.win ? ' won' : ' lost') : now ? ' now' : '') },
      el('span', { class: 'rk' }, k ? `${k}v${k}` : '?'), el('span', { class: 'rr' }, r ? `${r.win ? 'W' : 'L'} ${r.gf}-${r.ga}` : now ? 'next' : `match ${i + 1}`));
  })));
  const top = el('div', { class: 'grid2' });
  const mine = el('div', { class: 'panel' }, el('h2', {}, el('span', { class: 'row' }, crest(t, 26), ' ', run.name)),
    el('div', { class: 'dim' }, `Match ${run.played + 1}/${CAMP.MATCHES} · ${n}v${n}${run.played === CAMP.MATCHES - 1 ? ' · LAST MATCH' : ''}${run.played === CAMP.MATCHES - 1 && run.stage === 4 ? ' — win it to be champion' : ''} · ${run.record.filter(r => r.win).length}W-${run.record.filter(r => !r.win).length}L${run.squad.length < n ? ` — short-handed (${run.squad.length}v${n})!` : ''}`),
    el('div', { class: 'dim', style: 'font-size:11px' }, 'You control ', el('b', {}, hero ? hero.name : 'your player'), '. Team-mates: ', ...run.squad.filter(p => !p.hero).map((p, i) => [i ? ' · ' : '', `${p.name.split(' ').pop()} ${(PERSONAS[p.persona] || {}).icon || ''} ${(PERSONAS[p.persona] || {}).name || ''}`]).flat()),
    hero ? heroPanel(hero, () => show('campaign')) : '');
  const grid = el('div', { class: 'pgrid' }); for (const p of run.squad) grid.append(pcard(p, t)); mine.append(grid);
  const shapes = formationsFor(Math.max(2, Math.min(n, run.squad.length)));
  mine.append(el('div', { class: 'row', style: 'gap:6px;margin-top:8px;flex-wrap:wrap' }, el('span', { class: 'dim' }, 'Shape'),
    ...shapes.map(f => el('button', { class: 'small' + (t.formation === f ? ' on' : ''), onclick: () => { run.formation = f; save(); show('campaign'); } }, f))));
  const ace = opp.lineup.map(id => opp.players.find(p => p.id === id)).filter(p => p && p.role !== 'GK').sort((a, b) => overall(b) - overall(a))[0];
  const them = el('div', { class: 'panel' }, el('h2', {}, el('span', { class: 'row' }, crest(opp, 26), ' ', opp.name)),
    el('div', { class: 'dim' }, `${opp.formation} · strength `, gradeEl(teamStrength(opp)), ` ${teamStrength(opp)}`),
    ace ? el('div', { style: 'margin-top:6px' }, el('div', { class: 'dim' }, 'Their ace'), pcard(ace, opp)) : '');
  top.append(mine, them); s.append(top);
  const fx = { home: t, away: opp, campaign: true, stage: run.stage, n, academy: { phasesHalf: CAMP.PHASES[run.stage], only: hero ? [hero.id] : null } };
  s.append(el('div', { class: 'row', style: 'justify-content:center;gap:12px;margin:10px 0' },
    el('button', { class: 'gold big', onclick: () => show('match', { watch: true, fixture: fx }) }, icon('play', 'sm'), ' Play match'),
    el('button', { class: 'small', onclick: () => { if (confirm('Abandon this run? Your squad will be lost.')) { W.run = null; save(); show('campaign'); } } }, 'Abandon')));
}
function campaignDraft(s) {
  const run = W.run, t = CAMP.runTeam(run);
  const nx = run.next ?? run.stage, beaten = run.record[run.record.length - 1];
  s.append(el('div', { class: 'panel' }, el('h2', {}, `You beat ${beaten ? beaten.opp : 'them'}! Sign one of their players.`), el('p', { class: 'dim' }, `Next: ${CAMP.STAGES[nx]}v${CAMP.STAGES[nx]}${nx === 4 ? ' — the FINAL' : ''}. Their personality comes with them.`)));
  const grid = el('div', { class: 'grid3' });
  for (const p of run.draft) grid.append(el('div', { class: 'panel' }, pcard(p, t), p.persona ? el('div', { class: 'dim', style: 'font-size:11px' }, `${PERSONAS[p.persona].icon} ${PERSONAS[p.persona].name}: ${PERSONAS[p.persona].desc}`) : '',
    el('button', { class: 'primary', style: 'margin-top:6px', onclick: () => { CAMP.draftPick(run, p, W); save(); show('campaign'); } }, 'Sign')));
  s.append(grid);
}
function campaignGraduate(s) {
  const run = W.run, t = CAMP.runTeam(run), wins = run.record.filter(r => r.win).length;
  s.append(el('div', { class: 'panel campintro' }, el('h2', {}, 'Graduation'),
    el('h3', {}, CAMP.FINISH[run.finish ?? run.top ?? 0]),
    el('p', {}, `${run.name}: ${wins} win${wins === 1 ? '' : 's'} from ${run.record.length}, furthest ${CAMP.STAGES[run.top || 0]}v${CAMP.STAGES[run.top || 0]}. ${run.squad.length} player${run.squad.length === 1 ? '' : 's'} graduate.`),
    el('div', { class: 'row', style: 'flex-wrap:wrap;gap:6px' }, ...run.record.map(r => el('span', { class: 'pill ' + (r.win ? 'pw' : 'pl') }, `${r.n}v${r.n} ${r.gf}-${r.ga}${r.pens ? ' (p)' : ''}`)))));
  const hero = run.squad.find(p => p.hero), ok = run.squad.filter(p => overall(p) >= B_CUT), cut = run.squad.filter(p => overall(p) < B_CUT);
  if (hero && (hero.points || 0) > 0) s.append(el('div', { class: 'panel', style: 'border-color:#f2c230' }, el('b', {}, 'Spend your last points now: '), 'stats lock at graduation.', heroPanel(hero, () => show('campaign'))));
  const grid = el('div', { class: 'pgrid' }); for (const p of run.squad) grid.append(el('div', { style: overall(p) < B_CUT ? 'opacity:0.45' : '' }, pcard(p, t), overall(p) < B_CUT ? el('div', { class: 'dim', style: 'text-align:center' }, 'under B: not signed') : ''));
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'The class'), el('p', { class: 'dim' }, `Only B (${B_CUT}) and above get signed. Stats lock at graduation.`), grid));
  if (hero && overall(hero) < B_CUT) s.append(el('div', { class: 'panel', style: 'border-color:#e5484d' }, el('h2', {}, 'No club signs you'),
    el('p', {}, `${hero.name} graduates at ${overall(hero)} — under B. It's a competitive league: nobody signs a player under ${B_CUT}. Go again and go further.`)));
  const mc = CAMP.myClub(W);
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Where they go'),
    hero && overall(hero) >= B_CUT ? el('p', {}, el('b', {}, hero.name), ` joins ${mc ? mc.name : 'your team (you can name it and pick the kit on My team)'}.`) : '',
    ok.filter(p => !p.hero).length ? el('p', { class: 'dim' }, `${ok.filter(p => !p.hero).map(p => p.name).join(', ')} become free agents — league clubs can sign them, and so can you while they are available.`) : '',
    cut.length ? el('p', { class: 'dim' }, `${cut.map(p => p.name).join(', ')}: under B, released.`) : '',
    el('button', { class: 'gold big', onclick: () => { CAMP.graduate(W); save(); show('clubs'); } }, 'Graduate ▶')));
}
function screenClubs(s) {
  const mc = CAMP.myClub(W), pool = W.pool || [];
  if (W.gradNote && W.gradNote.length) { s.append(el('div', { class: 'panel', style: 'border-color:#3ecf6e' }, el('h2', {}, 'Graduation day'), ...W.gradNote.map(n => el('div', {}, n)))); W.gradNote = null; save(); }
  if (W.lastAwaken && W.lastAwaken.length) {
    const ps = (W.clubs || []).flatMap(c => c.players).concat(pool).filter(p => W.lastAwaken.includes(p.id));
    s.append(el('div', { class: 'panel sssawake' }, ...ps.map(p => el('div', {}, el('b', {}, 'AWAKENING! '), `${p.name} graduated with an SSS skill: `, sssChip(p, true)))));
    W.lastAwaken = null; save();
  }
  if (!mc) {
    const nm = el('input', { class: 'rename', value: 'My Club', maxlength: 24 });
    s.append(el('div', { class: 'panel' }, el('h2', {}, 'Create your team'),
      el('p', { class: 'dim' }, 'Name it, then pick the kit and crest. It starts empty: every player you take through the Academy who graduates at B (70) or better joins it, and you can sign free agents. Reach 8 players to unlock franchise mode.'),
      el('div', { class: 'row', style: 'gap:8px' }, nm, el('button', { class: 'gold', onclick: () => { const t = CAMP.createMyClub(W, nm.value.trim() || 'My Club'); save(); show('kit', { club: t.id }); } }, 'Create team'))));
    return;
  }
  if (mc.players.length >= 2) CAMP.fitClub(mc, 7);
  const nm = el('input', { class: 'rename', value: mc.name, maxlength: 24, onchange: e => { mc.name = e.target.value.trim() || mc.name; mc.short = mc.name.replace(/[^A-Za-z]/g, '').slice(0, 3).toUpperCase(); save(); nav('clubs'); } });
  s.append(el('div', { class: 'panel' }, el('div', { class: 'row', style: 'gap:10px;flex-wrap:wrap' }, crest(mc, 48), nm, kitSwatch(mc),
      el('button', { onclick: () => show('kit', { club: mc.id }) }, icon('kit', 'sm'), ' Kit & crest'),
      mc.players.length >= 7 ? el('button', { class: 'gold', onclick: () => { exSel.home = mc.id; exSel.hf = null; show('exhibition'); } }, icon('play', 'sm'), ' Play a friendly') : '',
      el('button', { class: mc.players.length ? '' : 'gold', onclick: () => show('campaign') }, icon('training', 'sm'), W.run ? ' Academy run' : ' New Academy player')),
    el('div', { class: 'dim', style: 'margin-top:6px' }, `${mc.players.length}/${CAMP.ROSTER_MAX} players`, mc.players.length ? [' · strength ', gradeEl(teamStrength(mc)), ` ${teamStrength(mc)}`] : '', '. Graduates join here automatically.')));
  const grid = el('div', { class: 'pgrid' });
  for (const p of mc.players.slice().sort((a, b) => (b.hero ? 1 : 0) - (a.hero ? 1 : 0) || overall(b) - overall(a)))
    grid.append(el('div', {}, pcard(p, mc), el('button', { class: 'small', style: 'width:100%', onclick: () => {
      if (!confirm(`Release ${p.name}? He becomes a free agent and another club may sign him.`)) return;
      const msg = CAMP.releasePlayer(W, mc, p.id); save(); show('clubs'); if (msg) setTimeout(() => alert(msg), 50); } }, 'Release')));
  // franchise mode: locked until the squad has eight
  const n = mc.players.length, ready = n >= CAMP.FRANCHISE_MIN && W.myTeam == null;
  s.append(el('div', { class: 'panel', style: ready ? 'border-color:#f2c230' : '' }, el('h2', {}, ready ? 'Franchise unlocked!' : '🔒 Franchise'),
    el('p', { class: 'dim' }, W.myTeam != null ? 'You are already running a franchise.' : ready ? `${mc.name} take a place in the league: full control, the league, the cup, transfers.` : `Get ${CAMP.FRANCHISE_MIN} players to take ${mc.name} into the league.`),
    !ready && W.myTeam == null ? el('div', { class: 'blocks' }, ...Array.from({ length: CAMP.FRANCHISE_MIN }, (_, i) => el('i', { class: i < n ? 'on' : '' })), el('span', {}, ` ${n}/${CAMP.FRANCHISE_MIN}`)) : '',
    ready ? el('button', { class: 'gold big', onclick: () => { if (confirm(`Start a franchise with ${mc.name}? You take the weakest club's place in the league.`) && CAMP.startFranchise(W)) { newBoard(W); save(); show('hub'); } } }, 'Start franchise ▶') : ''));
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Squad'), n ? grid : el('p', { class: 'dim' }, 'No players yet. Take a player through the Academy: if he graduates at B (70) or better, he joins your team.')));
  for (const h of mc.players.filter(p => p.hero && (p.points || 0) > 0)) s.append(heroPanel(h, () => show('clubs')));
  if (pool.length) {
    const pg = el('div', { class: 'pgrid' });
    for (const p of pool) pg.append(el('div', {}, pcard(p, mc), el('button', { class: 'small primary', style: 'width:100%', disabled: mc.players.length >= CAMP.ROSTER_MAX ? '' : null, onclick: () => { CAMP.signFromPool(W, mc, p.id); save(); show('clubs'); } }, 'Sign')));
    s.append(el('div', { class: 'panel' }, el('h2', {}, `Free agency (${pool.length})`), el('p', { class: 'dim' }, mc.players.length >= CAMP.ROSTER_MAX ? 'Your squad is full: release someone to sign a free agent.' : 'Academy graduates nobody signed, players you released, and players league clubs let go to make room. League clubs sign them too.'), pg));
  }
  const others = (W.clubs || []).filter(c => c !== mc);
  if (others.length) s.append(el('div', { class: 'panel' }, el('h2', {}, 'Your other clubs'), ...others.map(c => el('div', { class: 'row', style: 'gap:8px;margin:4px 0' }, crest(c, 22), el('b', {}, c.name), el('span', { class: 'dim' }, `${c.players.length} players`),
    el('button', { class: 'small', onclick: () => { exSel.home = c.id; exSel.hf = null; show('exhibition'); } }, 'Friendly'),
    el('button', { class: 'small', onclick: () => { if (confirm(`Merge ${c.name} into ${mc.name}? Players over ${CAMP.ROSTER_MAX} become free agents.`)) { for (const p of c.players) (mc.players.length < CAMP.ROSTER_MAX ? mc.players : (W.pool = W.pool || [])).push(p); W.clubs = W.clubs.filter(x => x !== c); autoLineup(mc); save(); show('clubs'); } } }, 'Merge into my team')))));
}

function nextFixture() {
  const ct = myCupTie(W);
  if (ct) return { home: team(ct.home), away: team(ct.away), cup: CUP_ROUNDS[W.cup.round] };
  const rd = W.fixtures[W.week];
  if (!rd) return null;
  const m = rd.find(([h, a]) => h === W.myTeam || a === W.myTeam);
  return m ? { home: team(m[0]), away: team(m[1]) } : null;
}

async function screenHub(s) {
  if (W.board && W.board.sacked) return screenSacked(s);
  const t = me(), nf = nextFixture(), tb = table(W), pos = tb.findIndex(r => r.id === t.id) + 1;
  const top = el('div', { class: 'grid2' });
  const left = el('div', { class: 'panel' }, el('h2', {}, !nf ? 'Season over' : nf.cup ? `Next match · ${CUP_NAME} ${nf.cup}` : 'Next match'));
  if (nf) {
    left.classList.add('matchhero');
    const kc = t2 => `rgb(${KIT_COLOURS[t2.kit.jersey].join(',')})`;
    left.style.setProperty('--home', kc(nf.home)); left.style.setProperty('--away', kc(nf.away));
    left.append(el('div', { class: 'heroteams' },
      heroTeam(nf.home, tb),
      el('div', { class: 'vs' }, 'VS'),
      heroTeam(nf.away, tb)),
      el('div', { class: 'row', style: 'justify-content:center;margin-top:10px;gap:12px' },
        el('button', { class: 'gold big', onclick: () => show('match', { watch: true }) }, icon('play', 'sm'), ' Watch match'),
        el('button', { onclick: () => show('match', { watch: false }) }, icon('skip', 'sm'), ' Quick sim')));
  } else {
    // end-of-season review
    const tb2 = table(W), champ = team(tb2[0].id);
    const all = W.teams.flatMap(x => x.players.map(p => ({ p, t: x })));
    const boot = all.slice().sort((a, b) => b.p.goals - a.p.goals)[0];
    const mine = t.players.slice().sort((a, b) => (b.goals * 2 + b.assists) - (a.goals * 2 + a.assists))[0];
    left.append(el('h2', {}, `Season ${W.season} review`),
      el('div', { class: 'row' }, crest(champ, 36), el('div', {}, el('b', {}, `🏆 Champions: ${champ.name}`), el('div', { class: 'dim' }, `${tb2[0].Pts} pts`))),
      W.cup && W.cup.winner != null ? el('div', {}, `${CUP_NAME}: `, el('b', {}, team(W.cup.winner).name)) : '',
      el('div', {}, 'Golden Boot: ', el('b', {}, `${boot.p.name} (${boot.t.short}) — ${boot.p.goals}`)),
      el('div', {}, `${t.name} finished `, el('b', {}, `${pos}${['st', 'nd', 'rd'][pos - 1] || 'th'}`), mine ? ` · player of the season: ${mine.name} (${mine.goals}G ${mine.assists}A)` : ''),
      el('p', { class: 'dim' }, 'Next season: prize money is paid, veterans retire and academy graduates join.'),
      el('button', { class: 'primary', onclick: newSeason }, 'Start next season'));
  }
  const right = el('div', { class: 'panel' }, el('h2', {}, 'Club'),
    el('div', { class: 'row' }, crest(t, 48), el('div', {}, el('b', {}, t.name), el('div', { class: 'dim' }, `League position: ${pos} / ${W.teams.length}`),
      el('div', {}, 'Squad strength ', gradeEl(teamStrength(t)), ' ', teamStrength(t)),
      el('div', {}, 'Budget ', el('b', {}, money(t.budget))),
      W.board ? el('div', { style: 'margin-top:6px' }, el('div', { class: 'dim' }, `Board target: ${W.board.text}`),
        el('div', { class: 'row' }, el('span', { class: 'dim' }, 'Confidence'), el('div', { class: 'stam', style: 'width:120px' }, el('div', { style: `width:${W.board.confidence}%;background:${W.board.confidence > 60 ? '#3ecf6e' : W.board.confidence > 30 ? '#f2c230' : '#e5484d'}` })),
          el('span', { class: 'dim' }, W.board.confidence > 75 ? 'delighted' : W.board.confidence > 55 ? 'content' : W.board.confidence > 30 ? 'concerned' : 'furious'))) : '',
      (t.trophies || []).length ? el('div', {}, '🏆 ', t.trophies.join(', ')) : '')),
    el('div', { class: 'row', style: 'margin-top:10px' }, el('button', { onclick: () => { if (confirm('Start a brand new career? Your current save will be replaced.')) { localStorage.removeItem(SAVE); boot(true); } } }, 'New career')));
  top.append(left, right);
  s.append(top);
  if (!W.seenGuide) {
    s.append(el('div', { class: 'panel guide' }, el('h2', {}, 'How to play'),
      el('ul', { class: 'rules' },
        el('li', {}, el('b', {}, 'Play'), ' each fixture: plan your seven, then watch the phase play out. Quick sim gives the result straight away.'),
        el('li', {}, el('b', {}, 'Tactics'), ': pick a shape and who starts. ', el('b', {}, 'Transfers'), ': buy, sell and sign free agents.'),
        el('li', {}, el('b', {}, 'Academy'), ' graduates at B or better join your squad.'),
        el('li', {}, 'Keep the board happy and chase the league and the ', el('b', {}, CUP_NAME), '.')),
      el('button', { class: 'small', onclick: e => { W.seenGuide = true; save(); e.target.closest('.panel').remove(); } }, 'Got it')));
  }
  if ((W.history || []).length || (t.trophies || []).length) {
    s.append(el('div', { class: 'panel' }, el('h2', {}, 'Club history'),
      (t.trophies || []).length ? el('div', {}, '🏆 ', t.trophies.join(' · ')) : el('div', { class: 'dim' }, 'No trophies yet.'),
      ...(W.history || []).map(h => el('div', { class: 'dim' }, `Season ${h.season}: champions ${team(h.champion).name}` + (h.cup != null ? ` · cup ${team(h.cup).name}` : '') + (h.myPos ? ` · you finished ${h.myPos}` : '')))));
  }
  const news = el('div', { class: 'panel' }, el('h2', {}, 'Latest'), ...(W.news.slice(-8).reverse().map(n => el('div', {}, n))));
  s.append(news);
  // star players with portraits
  const stars = t.players.slice().sort((a, b) => overall(b) - overall(a)).slice(0, 4);
  const sp = el('div', { class: 'panel' }, el('h2', {}, 'Star players'));
  const row = el('div', { class: 'row' }); sp.append(row); s.append(sp);
  for (const p of stars) {
    const card = el('div', { class: 'panel', style: 'cursor:pointer;text-align:center', onclick: () => show('player', p.id) });
    card.append(await portrait(p, t, 3), el('div', {}, el('b', {}, p.name)), el('div', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role)), ' ', gradeEl(overall(p)), ` ${overall(p)}`));
    row.append(card);
  }
}

function screenSacked(s) {
  const t = me(), offers = jobOffers(W);
  nav('hub');
  s.append(el('div', { class: 'panel', style: 'text-align:center' }, el('h2', {}, 'Sacked'),
    el('div', { class: 'row', style: 'justify-content:center' }, crest(t, 48)),
    el('p', {}, `The ${t.name} board has lost confidence in you. Thanks for your efforts.`),
    el('p', { class: 'dim' }, 'Other clubs have been in touch:'),
    ...offers.map(o => el('div', { class: 'row', style: 'justify-content:center;margin:6px 0' }, crest(o, 28), el('b', {}, o.name), el('span', { class: 'dim' }, ` strength ${teamStrength(o)}`),
      el('button', { class: 'primary small', onclick: () => { W.myTeam = o.id; W.news.push(`You are the new manager of ${o.name}.`); W.board = null; newBoard(W); W.board.confidence = 60; save(); show('hub'); } }, 'Accept'))),
    el('button', { onclick: () => { localStorage.removeItem(SAVE); boot(true); } }, 'Start a new career')));
}

function screenSquad(s) {
  const t = me();
  const tb = el('table', { class: 'squadtbl' }, el('tr', {}, ...['#', 'Name', 'Pos', 'Age', 'OVR', 'Rating', 'Abilities', 'Fit', 'G', 'A', 'Avg', ''].map(h => el('th', {}, h))));
  const order = { GK: 0, DF: 1, MF: 2, FW: 3 };
  for (const p of t.players.slice().sort((a, b) => order[ROLE_GROUP[a.role]] - order[ROLE_GROUP[b.role]] || overall(b) - overall(a))) {
    const starting = t.lineup.includes(p.id);
    tb.append(el('tr', { class: 'click', onclick: () => show('player', p.id) },
      el('td', {}, p.num), el('td', {}, p.name, p.look.armband ? ' (C)' : ''), el('td', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role))),
      el('td', {}, p.age), el('td', {}, gradeEl(overall(p)), ' ', overall(p)), el('td', {}, rating(p)),
      el('td', {}, ...abilitiesOf(p).map(a => abChip(a))),
      el('td', {}, p.injured > 0 ? el('span', { class: 'inj' }, `✚ ${p.injured}w`) : el('div', { class: 'bar', style: 'width:60px' }, el('i', { style: `width:${p.fitness}%` }))),
      el('td', {}, p.goals), el('td', {}, p.assists),
      el('td', {}, p.ratings && p.ratings.length ? (r => el('span', { class: 'formchip r' + Math.floor(r) }, r.toFixed(1)))(p.ratings.reduce((a, b) => a + b, 0) / p.ratings.length) : el('span', { class: 'dim' }, '–')),
      el('td', { class: 'dim' }, starting ? 'Start' : '')));
  }
  s.append(el('div', { class: 'panel' }, el('h2', {}, `${t.name} — squad`), tb));
}

async function screenPlayer(s, id) {
  const t = W.teams.find(x => x.players.some(p => p.id === id)), p = t.players.find(x => x.id === id);
  const pane = el('div', { class: 'panel card' });
  const left = el('div', {});
  const right = el('div', {});
  pane.append(left, right); s.append(el('button', { onclick: () => show('squad') }, '← Squad'), pane);
  left.append(el('div', { class: 'portrait', style: 'display:flex;align-items:center;justify-content:center' }, await portrait(p, t, 5, 'S')));
  left.append(el('div', { style: 'text-align:center;margin-top:8px' }, el('div', { class: 'grade g-' + grade(overall(p)), style: 'font-size:28px;padding:4px 14px' }, grade(overall(p))),
    el('div', { class: 'dim' }, `TOTAL ${overall(p)}`)));
  right.append(el('h2', {}, `#${p.num} ${p.name}`),
    el('div', { class: 'row' }, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role)), el('span', { class: 'dim' }, `Age ${p.age} · Potential `), gradeEl(p.potential),
      el('span', { class: 'dim' }, ` · Position rating ${rating(p)} · ${p.apps} apps, ${p.goals} goals, ${p.assists} assists`)),
    t.id === W.myTeam ? el('button', { class: 'small', style: 'margin:4px 0', onclick: () => show('look', p.id) }, '✂ Edit look') : '',
    el('div', { class: 'row', style: 'margin:4px 0' }, el('span', { class: 'dim' }, 'Value '), el('b', {}, money(value(p))),
      el('span', { class: 'dim' }, ` · ${t.name} · fitness ${Math.round(p.fitness)}%`),
      ...(p.ratings && p.ratings.length ? [el('span', { class: 'dim' }, ' · form '), ...p.ratings.slice(-5).map(r => el('span', { class: 'formchip r' + Math.floor(r) }, r.toFixed(1)))] : [])),
    el('div', { class: 'row', style: 'align-items:flex-start' }, hexagon(p, 260),
      el('div', {}, el('div', { class: 'dim' }, 'GRADES'), ...[['S', '90–100'], ['A', '80–89'], ['B', '70–79'], ['C', '60–69'], ['D', '50–59'], ['E', '40–49'], ['F', '30–39'], ['G', '0–29']]
        .map(([g, r]) => el('div', {}, el('span', { class: 'grade g-' + g }, g), ' ', r)))));
  const abs = abilitiesOf(p), nxt = nextAbility(p);
  right.append(el('div', { class: 'abilities' }, el('div', { class: 'dim', style: 'margin-top:8px' }, `ABILITIES (${abs.length}/3)`),
    ...(abs.length ? abs.map(a => el('div', { class: 'abcard t-' + a.tier }, el('div', { class: 'row', style: 'gap:6px' }, el('span', { class: 'tierbig' }, a.tier), el('b', {}, a.name),
      el('span', { class: 'abtype', style: `color:rgb(${TYPES[a.type].col})` }, `${TYPES[a.type].icon} ${TYPES[a.type].name}`), el('span', { class: 'dim' }, `· ${a.cat}`)),
      el('div', { class: 'dim', style: 'font-size:12px' }, a.desc))) : [el('div', { class: 'dim' }, 'No abilities yet. Any stat at B (70+) unlocks one.')]),
    nxt ? el('div', { class: 'dim', style: 'font-size:12px;margin-top:4px' }, `Next: `, el('b', {}, `${nxt.a.tier} ${nxt.a.name}`), ` — ${nxt.gap.toFixed ? Math.ceil(nxt.gap) : nxt.gap} more ${nxt.a.stat}`) : '',
    el('div', { class: 'dim', style: 'font-size:11px;margin-top:4px' }, 'Counter wheel: ⚡Speed > 🧠Read > 🎩Technique > 💪Power > ⚡Speed')));
  const moves = unlockedMoves(p);
  right.append(el('div', { class: 'moves' }, el('div', { class: 'dim', style: 'margin-top:8px' }, `SPECIAL MOVES (${moves.length})`), ...moves.map(m => el('span', { class: 'badge' }, prettyMove(m)))));
  // animated gallery of the player's best moves
  const gal = el('div', { class: 'row', style: 'margin-top:8px' });
  right.append(gal);
  for (const m of moves.slice(-3)) {
    const { MOVE_CAT } = await import('./data.js');
    const a = await nesAtlas(nesMoveFor(m, MOVE_CAT[m]));
    if (!a) continue;
    const zoom = 4;
    const c = el('canvas', { width: a.frame_w * zoom, height: a.frame_h * zoom, style: 'background:#2f7d34;border-radius:4px' });
    const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
    const look = nesLook(p, t);
    let f = 0;
    const tick = async () => {
      if (!c.isConnected) return;
      const fr = await nesFrame(a, 'SE', f, look);
      g.clearRect(0, 0, c.width, c.height); if (fr) g.drawImage(fr, 0, 0, c.width, c.height);
      const d = a.durations[f]; f = (f + 1) % a.frames; setTimeout(tick, d * 1.3);
    };
    gal.append(el('div', { style: 'text-align:center' }, c, el('div', { class: 'dim' }, prettyMove(m))));
    tick();
  }
}

function screenTactics(s) {
  const t = me();
  let sel = null;
  const draw = () => {
    s.innerHTML = '';
    const roles = formationRoles(t.formation), F = FORMATIONS[t.formation];
    const pitch = el('div', { class: 'formation' });
    t.lineup.forEach((id, i) => {
      const p = t.players.find(x => x.id === id);
      const land = matchMedia('(orientation: landscape) and (max-height: 520px)').matches;
      const d = el('div', { class: 'dot' + (sel === i ? ' sel' : ''), style: land ? `left:${(0.06 + F[i][1] * 0.88) * 100}%;top:${(0.08 + (1 - F[i][0]) * 0.84) * 100}%` : `left:${F[i][0] * 100}%;top:${(1 - F[i][1]) * 100}%`, onclick: () => { sel = sel === i ? null : i; draw(); } },
        el('div', { class: 'pos pos-' + ROLE_GROUP[roles[i]] }, posLabel(roles[i])), el('div', {}, p.name.split(' ').slice(-1)[0]), gradeEl(rating({ ...p, role: roles[i] })));
      pitch.append(d);
    });
    const ctrl = el('div', { class: 'panel' }, el('h2', {}, 'Tactics'),
      el('div', { class: 'row' }, 'Formation ', (() => { const sl = el('select', { onchange: e => { t.formation = e.target.value; autoLineup(t); save(); draw(); } }, ...formationsFor(FORMATIONS[t.formation] ? FORMATIONS[t.formation].length : 8).map(f => el('option', f === t.formation ? { selected: '' } : {}, f))); return sl; })()),
      el('div', { class: 'row', style: 'margin-top:8px' }, 'Mentality ', (() => el('select', { onchange: e => { t.mentality = e.target.value; save(); } }, ...['defensive', 'balanced', 'attacking'].map(m => el('option', m === t.mentality ? { selected: '' } : {}, m))))()),
      el('div', { class: 'row', style: 'margin-top:8px' }, el('button', { onclick: () => { autoLineup(t); save(); draw(); } }, `Auto-pick best ${formationRoles(t.formation).length}`)),
      el('p', { class: 'dim' }, sel === null ? 'Tap a position on the pitch, then a player in the list to swap them in.' : `Choose a player for ${posLabel(roles[sel])}.`));
    const list = el('table', {}, el('tr', {}, ...['', 'Name', 'Pos', 'OVR', 'Fit'].map(h => el('th', {}, h))));
    for (const p of t.players.slice().sort((a, b) => overall(b) - overall(a))) {
      const inXI = t.lineup.indexOf(p.id);
      list.append(el('tr', { class: 'click' + (inXI >= 0 ? ' me' : ''), onclick: () => {
        if (sel === null) return;
        const j = t.lineup.indexOf(p.id);
        if (j >= 0) [t.lineup[j], t.lineup[sel]] = [t.lineup[sel], t.lineup[j]]; else t.lineup[sel] = p.id;
        sel = null; save(); draw();
      } }, el('td', {}, inXI >= 0 ? 'Start' : ''), el('td', {}, p.name), el('td', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role))),
        el('td', {}, gradeEl(overall(p)), ' ', overall(p)), el('td', {}, el('div', { class: 'bar', style: 'width:50px' }, el('i', { style: `width:${p.fitness}%` })))));
    }
    s.append(el('div', { class: 'grid2' }, el('div', {}, ctrl, el('div', { class: 'panel' }, pitch)), el('div', { class: 'panel' }, el('h2', {}, 'Players'), list)));
  };
  draw();
}

function screenLeague(s) {
  const form = id => W.results.filter(r => r.home === id || r.away === id).slice(-5).map(r => {
    const [f, a] = r.home === id ? [r.hg, r.ag] : [r.ag, r.hg];
    return el('span', { class: 'fm fm-' + (f > a ? 'W' : f < a ? 'L' : 'D') }, f > a ? 'W' : f < a ? 'L' : 'D');
  });
  const tb = el('table', {}, el('tr', {}, ...['#', '', 'Club', 'P', 'W', 'D', 'L', 'GF', 'GA', 'GD', 'Pts', 'Form'].map(h => el('th', {}, h))));
  table(W).forEach((r, i) => {
    const t = team(r.id);
    tb.append(el('tr', { class: (t.id === W.myTeam ? 'me' : '') + (i === 0 ? ' top' : i >= 14 ? ' bottom' : '') }, el('td', {}, i + 1), el('td', {}, crest(t, 18)), el('td', {}, t.name),
      ...[r.P, r.W, r.D, r.L, r.GF, r.GA, r.GF - r.GA].map(v => el('td', {}, v)), el('td', {}, el('b', {}, r.Pts)), el('td', { class: 'nowrap' }, ...form(t.id))));
  });
  const all = W.teams.flatMap(t => t.players.map(p => ({ p, t })));
  const board = (title, key, fmt = v => v) => el('div', { class: 'panel' }, el('h2', {}, title), el('table', {},
    ...all.filter(x => key(x.p) > 0).sort((a, b) => key(b.p) - key(a.p)).slice(0, 8).map(x => el('tr', { class: 'click', onclick: () => show('player', x.p.id) },
      el('td', {}, crest(x.t, 14)), el('td', {}, x.p.name), el('td', { class: 'dim' }, x.t.short), el('td', {}, el('b', {}, fmt(key(x.p))))))));
  const avgR = p => (p.ratings && p.ratings.length >= 2) ? p.ratings.reduce((a, b) => a + b, 0) / p.ratings.length : 0;
  s.append(el('div', { class: 'panel' }, el('h2', {}, `League table · Season ${W.season}`), tb),
    el('div', { class: 'grid3' }, board('Top scorers', p => p.goals), board('Assists', p => p.assists), board('Best avg rating (watched)', avgR, v => v.toFixed(2))));
}

function screenFixtures(s) {
  const pane = el('div', { class: 'panel' }, el('h2', {}, 'Fixtures & results'));
  W.fixtures.forEach((rd, w) => {
    const m = rd.find(([h, a]) => h === W.myTeam || a === W.myTeam);
    const res = W.results.find(r => r.week === w && r.home === m[0] && r.away === m[1]);
    pane.append(el('div', { class: 'row', style: 'padding:3px 0;border-bottom:1px solid #2e3a48' }, el('span', { class: 'dim', style: 'width:70px' }, `Week ${w + 1}`),
      el('span', { style: 'width:220px;text-align:right' }, team(m[0]).name), el('b', { style: 'width:60px;text-align:center' }, res ? `${res.hg} - ${res.ag}` : 'v'),
      el('span', {}, team(m[1]).name)));
  });
  s.append(pane);
}

function screenTraining(s) {
  const t = me();
  W.training = W.training || {};
  const pane = el('div', { class: 'panel' }, el('h2', {}, 'Training focus'),
    el('p', { class: 'dim' }, 'Each week players improve toward their potential (young players fastest). A focus triples growth in one stat for the whole squad. Keepers train their own stats.'));
  const cur = W.training[t.id] || null;
  const row = el('div', { class: 'row' });
  for (const k of [null, ...OUTFIELD_STATS]) row.append(el('button', { class: cur === k ? 'primary' : '', onclick: () => { W.training[t.id] = k; save(); show('training'); } }, k ? OUTFIELD_LABELS[k] : 'Balanced'));
  pane.append(row);
  s.append(pane);
}

// ---------------------------------------------------------------- matches
function playCup(myResult) {
  playCupRound(W, team, myResult);
  save();
}
function playWeek(myResult) {
  let myRes = null;
  if (W.cup && CUP_WEEKS.indexOf(W.week) === W.cup.round && W.cup.winner == null && W.cup.season === W.season) playCupRound(W, team);
  const rd = W.fixtures[W.week];
  for (const [h, a] of rd) {
    const isMine = h === W.myTeam || a === W.myTeam;
    for (const t of [team(h), team(a)]) if (t.id !== W.myTeam) autoLineup(t);
    const res = isMine && myResult ? myResult : simulate(team(h), team(a), (W.seed * 1000 + W.week * 37 + h * 7 + a) >>> 0, { detail: false });
    if (!(isMine && myResult && myResult.live)) {
      const ir = RNG(W.seed * 3 + W.week * 977 + h * 13 + a);
      for (const t of [team(h), team(a)]) if (ir() < 0.14) {
        const xi = t.lineup.map(id => t.players.find(p => p.id === id)).filter(p => p && !(p.injured > 0));
        const p = xi[Math.floor(ir() * xi.length)];
        if (p) { p.injured = 1 + Math.floor(ir() * 3); if (t.id === W.myTeam) W.news.push(`Injury: ${p.name} is out for ${p.injured} week${p.injured > 1 ? 's' : ''}.`); }
      }
    }
    W.results.push({ week: W.week, home: h, away: a, hg: res.hg, ag: res.ag });
    if (isMine) myRes = { res, h, a };
    if (isMine) W.news.push(`Week ${W.week + 1}: ${team(h).name} ${res.hg}-${res.ag} ${team(a).name}`);
  }
  if (myRes) boardReact(W, myRes.res, team(myRes.h), team(myRes.a), table(W).findIndex(r => r.id === W.myTeam) + 1);
  aiTransfers(W);
  const before = new Map(me().players.map(p => [p.id, overall(p)]));
  weeklyUpdate(W, RNG(W.seed + W.week * 101), W.training || {});
  const risers = me().players.filter(p => before.has(p.id) && overall(p) > before.get(p.id)).map(p => `${p.name} ${before.get(p.id)}→${overall(p)}`);
  if (risers.length) W.news.push(`Training: ${risers.slice(0, 4).join(', ')}${risers.length > 4 ? ` +${risers.length - 4} more` : ''} improved.`);
  W.week++;
  save();
}

function newSeason() {
  boardSeasonEnd(W, table(W).findIndex(r => r.id === W.myTeam) + 1);
  seasonPrizes(W, table(W), team);
  W.history = (W.history || []).concat({ season: W.season, champion: table(W)[0].id, myPos: table(W).findIndex(r => r.id === W.myTeam) + 1, cup: W.cup && W.cup.winner });
  W.season++; W.week = 0; W.results = [];
  newCup(W);
  for (const t of W.teams) for (const p of t.players) { p.age++; p.goals = 0; p.assists = 0; p.apps = 0; }
  seasonRollover(W);
  newBoard(W);
  W.news.push(`Season ${W.season} begins!`);
  save(); show('hub');
}

// ---------------------------------------------------------------- full-screen landscape match mode
let fitHandler = null;
function safeInsets() {
  const d = document.createElement('div');
  d.style.cssText = 'position:fixed;visibility:hidden;padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)';
  document.body.append(d);
  const cs = getComputedStyle(d), v = k => parseFloat(cs[k]) || 0;
  const r = { t: v('paddingTop'), r: v('paddingRight'), b: v('paddingBottom'), l: v('paddingLeft') };
  d.remove();
  return r;
}
function enterMatchMode(lm) {
  document.body.classList.add('match-mode');
  keepAwake(true);                                    // no dimming / sleeping mid-match
  const refit = () => {
    lm.fit();
    const ins = safeInsets(), k = lm.VW / (lm.cv.getBoundingClientRect().width || window.innerWidth);
    lm.safe = { l: Math.round(ins.l * k), r: Math.round(ins.r * k), t: Math.round(ins.t * k), b: Math.round(ins.b * k) };
  };
  fitHandler = () => { for (const t of [60, 350, 900]) setTimeout(refit, t); };
  lm.onRefit = () => { const ins = safeInsets(), k = lm.VW / (lm.cv.getBoundingClientRect().width || window.innerWidth); lm.safe = { l: Math.round(ins.l * k), r: Math.round(ins.r * k), t: Math.round(ins.t * k), b: Math.round(ins.b * k) }; };
  window.addEventListener('resize', fitHandler); window.addEventListener('orientationchange', fitHandler);
  if (window.visualViewport) window.visualViewport.addEventListener('resize', fitHandler);
  refit();
}
function exitMatchMode() {
  document.body.classList.remove('match-mode');
  keepAwake(false);
  if (fitHandler) { window.removeEventListener('resize', fitHandler); window.removeEventListener('orientationchange', fitHandler); if (window.visualViewport) window.visualViewport.removeEventListener('resize', fitHandler); fitHandler = null; }
}
async function goFullscreen() {
  try {
    const d = document.documentElement;
    if (!document.fullscreenElement && d.requestFullscreen) await d.requestFullscreen({ navigationUI: 'hide' });
    if (screen.orientation && screen.orientation.lock) await screen.orientation.lock('landscape').catch(() => {});
  } catch (e) { /* iOS Safari: use Add to Home Screen instead */ }
}

// apply a live-engine result to player records (sim.js does this itself for quick sims)
function applyLive(res, home, away) {
  const byId = id => home.players.find(p => p.id === id) || away.players.find(p => p.id === id);
  for (const inj of res.injuries || []) { const p = byId(inj.id); if (p) { p.injured = inj.weeks; if (home.players.includes(p) && home.id === W.myTeam || away.players.includes(p) && away.id === W.myTeam) W.news.push(`Injury: ${p.name} is out for ${inj.weeks} week${inj.weeks > 1 ? 's' : ''}.`); } }
  for (const g of res.scorers) { if (g.id != null) byId(g.id).goals++; if (g.assist != null) byId(g.assist).assists++; }
  const r = RNG(W.seed + W.week * 13);
  for (const ids of res.lineups) for (const id of ids) { const p = byId(id); p.apps++; if (res.ratings && res.ratings[id]) p.ratings = (p.ratings || []).slice(-9).concat(res.ratings[id]); p.fitness = Math.max(55, p.fitness - 18 - Math.floor(r() * 8)); }
}

// the assistant swaps injured players out of your starting 11 (keeps the rest of your picks)
function coverInjuries(t) {
  const roles = formationRoles(t.formation);
  t.lineup.forEach((id, i) => {
    const p = t.players.find(x => x.id === id);
    if (!p || !(p.injured > 0)) return;
    const pool = t.players.filter(x => !t.lineup.includes(x.id) && !(x.injured > 0) && (x.role === 'GK') === (roles[i] === 'GK'));
    const sub = pool.sort((a, b) => rating({ ...b, role: roles[i] }) - rating({ ...a, role: roles[i] }))[0];
    if (sub) { t.lineup[i] = sub.id; W.news.push(`Assistant: ${sub.name} starts in place of the injured ${p.name}.`); }
  });
}

async function screenMatch(s, { watch, fixture = null }) {
  const nf = fixture || nextFixture();
  if (!nf) return show('hub');
  if (!nf.exhibition && !nf.campaign && !nf.trun) {
    coverInjuries(me());
    for (const t of [nf.home, nf.away]) if (t.id !== W.myTeam) autoLineup(t);
  }
  // the fixture seed fixes the matchday conditions (weather); the play itself gets a fresh seed every time you kick off
  const fixtureSeed = (W.seed * 1000 + W.week * 37 + nf.home.id * 7 + nf.away.id) >>> 0;
  const seed = (fixtureSeed ^ Math.floor(Math.random() * 0x7fffffff)) >>> 0;
  const commit = res => {
    if (nf.trun) {
      const win = res.hg > res.ag || (res.hg === res.ag && res.pens && res.pens[0] > res.pens[1]);
      res.trunOut = RUN.afterMatch(W.trun, { win, hg: res.hg, ag: res.ag, pens: res.pens }, res.padStats ? { stats: res.padStats } : null); res.trunWin = win; save(); return;
    }
    if (nf.campaign) { res.camp = CAMP.afterMatch(W, res, 0); res.evos = checkEvolutions(W.run ? W.run.squad : nf.home.players); CAMP.restClubs(W); save(); return; }
    if (nf.exhibition) {
      res.evos = [];
      for (const [side, t] of [[0, nf.home], [1, nf.away]]) { const real = (W.clubs || []).find(c => c.id === t.id); if (real) { const rr = { ...res, lineups: [res.lineups ? res.lineups[side] : t.lineup] }; CAMP.clubAfterMatch(real, rr, side); res.awakenings = (res.awakenings || []).concat(rr.awakenings || []); CAMP.restClubs(W, real); res.evos.push(...checkEvolutions(real.players)); } }
      save(); return;
    }
    if (nf.cup) playCup(res); else playWeek(res);
    // head-to-head (rivalries) and ability evolutions
    const opp = nf.home.id === W.myTeam ? nf.away : nf.home, mine = nf.home.id === W.myTeam ? res.hg : res.ag, theirs = nf.home.id === W.myTeam ? res.ag : res.hg;
    const h = (W.h2h = W.h2h || {})[opp.id] = W.h2h[opp.id] || { w: 0, d: 0, l: 0 };
    h[mine > theirs ? 'w' : mine < theirs ? 'l' : 'd']++;
    res.evos = checkEvolutions(nf.home.players.concat(nf.away.players));
    for (const ev of res.evos) W.news.push(`${ev.p.name}'s move evolved: ${ev.a.name}${ev.lvl >= 2 ? ` (now ${ev.a.tier}-tier)` : ''}!`);
    save();
  };
  const h7 = nf.size === 5 ? RUN.as5(nf.home) : as7(nf.home), a7 = nf.size === 5 ? RUN.as5(nf.away) : as7(nf.away);
  if (!watch) { const res = simulate(nf.home, nf.away, seed, { detail: true, engine: nf.academy ? { academy: true, knockout: true, phasesHalf: nf.academy.phasesHalf } : nf.cup ? { knockout: true } : null }); commit(res); return showResult(s, nf, res); }
  const cv = el('canvas', { id: 'matchcanvas', onclick: () => {
    if (mgrid.classList.contains('open')) { setDrawer(false); return; }        // tap the pitch to close the drawer
    view && view.skipReplay && view.skipReplay();
  } });
  const feed = el('div', { class: 'feed' });
  let finished = false;
  let tui = null;
  const finish = res => {
    if (finished) return; finished = true; if (tui) { res.padStats = tui.pad.stats; tui.destroy(); tui = null; }
    if (!nf.exhibition && !nf.campaign && !nf.trun) applyLive(res, nf.home, nf.away); commit(res); res.reel = lm; lm.keepAfterStop = true; showResult(s, nf, res);
  };
  const speedBtns = [1, 2, 4].map(k => el('button', { class: 'small' + (k === 1 ? ' on' : ''), onclick: e => {
    if (!view) return; view.speed = k; speedBtns.forEach(b => b.classList.remove('on')); e.target.classList.add('on'); } }, `${k}x`));
  const setDrawer = open => {
    mgrid.classList.toggle('open', open); drawerBtn.classList.toggle('on', open);
    if (view) view.padR = open ? Math.round(mgrid.getBoundingClientRect().width * view.VW / view.cv.getBoundingClientRect().width) : 0;
  };
  const drawerBtn = el('button', { class: 'small', onclick: () => setDrawer(!mgrid.classList.contains('open')) }, '☰ Team');
  let paused = false;
  const pauseBadge = el('div', { class: 'pausebadge', style: 'display:none' }, 'PAUSED');
  const pauseBtn = el('button', { class: 'small', onclick: () => { if (!view) return; paused = !paused; view.paused = paused; pauseBtn.textContent = paused ? '▶' : '⏸'; pauseBadge.style.display = paused ? '' : 'none'; } }, '⏸');
  const fsBtn = el('button', { class: 'small', onclick: () => goFullscreen() }, '⛶');
  const bar = el('div', { class: 'row matchbar' },
    drawerBtn, pauseBtn, ...speedBtns,
    el('button', { class: 'small', onclick: e => { if (!view) return; view.showNames = !view.showNames; e.target.classList.toggle('on', view.showNames); } }, 'Aa'),
    el('button', { class: 'small', id: 'mutebtn', onclick: e => { if (!view) return; const mt = !view.audio.muted; view.audio.setMuted(mt); e.target.textContent = mt ? '🔇' : '🔊'; } }, (() => { try { return localStorage.getItem('soccerpros-muted') === '1' ? '🔇' : '🔊'; } catch (e) { return '🔊'; } })()),
    fsBtn, el('button', { class: 'small', onclick: () => { if (view) { clearInterval(mgrTimer); const res = view.skip(); view = null; finish(res); } } }, '⏭'));
  const load = el('div', { class: 'dim' }, 'Dressing the players… 0%');
  const mySide = nf.exhibition || nf.campaign || nf.trun ? 0 : nf.home.id === W.myTeam ? 0 : 1;
  const mgr = el('div', { class: 'panel' });
  const mgrid = el('div', { class: 'grid2 matchgrid', style: 'display:none' }, mgr, el('div', { class: 'panel' }, el('h2', {}, 'Commentary'), feed));
  const ticker = el('div', { class: 'ticker' });
  mgrid.prepend(el('button', { class: 'small drawerclose', onclick: () => setDrawer(false) }, '✕ Close'));
  s.append(cv, bar, mgrid, ticker, pauseBadge);
  const SHOW = new Set(['overtime', 'goldengoal', 'shootout', 'pengoal', 'call', 'overtake', 'sss_end', 'vision', 'link', 'solo', 'gauntlet', 'beaten', 'zone', 'ego', 'sss', 'sss_chain', 'clash', 'ability', 'tactic', 'injury', 'pen', 'kickoff', 'goal', 'save', 'shot', 'post', 'bar', 'halftime', 'fulltime', 'dribble', 'corner', 'block', 'tackle', 'foul', 'yellow', 'red', 'penalty', 'freekick', 'sub']);
  const lm = new LiveMatch(cv, h7, a7, seed, {
    timeScale: 18,
    weatherSeed: fixtureSeed, arena: nf.arena || null, wx: nf.wx || null,
    crests: [crest(nf.home, 32), crest(nf.away, 32)],
    onEvent: e => {
      if (!e.text || !SHOW.has(e.type)) return;
      if (e.type === 'tackle' && Math.random() < 0.6) return;
      feed.prepend(el('div', { class: e.type === 'goal' ? 'goal' : e.move ? 'skill' : '' }, `${e.min}' `, e.text));
      if (['goal', 'save', 'shot', 'yellow', 'red', 'sub', 'injury', 'penalty', 'tactic', 'post', 'bar', 'offside'].includes(e.type)) { ticker.textContent = `${e.min}'  ${e.text}`; ticker.classList.add('show'); clearTimeout(ticker._t); ticker._t = setTimeout(() => ticker.classList.remove('show'), e.type === 'goal' ? 3000 : 2200); }
      while (feed.children.length > 60) feed.lastChild.remove();
    },
    onDone: res => { view = null; clearInterval(mgrTimer); setTimeout(() => finish(res), 400); },
    human: mySide, knockout: !!nf.cup || !!nf.campaign || !!nf.trun, week: W.week,
  });
  // ---- touchline: live mentality + substitutions (made at the next stoppage)
  let subOut = null;
  const drawMgr = () => {
    if (!lm.E) return;
    const E = lm.E, mine = E.players.filter(p => p.side === mySide);
    mgr.innerHTML = '';
    mgr.append(el('h2', {}, 'Touchline'));
    const ments = ['defensive', 'balanced', 'attacking'];
    if (!nf.campaign) mgr.append(el('div', { class: 'row', style: 'margin-bottom:8px' }, el('span', { class: 'dim' }, 'Mentality'),
      ...ments.map((mt, i) => el('button', { class: 'small' + (E.ment[mySide] === i - 1 ? ' on' : ''), onclick: () => { E.ment[mySide] = i - 1; drawMgr(); } }, mt))));
    // live formation: switches at the next stoppage
    const curF = E.formationOf(mySide), pend = (E.formQueue || []).find(q => q.side === mySide);
    const nOn = E.players.filter(p => p.side === mySide).length;
    if (!nf.campaign) mgr.append(el('div', { class: 'row', style: 'margin-bottom:8px;flex-wrap:wrap;gap:4px' }, el('span', { class: 'dim' }, 'Shape'),
      ...Object.keys(FORMATIONS).filter(f => FORMATIONS[f].length === nOn).map(f => el('button', { class: 'small' + (f === curF ? ' on' : '') + (pend && pend.f === f ? ' pending' : ''), onclick: () => { E.setFormation(mySide, f); blip(); drawMgr(); } }, f)),
      pend ? el('span', { class: 'dim' }, ` → ${pend.f} at the next stoppage`) : ''));
    const queued = E.subQueue.filter(q => q.side === mySide);
    if (!nf.campaign) mgr.append(el('div', { class: 'dim', style: 'margin-bottom:6px' }, `Subs used ${E.subsUsed[mySide]}/5` + (queued.length ? ` · ${queued.length} waiting for a stoppage` : '')));
    const tb = el('table', { class: 'mgr' });
    for (const pl of mine) {
      const st = Math.round(pl.stamina * 100);
      const isQ = queued.some(q => q.outId === pl.p.id);
      tb.append(el('tr', { class: subOut === pl.p.id ? 'sel' : '' },
        el('td', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[pl.role] }, posLabel(pl.role))),
        el('td', {}, pl.p.name, pl.yellow ? el('span', { class: 'ycard' }) : '', pl.injured ? el('span', { class: 'inj' }, ' ✚ hurt') : ''),
        el('td', {}, el('div', { class: 'stam' }, el('div', { style: `width:${st}%;background:${st > 70 ? '#3ecf6e' : st > 50 ? '#f2c230' : '#e5484d'}` })),
          pl.ab && pl.ab.length ? el('div', { class: 'stam spirit' }, el('div', { style: `width:${Math.round(pl.spirit)}%` })) : ''),
        el('td', {}, ...(pl.ab || []).map(a => el('span', { class: 'abdot t-' + a.tier + (pl.spirit >= TIERS[a.tier].cost ? ' ready' : ''), title: a.name }, a.tier))),
        el('td', {}, nf.campaign ? (PERSONAS[pl.p.persona] ? PERSONAS[pl.p.persona].icon : '') : isQ ? el('span', { class: 'dim' }, 'off next') : (E.subsUsed[mySide] + queued.length < 5 ? el('button', { class: 'small', onclick: () => { subOut = subOut === pl.p.id ? null : pl.p.id; drawMgr(); } }, subOut === pl.p.id ? 'cancel' : 'sub') : ''))));
    }
    mgr.append(tb);
    if (subOut != null) {
      const outPl = mine.find(p => p.p.id === subOut);
      const bench = E.bench(mySide).filter(p => !queued.some(q => q.inId === p.id)).sort((a, b) => (ROLE_GROUP[b.role] === ROLE_GROUP[outPl.role]) - (ROLE_GROUP[a.role] === ROLE_GROUP[outPl.role]) || overall(b) - overall(a));
      mgr.append(el('h2', { style: 'margin-top:10px' }, `Bring on for ${outPl.p.name}`),
        ...bench.slice(0, 8).map(p => el('div', { class: 'row benchrow' }, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role)), el('span', {}, p.name), gradeEl(overall(p)), el('span', { class: 'dim' }, ` fit ${Math.round(p.fitness)}%`), el('div', { class: 'spacer' }),
          el('button', { class: 'small primary', onclick: async () => { const id = subOut; subOut = null; drawMgr(); await lm.requestSub(mySide, id, p.id); drawMgr(); } }, 'Bring on'))));
    }
  };
  const mgrTimer = setInterval(() => { if (subOut == null) drawMgr(); }, 1500);
  drawMgr();
  view = lm; window.__lm = lm;
  tui = new ArcadeUI(lm, mySide, s, nf.trun && W.trun ? { ...W.trun.perks, heroId: W.trun.hero } : {}); window.__tui = tui;
  if (nf.trun) drawerBtn.style.display = 'none';
  // ---- pre-match: line-ups, conditions and key men while the players are dressed
  cv.style.display = 'none'; bar.style.display = 'none';
  const Wx = lm.E.weather;
  const cond = [Wx.night ? '🌙 Night, under the lights' : '☀️ Day', Wx.snow ? '❄️ Snow: the ball holds up' : Wx.rain ? '🌧 Rain: the ball will skid' : Wx.overcast ? '☁️ Overcast' : 'Clear skies'].join(' · ');
  const kick = el('button', { class: 'primary', disabled: '', onclick: () => { pre.remove(); cv.style.display = ''; bar.style.display = ''; mgrid.style.display = '';
    enterMatchMode(lm); if (view === lm) lm.start(); } }, 'Kick off ▶');
  const side = t => {
    const ids = t.lineup.slice(0, 11), roles = formationRoles(t.formation);
    const box = el('div', { class: 'panel' }, el('h2', {}, el('span', { class: 'row' }, crest(t, 28), ' ', t.name)),
      el('div', { class: 'dim' }, `${t.formation} · ${t.mentality || 'balanced'} · strength `, gradeEl(teamStrength(t)), ` ${teamStrength(t)}`));
    const grid = el('div', { class: 'xi' });
    ids.forEach((id, i) => {
      const p = t.players.find(x => x.id === id), cell = el('div', { class: 'xip' });
      portrait(p, t, 1.4).then(c => cell.prepend(c));
      cell.append(el('div', { class: 'xin' }, el('span', { class: 'pos pos-' + ROLE_GROUP[roles[i]] }, posLabel(roles[i])), ' ', p.name.split(' ').slice(-1)[0]), el('div', {}, gradeEl(overall(p)), ' ', overall(p)));
      grid.append(cell);
    });
    const star = ids.map(id => t.players.find(x => x.id === id)).sort((a, b) => overall(b) - overall(a))[0];
    box.append(grid, el('div', { class: 'dim', style: 'margin-top:6px' }, 'Key man: ', el('b', {}, star.name), ` (${unlockedMoves(star).length} special moves)`));
    return box;
  };
  const aceOf = t => t.lineup.slice(0, 11).map(id => t.players.find(x => x.id === id)).filter(p => p && p.role !== 'GK').sort((a, b) => overall(b) - overall(a))[0];
  const oppT = nf.home.id === W.myTeam ? nf.away : nf.home, rec = (W.h2h || {})[oppT.id];
  const rival = rec && (rec.w + rec.d + rec.l) >= 2 && rec.l >= rec.w;
  if (rival && !nf.exhibition && !nf.campaign) lm.E.rival = true;
  if (nf.campaign && nf.stage >= 4) lm.E.rival = true;          // the late stages are do-or-die
  const aceCard = (t, flip) => { const a = aceOf(t), c = el('div', { class: 'acecard' + (flip ? ' flip' : '') }); portrait(a, t, 2.4).then(cv2 => c.prepend(cv2));
    c.append(el('div', { class: 'acename' }, '★ ', a.name), el('div', {}, gradeEl(overall(a)), ' ', overall(a), ' · ', ...abilitiesOf(a).slice(0, 1).map(abChip))); return c; };
  const stare = el('div', { class: 'panel stare' }, el('div', { class: 'staretitle' }, rival ? `RIVALS · ${rec.w}W ${rec.d}D ${rec.l}L` : 'ACE vs ACE'),
    el('div', { class: 'row', style: 'justify-content:center;gap:10px;align-items:center' }, aceCard(nf.home, false), el('div', { class: 'starevs' }, 'VS'), aceCard(nf.away, true)));
  const pre = el('div', {}, el('div', { class: 'panel', style: 'text-align:center' },
    el('h2', {}, nf.trun ? `Tournament Run · ${RUN.ROUNDS[W.trun.round].name}` : nf.campaign ? `Academy · Match ${(W.run ? W.run.played : 0) + 1}/${CAMP.MATCHES} · ${nf.n}v${nf.n}` : nf.exhibition ? 'Quick Match' : nf.cup ? `${CUP_NAME} · ${nf.cup}` : `League · Week ${W.week + 1}`),
    el('div', { class: 'row', style: 'justify-content:center;gap:18px' }, crest(nf.home, 56), el('div', { class: 'score' }, 'VS'), crest(nf.away, 56)),
    el('div', { style: 'margin:6px 0' }, cond), load, el('div', { style: 'margin-top:8px' }, kick)),
    stare, el('div', { class: 'grid2' }, side(nf.home), side(nf.away)));
  s.prepend(pre);
  await lm.preload(f => { load.textContent = `Dressing the players… ${Math.round(f * 100)}%`; });
  load.textContent = 'Teams are out. Ready when you are.';
  kick.removeAttribute('disabled');
}

// ---------------------------------------------------------------- moves gallery
async function screenMoves(s, arg = {}) {
  const t = me();
  const cats = [...new Set(MOVE_UNLOCKS.map(r => r[1]))];
  const cat = arg.cat || cats[0];
  const perf = t.players.find(p => p.id === arg.pid) || t.players.slice().sort((a, b) => overall(b) - overall(a)).find(p => cat === 'keeper' ? p.role === 'GK' : p.role !== 'GK');
  const dir = arg.dir || 'SE';
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Special moves'),
    el('p', { class: 'dim' }, 'Every special move in the game. A player unlocks one by reaching the stat shown, and it can fire as a cut-in in a match.'),
    el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px' }, ...cats.map(c => el('button', { class: 'small' + (c === cat ? ' on' : ''), onclick: () => show('moves', { ...arg, cat: c, pid: null }) }, c.replace(/_/g, ' ')))),
    el('div', { class: 'row', style: 'margin-top:6px;gap:6px;flex-wrap:wrap' }, el('span', { class: 'dim' }, 'Performed by'),
      (() => el('select', { onchange: e => show('moves', { ...arg, cat, pid: +e.target.value }) }, ...t.players.filter(p => cat === 'keeper' ? p.role === 'GK' : p.role !== 'GK').map(p => el('option', { value: p.id, selected: p === perf ? '' : null }, `${p.name} (${posLabel(p.role)})`))))(),
      el('span', { class: 'dim' }, 'View'), ...['SE', 'E', 'S', 'NE', 'N'].map(d => el('button', { class: 'small' + (d === dir ? ' on' : ''), onclick: () => show('moves', { ...arg, cat, pid: perf.id, dir: d }) }, d)))));
  const grid = el('div', { class: 'movegrid' });
  s.append(grid);
  const opp = W.teams.find(x => x.id !== t.id);
  for (const [mv, c, stat, min] of MOVE_UNLOCKS.filter(r => r[1] === cat)) {
    const a = await nesAtlas(nesMoveFor(mv, c));
    if (!a) continue;
    const vw = a.frame_w, vh = a.frame_h, cx = 0, cy = 0;
    const zoom = 3;
    const cv = el('canvas', { width: vw * zoom, height: vh * zoom, style: 'background:#2f7d34;border-radius:4px;max-width:100%' });
    const g = cv.getContext('2d'); g.imageSmoothingEnabled = false;
    const look = nesLook(perf, t);
    const have = perf.stats[stat] !== undefined && perf.stats[stat] >= min;
    grid.append(el('div', { class: 'movecard' + (have ? ' have' : '') }, cv, el('div', {}, el('b', {}, prettyMove(mv))),
      el('div', { class: 'dim' }, `${stat} ${min}+ `, have ? el('span', { style: 'color:#3ecf6e' }, '✓ unlocked') : el('span', {}, `(has ${Math.round(perf.stats[stat] ?? 0)})`))));
    let f = 0;
    const tick = async () => {
      if (!cv.isConnected) return;
      const fr = await nesFrame(a, dir, f, look);
      g.clearRect(0, 0, cv.width, cv.height); if (fr) g.drawImage(fr, cx, cy, vw, vh, 0, 0, cv.width, cv.height);
      const d = a.durations[f]; f = (f + 1) % a.frames; setTimeout(tick, f === 0 ? d + 500 : d);
    };
    tick();
  }
}

// ---------------------------------------------------------------- kit & crest editor
const swatches = (cur, onPick) => el('div', { class: 'swatches' }, ...KIT_COLOURS.map((c, i) =>
  el('span', { class: 'sw' + (i === cur ? ' on' : ''), style: `background:${rgb(c)}`, onclick: () => onPick(i) })));
async function spriteStrip(players, t, dirs = ['S', 'SE', 'E', 'NE', 'N'], zoom = 3) {
  const a = await nesAtlas('idle');
  const c = el('canvas', { style: 'image-rendering:pixelated;background:#2f7d34;border-radius:6px' });
  c.width = a.frame_w * dirs.length * players.length; c.height = a.frame_h;
  c.style.width = c.width * zoom + 'px'; c.style.maxWidth = '100%'; c.style.height = 'auto';
  const g = c.getContext('2d');
  let x = 0;
  for (const p of players) for (const d of dirs) { const fr = await nesFrame(a, d, 0, nesLook(p, t)); if (fr) g.drawImage(fr, x, 0); x += a.frame_w; }
  return c;
}
async function screenKit(s, arg) {
  const t = arg && arg.club != null ? (W.clubs || []).find(c => c.id === arg.club) : me(), k = t.kit;
  const set = fn => { fn(); save(); show('kit', arg); };
  if (arg && arg.club != null) s.append(el('button', { onclick: () => show('clubs') }, `← ${t.name}`));
  // an empty team (just created) borrows two league players to model the kit
  const outfield = t.players.find(p => p.role !== 'GK') || W.teams[0].players.find(p => p.role !== 'GK'), keeper = t.players.find(p => p.role === 'GK') || W.teams[0].players.find(p => p.role === 'GK');
  const prev = el('div', { class: 'panel', style: 'text-align:center' }, el('h2', {}, 'Preview'));
  s.append(el('div', { class: 'grid2' },
    el('div', { class: 'panel' }, el('h2', {}, `${t.name} — kit`),
      el('div', { class: 'dim' }, 'Shirt'), swatches(k.jersey, i => set(() => k.jersey = i)),
      el('div', { class: 'dim' }, 'Trim / pattern colour'), swatches(k.trim, i => set(() => k.trim = i)),
      el('div', { class: 'dim' }, 'Shorts'), swatches(k.shorts, i => set(() => k.shorts = i)),
      el('div', { class: 'dim' }, 'Socks'), swatches(k.sock, i => set(() => k.sock = i)),
      el('div', { class: 'dim', style: 'margin-top:6px' }, `Pattern (${PATTERNS.length})`),
      el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px' }, ...PATTERNS.map(pt => el('button', { class: 'small' + (pt === k.pattern ? ' on' : ''), onclick: () => set(() => k.pattern = pt) }, pt.replace(/_/g, ' '))))),
    prev));
  prev.append(await spriteStrip([outfield, keeper], t, ['S', 'SE', 'N'], 3));
  // crest picker
  const crestPane = el('div', { class: 'panel' }, el('h2', {}, 'Crest'), el('div', { class: 'dim' }, 'Crest colours follow your shirt and trim.'));
  const grid = el('div', { class: 'crestgrid' });
  const cur = t.crest.art ?? ((t.id * 37 + t.crest.shape * 11 + t.crest.c1) % 128);
  for (let i = 0; i < 192; i++) {
    const fake = { ...t, crest: { ...t.crest, art: i, c1: k.jersey, c2: k.trim } };
    grid.append(el('span', { class: 'cpick' + (i === cur ? ' on' : ''), onclick: () => set(() => { t.crest.art = i; t.crest.c1 = k.jersey; t.crest.c2 = k.trim; }) }, crest(fake, 32)));
  }
  crestPane.append(grid);
  s.append(crestPane);
}

// ---------------------------------------------------------------- player look editor ("the barber")
async function screenLook(s, id) {
  const t = W.teams.find(x => x.players.some(p => p.id === id)), p = t.players.find(x => x.id === id), L = p.look;
  const set = fn => { fn(); save(); show('look', id); };
  s.append(el('button', { onclick: () => show('player', id) }, `← ${p.name}`));
  const prev = el('div', { class: 'panel', style: 'text-align:center' }, el('h2', {}, p.name));
  prev.append(await portrait(p, t, 4), el('div', { style: 'margin-top:8px' }, await spriteStrip([p], t, ['S', 'SE', 'E', 'NE', 'N'], 3)));
  const shapes = [...new Set(HAIR_SHAPES)], n = shapes.length, curShape = HAIR_SHAPES[((L.hair % HAIR_SHAPES.length) + HAIR_SHAPES.length) % HAIR_SHAPES.length];
  const hairs = el('div', { class: 'row', style: 'flex-wrap:wrap;gap:4px' }, ...shapes.map(sh => el('button', { class: 'small' + (sh === curShape ? ' on' : ''), onclick: () => set(() => L.hair = HAIR_SHAPES.indexOf(sh)) }, sh)));
  const cols = (arr, cur, fn) => el('div', { class: 'swatches' }, ...arr.map((c, i) => el('span', { class: 'sw' + (i === cur ? ' on' : ''), style: `background:${rgb(c)}`, onclick: () => set(() => fn(i)) })));
  s.append(el('div', { class: 'grid2' }, prev, el('div', { class: 'panel' }, el('h2', {}, 'Look'),
    el('div', { class: 'dim' }, `Hairstyle (${n})`), hairs,
    el('div', { class: 'dim' }, 'Hair colour'), cols(HAIR_COL, L.hairCol, i => L.hairCol = i),
    el('div', { class: 'dim' }, 'Skin tone'), cols(SKIN, L.skin, i => L.skin = i),
    el('div', { class: 'dim' }, 'Boots'), cols(BOOTS, L.boot, i => L.boot = i),
    el('div', { class: 'dim' }, 'Headwear'), el('div', { class: 'row', style: 'gap:4px' },
      ...[['none', -1, null], ['headband', 2, 'headband'], ['hairband', 0, 'hairband'], ...(p.role === 'GK' ? [['cap', 3, 'cap']] : [])].map(([lbl, col, acc]) =>
        el('button', { class: 'small' + ((acc === null ? L.headband < 0 : L.headband >= 0 && (L.accessory || 'headband') === acc) ? ' on' : ''), onclick: () => set(() => { L.headband = col < 0 ? -1 : (L.headband >= 0 ? L.headband : col); L.accessory = acc || undefined; }) }, lbl))),
    L.headband >= 0 ? el('div', {}, el('div', { class: 'dim' }, 'Headwear colour'), swatches(L.headband, i => set(() => L.headband = i))) : '',
    el('div', { class: 'row', style: 'gap:10px;margin-top:8px' },
      el('label', {}, el('input', { type: 'checkbox', checked: L.longSleeve ? '' : null, onchange: e => set(() => L.longSleeve = e.target.checked) }), ' long sleeves'),
      el('label', {}, el('input', { type: 'checkbox', checked: L.longSock ? '' : null, onchange: e => set(() => L.longSock = e.target.checked) }), ' long socks'),
      el('label', {}, el('input', { type: 'checkbox', checked: L.armband ? '' : null, onchange: e => set(() => L.armband = e.target.checked) }), ' captain armband')))));
}

// ---------------------------------------------------------------- transfers
function screenTransfers(s, arg = {}) {
  const t = me();
  const f = { group: arg.group || '', max: arg.max || 0 };
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Transfer market'),
    el('div', { class: 'row' }, el('b', {}, `Budget ${money(t.budget)}`), el('span', { class: 'dim' }, ` · squad ${t.players.length}/30`), el('div', { class: 'spacer' }),
      el('span', { class: 'dim' }, 'Position'), ...['', 'GK', 'DF', 'MF', 'FW'].map(g => el('button', { class: 'small' + (f.group === g ? ' on' : ''), onclick: () => show('transfers', { ...f, group: g }) }, g ? POS_LABEL[g] : 'All')),
      el('span', { class: 'dim' }, 'Affordable'), el('button', { class: 'small' + (f.max ? ' on' : ''), onclick: () => show('transfers', { ...f, max: f.max ? 0 : t.budget }) }, f.max ? 'on' : 'off'))));
  const list = market(W, t.id, f).slice(0, 40);
  const tb = el('table', {}, el('tr', {}, ...['Player', 'Pos', 'Age', 'OVR', 'Pot', 'Club', 'Fee', ''].map(h => el('th', {}, h))));
  for (const it of list) {
    const p = it.p;
    tb.append(el('tr', {},
      el('td', {}, el('a', { href: '#', onclick: e => { e.preventDefault(); show('player', p.id); } }, p.name)),
      el('td', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role))), el('td', {}, p.age), el('td', {}, gradeEl(overall(p)), ' ', overall(p)),
      el('td', { class: 'dim' }, p.potential), el('td', {}, el('span', { class: 'row' }, crest(it.t, 16), ' ', it.t.short, it.starter ? el('span', { class: 'dim' }, ' · starter') : '')),
      el('td', {}, money(it.fee)),
      el('td', {}, el('button', { class: 'small primary', disabled: t.budget < it.fee ? '' : null, onclick: () => {
        if (!confirm(`Sign ${p.name} from ${it.t.name} for ${money(it.fee)}?`)) return;
        const err = buy(W, t.id, it); if (err) alert(err); else { autoLineup(t); save(); show('transfers', f); } } }, 'Sign'))));
  }
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Available players'), tb));
  // selling
  const mine = el('table', {}, el('tr', {}, ...['Player', 'Pos', 'Age', 'OVR', 'Value', ''].map(h => el('th', {}, h))));
  for (const p of t.players.slice().sort((a, b) => overall(b) - overall(a))) {
    mine.append(el('tr', {}, el('td', {}, p.name), el('td', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[p.role] }, posLabel(p.role))), el('td', {}, p.age),
      el('td', {}, gradeEl(overall(p)), ' ', overall(p)), el('td', {}, money(value(p))),
      el('td', {}, el('button', { class: 'small', onclick: () => {
        const off = sellOffer(W, t.id, p);
        if (!off) return alert('No club can afford him right now.');
        if (!confirm(`${off.t.name} offer ${money(off.fee)} for ${p.name}. Accept?`)) return;
        const err = sell(W, t.id, p, off); if (err) alert(err); else { save(); show('transfers', f); } } }, 'Sell'))));
  }
  s.append(el('div', { class: 'panel' }, el('h2', {}, 'Your squad'), mine));
}

// ---------------------------------------------------------------- cup bracket
function screenCup(s) {
  const C = W.cup;
  const pane = el('div', { class: 'panel' }, el('h2', {}, `${CUP_NAME} · Season ${W.season}`),
    el('p', { class: 'dim' }, `Knockout, one match, penalties if level. Rounds are played in weeks ${CUP_WEEKS.map(w => w + 1).join(', ')}. Winner takes £5M.`));
  const grid = el('div', { class: 'bracket' });
  CUP_ROUNDS.forEach((name, ri) => {
    const col = el('div', { class: 'bround' }, el('h3', {}, name));
    const ties = C.rounds[ri] || [];
    if (!ties.length) col.append(el('div', { class: 'dim' }, `Week ${CUP_WEEKS[ri] + 1}`));
    for (const tie of ties) {
      const row = (id, g, win) => el('div', { class: 'brow' + (win ? ' win' : '') + (id === W.myTeam ? ' mine' : '') }, crest(team(id), 16), el('span', {}, team(id).name), el('b', {}, g ?? ''));
      col.append(el('div', { class: 'btie' }, row(tie.home, tie.hg, tie.win === tie.home), row(tie.away, tie.ag, tie.win === tie.away),
        tie.pens ? el('div', { class: 'dim', style: 'font-size:11px' }, `pens ${tie.pens[0]}-${tie.pens[1]}`) : ''));
    }
    grid.append(col);
  });
  pane.append(grid);
  if (C.winner != null) pane.append(el('h2', { style: 'margin-top:12px' }, `🏆 ${team(C.winner).name}`));
  s.append(pane);
}

function showResult(s, nf, res) {
  exitMatchMode();
  if (view) { view.stop(); view = null; }
  s.innerHTML = '';
  nav('hub');
  const goals = res.events.filter(e => e.type === 'goal');
  const name = id => nf.home.players.concat(nf.away.players).find(p => p.id === id)?.name || '';
  const tie = nf.cup && W.cup ? W.cup.rounds.flat().find(t => t.home === nf.home.id && t.away === nf.away.id && t.hg != null) : null;
  const tr = res.trunOut;
  if (nf.trun) s.append(el('div', { class: 'campres ' + (res.trunWin ? 'win' : 'loss') },
    el('div', { class: 'campverdict' }, res.trunWin ? (res.pens ? 'THROUGH ON PENALTIES!' : 'THROUGH!') : tr && tr.saved ? 'SECOND CHANCE!' : (res.pens ? 'OUT ON PENALTIES…' : 'KNOCKED OUT…')),
    el('div', {}, tr && tr.champion ? 'You won the Final!' : res.trunWin ? 'Pick a card, then sign one of theirs.' : tr && tr.saved ? 'Your Second Chance card is spent. Same round again.' : 'The run is over.'),
    res.padStats ? el('div', { class: 'dim' }, `You: ${res.padStats.goals || 0} goals · ${res.padStats.shots} shots · ${res.padStats.skills} skills · ${res.padStats.tackles} tackles`) : ''));
  s.append(el('div', { class: 'panel' }, el('h2', {}, nf.trun ? 'Full time' : nf.campaign ? `Academy · ${nf.n}v${nf.n} — full time` : nf.exhibition ? 'Quick Match — full time' : nf.cup ? `${CUP_NAME} · ${nf.cup} — full time` : 'Full time'),
    (tie && tie.pens) || res.pens ? (pp => el('div', { style: 'text-align:center;color:var(--accent2)' }, `${(pp[0] > pp[1] ? nf.home : nf.away).name} win ${Math.max(...pp)}-${Math.min(...pp)} on penalties`))(res.pens || tie.pens) : '',
    el('div', { class: 'row', style: 'justify-content:center;gap:24px' }, el('div', { style: 'text-align:center' }, crest(nf.home, 56), el('div', {}, nf.home.name)),
      el('div', { class: 'score' }, `${res.hg} - ${res.ag}`), el('div', { style: 'text-align:center' }, crest(nf.away, 56), el('div', {}, nf.away.name))),
    el('div', { style: 'text-align:center;margin-top:8px' }, ...goals.map(g => el('div', {}, `⚽ ${g.min}' ${name(g.player)} (${(g.team ? nf.away : nf.home).short})`))),
    ...(res.evos || []).map(ev => el('div', { class: 'evo' }, el('b', {}, 'EVOLUTION! '), `${ev.p.name}: `, abChip(ev.a))),
    ...[res.camp && res.camp.sss, ...(res.awakenings || [])].filter(Boolean).map(aw => el('div', { class: 'evo sssawake' }, el('b', {}, 'AWAKENING! '), `${aw.p.name} has awakened an SSS skill: `, sssChip(aw.p, true), el('div', { class: 'dim' }, SSS[aw.kind].desc))),
    res.camp ? el('div', { class: 'campres ' + (res.camp.win ? 'win' : 'loss') },
      el('div', { class: 'campverdict' }, res.camp.win ? (res.camp.pens ? 'WON ON PENALTIES!' : 'VICTORY!') : (res.camp.pens ? 'LOST ON PENALTIES…' : 'DEFEATED…')),
      el('div', {}, (nx => ({ champion: res.camp.flawless ? 'FLAWLESS! ACADEMY CHAMPIONS — a 100 is within reach!' : 'ACADEMY CHAMPIONS!', hold: 'Still on top: 7v7 again. Sign one of theirs.', up: `Up to ${nx}! Sign one of theirs.`,
        down: `${res.camp.taken ? res.camp.taken.name + ' goes to them. ' : ''}Down to ${nx}.`, signed: `They signed YOU! You move up to ${nx} with ${W.run ? W.run.name : 'them'}.`,
        out: `Not signed (${Math.round((res.camp.pickChance || 0) * 100)}% chance). Losing the opening 3v3 ends the run.` })[res.camp.bracket] || '')(`${CAMP.STAGES[res.camp.next]}v${CAMP.STAGES[res.camp.next]}`)),
      (() => { const h = W.run && W.run.squad.find(p => p.hero) || (nf.home.players || []).find(p => p.hero); if (!h) return ''; const ul = res.camp.levels.filter(l => l.p === h);
        return el('div', {}, el('b', {}, `+${res.camp.xp[h.id] || 0} XP`), ul.length ? ` · LEVEL UP → Lv ${ul[ul.length - 1].lv}` : '', ul.some(l => l.breakthrough) ? el('b', { class: 'brk' }, ' · BREAKTHROUGH!') : '',
          Object.keys(res.camp.usage || {}).length ? el('div', { class: 'dim' }, 'Grew from use: ', Object.entries(res.camp.usage).map(([k, v]) => `${(OUTFIELD_LABELS[k] || GK_LABELS[k] || k)} +${v}`).join(' · ')) : ''); })(),
      res.camp.grew.length ? el('div', { class: 'dim' }, 'Growth: ', res.camp.grew.map(g => `${g.p.name} +${g.d}`).join(' · ')) : '') : '',
    el('table', { style: 'max-width:420px;margin:10px auto' }, ...[['Possession', res.stats.possession.map(v => v + '%')], ['Shots', res.stats.shots], ['On target', res.stats.onTarget],
      ['Corners', res.stats.corners], ['Fouls', res.stats.fouls], ['Yellow cards', res.stats.yellows], ['Red cards', res.stats.reds]].filter(([, v]) => v)
      .map(([k, v]) => el('tr', {}, el('td', { style: 'text-align:right' }, v[0]), el('td', { class: 'dim', style: 'text-align:center' }, k), el('td', {}, v[1])))),
    el('div', { class: 'row', style: 'justify-content:center' },
      res.reel && res.reel.goalClips && res.reel.goalClips.length ? el('button', { onclick: e => {
        const cv = el('canvas', { id: 'matchcanvas', onclick: () => res.reel.skipReplay() });
        e.target.replaceWith(cv);
        res.reel.playHighlights(cv, () => { cv.replaceWith(el('div', { class: 'dim', style: 'text-align:center' }, 'End of highlights')); res.reel.audio.stop(); });
      } }, `▶ Watch goal highlights (${res.reel.goalClips.length})`) : '',
      el('button', { class: 'primary', onclick: () => { if (res.reel) { res.reel.keepAfterStop = false; res.reel.stop(); } show(nf.trun ? 'run' : nf.campaign ? 'campaign' : nf.exhibition ? 'exhibition' : W.myTeam == null ? 'start' : 'hub'); } }, 'Continue'))));
  // player ratings from the live engine
  if (res.ratings) {
    const R = res.ratings, all = Object.keys(R).map(Number);
    const motm = all.sort((a, b) => R[b] - R[a])[0];
    const col = (t, ids) => el('div', { class: 'panel' }, el('h2', {}, el('span', { class: 'row' }, crest(t, 20), ' ', t.name)),
      el('table', {}, ...ids.map(id => { const pl = t.players.find(p => p.id === id); const r = R[id];
        return el('tr', {}, el('td', {}, el('span', { class: 'pos pos-' + ROLE_GROUP[pl.role] }, posLabel(pl.role))), el('td', {}, pl.name, id === motm ? el('span', { class: 'motm' }, ' ★ MOTM') : '',
          ...(res.cards || []).filter(c => c.id === id).map(c => el('span', { class: c.kind === 'red' ? 'rcard' : 'ycard' }))),
          el('td', { class: 'rating r' + Math.floor(r) }, r.toFixed(1))); })));
    s.append(el('div', { class: 'grid2' }, col(nf.home, res.lineups[0]), col(nf.away, res.lineups[1])));
  }
}

// ---------------------------------------------------------------- boot
// 8v8 league saves move up to 11-a-side: bigger squads (18), 11-player shapes, the full 105 x 68 pitch
function migrate11(W) {
  if (W.format === '11v11') return;
  const r = RNG((W.seed || 1) + 77);
  for (const t of W.teams) {
    const lvl = Math.round(t.players.reduce((a, p) => a + overall(p), 0) / Math.max(1, t.players.length));
    const need = SQUAD_ROLES.slice();
    for (const p of t.players) { const i = need.indexOf(p.role); if (i >= 0) need.splice(i, 1); }
    const used = new Set(t.players.map(p => p.num));
    for (const ro of need.slice(0, Math.max(0, 18 - t.players.length))) {
      let n; do { n = r.int(1, 60); } while (used.has(n)); used.add(n);
      const p = makePlayer(r, ro, lvl, t.kit, n); if (ro === 'GK' && p.look.accessory === 'cap') delete p.look.accessory;
      t.players.push(p);
    }
    t.formation = formationsFor(11).includes(t.formation) ? t.formation : LEGACY_FORMATION[t.formation] || '4-4-2';
    autoLineup(t);
  }
  W.format = '11v11';
  W.news = W.news || [];
  if (W.myTeam != null) { W.news.push('The league is back to 11-a-side on full-size pitches. Every club has signed new players: check your squad and formation in Tactics.'); save(); }
}
async function boot(fresh = false) {
  $('#loading').style.display = 'flex';
  if (!(await nesReady())) { $('#loading').textContent = 'Could not load sprites'; return; }
  { const tb = $('#topbar'); if (tb && !$('#ver')) tb.insertBefore(el('span', { id: 'ver', class: 'ver', title: BUILD }, 'v' + VERSION), $('#clubchip')); }
  const raw = !fresh && localStorage.getItem(SAVE);
  W = raw ? JSON.parse(raw) : newWorld((Math.random() * 1e9) >>> 0);
  syncPID(W); migrate11(W);
  // one-time: every league and club squad is B (70) or better
  if ((W.clubs || []).length && !W.clubs.some(c => c.primary)) { const c = W.clubs.find(x => x.mine) || W.clubs[0]; c.primary = true; W.clubs = [c, ...W.clubs.filter(x => x !== c)]; }
  if (!W.bCut) { W.bCut = true; let n = 0; for (const t of [...(W.teams || []), ...(W.clubs || [])]) for (const p of t.players) if (liftToB(p)) n++; if (n && W.myTeam != null) (W.news = W.news || []).push(`The league is B-rank and up now: ${n} players were brought up to standard.`); }
  // a league with a legend or two: at most two S-rank players across the league hold an SSS skill
  if (!W.sssSeeded) {
    W.sssSeeded = true;
    const elite = W.teams.flatMap(t => t.lineup.map(id => t.players.find(p => p.id === id))).filter(p => p && overall(p) >= 86).sort((a, b) => overall(b) - overall(a));
    for (const p of elite.slice(0, 2)) if (Math.random() < 0.6) p.sss = sssFor(p);
  }
  if (!W.cup) newCup(W);
  if (!W.board && W.myTeam != null) newBoard(W);
  syncPID(W);
  $('#loading').style.display = 'none';
  show(W.myTeam == null ? 'start' : 'hub');
}
boot();
