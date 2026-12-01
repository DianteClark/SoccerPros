// Sprite engine: loads v2 atlases, recolours slot sheets into a player's look,
// paints jersey patterns from UV maps, overlays hair at head anchors. Everything is cached.
import { KIT_COLOURS, SKIN, HAIR_COL, BOOTS } from './data.js';

const BASE = 'assets/sprites/';
let SLOTMAP = null;          // 'r,g,b' -> slot char (v2 compatibility)
let SLOTINFO = null;         // 'r,g,b' -> {base, tone} (v3: 4 tones per slot)
let HAIRMETA = null;
const atlasCache = {}, imgCache = {}, dataCache = {}, frameCache = new Map(), hairCache = new Map();

function loadImage(src) {
  if (!imgCache[src]) imgCache[src] = new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(src); i.src = src; });
  return imgCache[src];
}
async function imageData(src) {
  if (!dataCache[src]) dataCache[src] = loadImage(src).then(img => {
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0);
    return g.getImageData(0, 0, img.width, img.height);
  });
  return dataCache[src];
}

export async function initSprites() {
  const slots = await (await fetch(BASE + 'slots.json')).json();
  SLOTMAP = {};
  SLOTINFO = {};
  for (const [ch, v] of Object.entries(slots.slots)) {
    SLOTMAP[v.rgb.join(',')] = ch;
    SLOTINFO[v.rgb.join(',')] = { base: v.base || 'outline', tone: v.tone || 'mid', rgb: v.rgb };
  }
  HAIRMETA = await (await fetch(BASE + 'hair/hair.json')).json();
  try {
    const pj = await (await fetch('assets/patterns/patterns.json')).json();
    for (const pt of pj.patterns) PATTERN_FN[pt.name] = new Function('u', 'v', 'back', 'return ' + pt.expr);
  } catch (e) { /* built-in patterns only */ }
  try { PORTRAITS = await (await fetch('assets/portraits/portraits.json')).json(); } catch (e) { PORTRAITS = null; }
  return { slots, hair: HAIRMETA };
}
export const hairCount = () => (HAIRMETA ? HAIRMETA.styles.length : 41);

export async function atlas(cat, move) {
  const key = cat + '/' + move;
  if (!atlasCache[key]) atlasCache[key] = fetch(BASE + key + '/atlas.json').then(r => r.ok ? r.json() : null).then(a => {
    if (a) a.base = BASE + key + '/'; return a;
  }).catch(() => null);
  return atlasCache[key];
}

// ---------------------------------------------------------------- looks -> palettes (v3: base colour x tone)
const TONE = {
  mid: c => c,
  hi: ([r, g, b]) => { const k = (0.3 * r + 0.59 * g + 0.11 * b) > 60 ? 0.30 : 0.22; return [Math.min(255, r + (255 - r) * k + 6), Math.min(255, g + (255 - g) * k + 4), Math.min(255, b + (255 - b) * k)]; },
  shade: ([r, g, b]) => [r * 0.70, g * 0.70, b * 0.76 + 14],
  deep: ([r, g, b]) => [r * 0.42 + 4, g * 0.38 + 2, b * 0.46 + 18],
};
const FIXED = { outline: [20, 12, 28], eye: [24, 16, 20], eye_white: [236, 236, 228] };
const lum = c => 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
export function toneRGB(base, tone, bases) {
  if (tone === 'fixed' || !bases[base]) return FIXED[base] || [20, 12, 28];
  return (TONE[tone] || TONE.mid)(bases[base]).map(v => Math.max(0, Math.min(255, Math.round(v))));
}
export function lookPalette(player, team, opts = {}) {
  const kit = team.kit, L = player.look;
  const keeper = player.role === 'GK';
  const jersey = keeper ? (team.keeperKit || [250, 210, 30]) : KIT_COLOURS[kit.jersey];
  const trim = keeper ? [20, 20, 24] : KIT_COLOURS[kit.trim];
  const skin = SKIN[L.skin], hair = HAIR_COL[L.hairCol % HAIR_COL.length], boot = BOOTS[L.boot % BOOTS.length];
  const sock = KIT_COLOURS[kit.sock];
  const bases = {
    skin, jersey, trim, sleeve: jersey, armband: L.armband ? [250, 200, 20] : jersey,
    forearm: (L.longSleeve || keeper) ? jersey : skin, hand: keeper ? [240, 240, 240] : skin,
    shorts: keeper ? [20, 20, 24] : KIT_COLOURS[kit.shorts], shin: L.longSock ? sock : skin, sock, boot,
    boot_trim: lum(boot) < 110 ? [240, 240, 240] : [30, 30, 36], hair, brow: lum(hair) > 150 ? TONE.shade(hair).map(Math.round) : hair,
    headband: L.headband >= 0 ? KIT_COLOURS[L.headband] : [250, 250, 250],
  };
  const jl = lum(jersey), tl = lum(trim);
  // shirt number colour: the trim if it contrasts with the shirt, else white/black
  const numCol = Math.abs(jl - tl) > 70 ? trim : jl > 140 ? [24, 24, 30] : [245, 245, 240];
  return { bases: { ...bases, number: numCol }, pattern: keeper ? 'plain' : kit.pattern, num: player.num };
}
const lookKey = (player, team) => `${team.id}:${player.id}:${JSON.stringify(player.look)}:${team.kit.jersey},${team.kit.trim},${team.kit.pattern}`;

const PATTERN_FN = {};
// 3x5 digits for shirt numbers on the back (UV B == 160), drawn in u 0.28..0.72, v 0.34..0.80
const DIGITS = ['111101101101111', '010110010010111', '111001111100111', '111001111001111', '101101111001001', '111100111001111', '111100111101111', '111001001010010', '111101111101111', '111101111001111'];
function numberPixel(num, u, v) {
  if (u < 0.28 || u > 0.72 || v < 0.34 || v > 0.80) return false;
  const str = String(num % 100), w = str.length * 4 - 1;
  const gx = Math.floor((u - 0.28) / 0.44 * w), gy = Math.floor((0.80 - v) / 0.46 * 5);
  const di = Math.floor(gx / 4), cx = gx % 4;
  if (di >= str.length || cx === 3 || gy < 0 || gy > 4) return false;
  return DIGITS[+str[di]][gy * 3 + cx] === '1';
}
let PORTRAITS = null;
function patternTrim(p, u, v, back = false) {
  if (PATTERN_FN[p]) { try { return !!PATTERN_FN[p](u, v, back); } catch (e) { return false; } }
  switch (p) {
    case 'stripes': return Math.floor(u * 6) % 2 === 1;
    case 'hoops': return Math.floor(v * 5) % 2 === 1;
    case 'halves': return u > 0.5;
    case 'sash': return Math.abs(u - v) < 0.17;
    case 'pinstripes': return Math.floor(u * 10) % 3 === 0;
    case 'center_stripe': return Math.abs(u - 0.5) < 0.12;
    case 'chevron': return Math.abs(v - 0.62 + Math.abs(u - 0.5) * 0.6) < 0.09;
    case 'quarters': return (u > 0.5) !== (v > 0.5);
    case 'shoulders': return v > 0.78;
    default: return false;
  }
}

// ---------------------------------------------------------------- hair
async function hairCanvas(styleIdx, colourIdx, dir, layer, rot, accFile = null, accCol = null) {
  const key = `${styleIdx}:${colourIdx}:${dir}:${layer}:${rot}:${accFile}:${accCol}`;
  if (hairCache.has(key)) return hairCache.get(key);
  const p = (async () => {
    const meta = HAIRMETA.styles[styleIdx % HAIRMETA.styles.length];
    const cell = HAIRMETA.cell, col = HAIRMETA.dirs.indexOf(dir), row = layer === 'back' ? 1 : 0;
    const c = document.createElement('canvas'); c.width = cell; c.height = cell;
    const g = c.getContext('2d'), out = g.createImageData(cell, cell);
    const hb = { hair: HAIR_COL[colourIdx % HAIR_COL.length], headband: accCol || [250, 250, 250] };
    hb.brow = hb.hair;
    const data = layer === 'acc' ? await imageData(BASE + 'hair/' + accFile) : await imageData(BASE + 'hair/' + meta.file);
    for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) {
      const si = ((row * cell + y) * data.width + col * cell + x) * 4;
      if (!data.data[si + 3]) continue;
      const info = SLOTINFO[`${data.data[si]},${data.data[si + 1]},${data.data[si + 2]}`];
      const rgb = info ? toneRGB(info.base, info.tone, hb) : [20, 12, 28];
      // rotate rot*90 clockwise about the centre
      let X = x, Y = y;
      for (let k = 0; k < rot; k++) { const t = X; X = cell - 1 - Y; Y = t; }
      const di = (Y * cell + X) * 4;
      out.data[di] = rgb[0]; out.data[di + 1] = rgb[1]; out.data[di + 2] = rgb[2]; out.data[di + 3] = 255;
    }
    g.putImageData(out, 0, 0);
    return c;
  })();
  hairCache.set(key, p);
  return p;
}

// ---------------------------------------------------------------- one recoloured frame for one actor
function cmap(pal, base, tone) {
  const m = pal.memo || (pal.memo = {});
  const k = base + '/' + tone;
  return m[k] || (m[k] = toneRGB(base, tone, pal.bases));
}
async function actorFrame(a, actorId, dir, frame, pal, key) {
  const ck = `${a.base}|${actorId}|${dir}|${frame}|${key}`;
  if (frameCache.has(ck)) return frameCache.get(ck);
  const p = (async () => {
    const fw = a.frame_w, fh = a.frame_h, r = a.dirs.indexOf(dir);
    const body = await imageData(a.base + a.sheets[actorId]);
    const uv = await imageData(a.base + a.uv[actorId]);
    const c = document.createElement('canvas'); c.width = fw; c.height = fh;
    const g = c.getContext('2d'), out = g.createImageData(fw, fh);
    for (let y = 0; y < fh; y++) for (let x = 0; x < fw; x++) {
      const si = ((r * fh + y) * body.width + frame * fw + x) * 4;
      if (!body.data[si + 3]) continue;
      const k = `${body.data[si]},${body.data[si + 1]},${body.data[si + 2]}`;
      const info = SLOTINFO[k];
      let rgb;
      if (!info) rgb = [20, 12, 28];
      else if (info.base === 'jersey' && pal.num != null && dir === 'N' && uv.data[si + 2] > 0 && uv.data[si + 2] < 200 && numberPixel(pal.num, uv.data[si] / 255, uv.data[si + 1] / 255)) rgb = cmap(pal, 'number', info.tone === 'hi' ? 'mid' : info.tone);
      else if (info.base === 'jersey' && uv.data[si + 2] && patternTrim(pal.pattern, uv.data[si] / 255, uv.data[si + 1] / 255, uv.data[si + 2] < 200)) rgb = cmap(pal, 'trim', info.tone);
      else rgb = cmap(pal, info.base, info.tone);
      const di = (y * fw + x) * 4;
      out.data[di] = rgb[0]; out.data[di + 1] = rgb[1]; out.data[di + 2] = rgb[2]; out.data[di + 3] = 255;
    }
    g.putImageData(out, 0, 0);
    return c;
  })();
  frameCache.set(ck, p);
  if (frameCache.size > 4000) frameCache.delete(frameCache.keys().next().value);
  return p;
}

const fxCache = new Map();
async function fxFrame(a, dir, frame) {
  const ck = `${a.base}|fx|${dir}|${frame}`;
  if (fxCache.has(ck)) return fxCache.get(ck);
  const p = (async () => {
    const img = await loadImage(a.base + a.fx);
    const c = document.createElement('canvas'); c.width = a.frame_w; c.height = a.frame_h;
    c.getContext('2d').drawImage(img, frame * a.frame_w, a.dirs.indexOf(dir) * a.frame_h, a.frame_w, a.frame_h, 0, 0, a.frame_w, a.frame_h);
    return c;
  })();
  fxCache.set(ck, p);
  return p;
}

/**
 * Compose one frame of a move. cast: { actorId: {player, team} } (missing actors are skipped).
 * Returns a canvas (frame_w x frame_h) or null.
 */
export async function composeFrame(a, dir, frame, cast, { fx = true } = {}) {
  if (!a) return null;
  const c = document.createElement('canvas'); c.width = a.frame_w; c.height = a.frame_h;
  const g = c.getContext('2d');
  const cell = a.cells[dir][frame];
  for (const ac of cell) {
    const who = cast[ac.id];
    if (!who) continue;
    const pal = lookPalette(who.player, who.team);
    const key = lookKey(who.player, who.team);
    const L = who.player.look, h = ac.head;
    const hc = HAIRMETA.cell / 2;
    const back = await hairCanvas(L.hair, L.hairCol, h.dir, 'back', h.rot);
    g.drawImage(back, Math.round(h.x - hc), Math.round(h.y - hc));
    g.drawImage(await actorFrame(a, ac.id, dir, frame, pal, key), 0, 0);
    g.drawImage(await hairCanvas(L.hair, L.hairCol, h.dir, 'front', h.rot), Math.round(h.x - hc), Math.round(h.y - hc));
    const acc = accessoryOf(who.player);
    if (acc) g.drawImage(await hairCanvas(L.hair, L.hairCol, h.dir, 'acc', h.rot, acc.file, acc.col), Math.round(h.x - hc), Math.round(h.y - hc));
  }
  if (fx) g.drawImage(await fxFrame(a, dir, frame), 0, 0);
  return c;
}

function accessoryOf(player) {
  const L = player.look, list = HAIRMETA && HAIRMETA.accessories;
  if (!list || L.headband == null || L.headband < 0) return null;
  const kind = list.find(a => a.name === (L.accessory || 'headband')) || list[0];
  return { file: kind.file, col: KIT_COLOURS[L.headband] };
}
// ---------------------------------------------------------------- crests (assets/crests, 4 bases x 4 tones)
let CRESTMETA = null;
const crestCache = new Map();
export async function crestImage(idx, bases) {
  const key = idx + ':' + JSON.stringify(bases);
  if (crestCache.has(key)) return crestCache.get(key);
  const p = (async () => {
    if (!CRESTMETA) CRESTMETA = fetch('assets/crests/crests.json').then(r => r.json()).then(m => {
      m.map = {}; for (const v of Object.values(m.slots)) m.map[v.rgb.join(',')] = v; return m; });
    const meta = await CRESTMETA;
    const info = meta.crests[idx % meta.crests.length];
    const data = await imageData('assets/crests/' + info.file);
    const c = document.createElement('canvas'); c.width = data.width; c.height = data.height;
    const g = c.getContext('2d'), out = g.createImageData(data.width, data.height);
    for (let i = 0; i < data.data.length; i += 4) {
      if (!data.data[i + 3]) continue;
      const v = meta.map[`${data.data[i]},${data.data[i + 1]},${data.data[i + 2]}`];
      const rgb = !v ? [data.data[i], data.data[i + 1], data.data[i + 2]] : (bases[v.base] && v.tone !== 'fixed') ? toneRGB(v.base, v.tone, bases) : v.rgb;
      out.data[i] = rgb[0]; out.data[i + 1] = rgb[1]; out.data[i + 2] = rgb[2]; out.data[i + 3] = data.data[i + 3];
    }
    g.putImageData(out, 0, 0);
    return c;
  })();
  crestCache.set(key, p);
  return p;
}

// ---------------------------------------------------------------- UI portraits (64x64 busts)
// layers: hair back -> bust -> beard -> hair front -> accessory, all recoloured like the sprites
const portraitCache = new Map();
export function portraitAvailable() { return !!PORTRAITS; }
export async function portraitCanvas(player, team) {
  const key = lookKey(player, team) + ':' + player.role;
  if (portraitCache.has(key)) return portraitCache.get(key);
  const p = (async () => {
    const P = PORTRAITS, L = player.look, base = 'assets/portraits/';
    const pal = lookPalette(player, team);
    const N = P.cell | 0 || 64;
    const c = document.createElement('canvas'); c.width = N; c.height = N;
    const out = new ImageData(N, N);
    const paint = (data, row, uvd) => {
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        const si = ((row * N + y) * data.width + x) * 4;
        if (!data.data[si + 3]) continue;
        const info = SLOTINFO[`${data.data[si]},${data.data[si + 1]},${data.data[si + 2]}`];
        let rgb;
        if (!info) rgb = [data.data[si], data.data[si + 1], data.data[si + 2]];
        else if (uvd && info.base === 'jersey' && uvd.data[si + 2] && patternTrim(pal.pattern, uvd.data[si] / 255, uvd.data[si + 1] / 255, uvd.data[si + 2] < 200)) rgb = cmap(pal, 'trim', info.tone);
        else rgb = cmap(pal, info.base, info.tone);
        const di = (y * N + x) * 4;
        out.data[di] = rgb[0]; out.data[di + 1] = rgb[1]; out.data[di + 2] = rgb[2]; out.data[di + 3] = 255;
      }
    };
    const face = P.faces[(L.face ?? player.id * 7) % P.faces.length];
    const hair = P.hair[L.hair % P.hair.length];
    const hairImg = await imageData(base + hair.file);
    paint(hairImg, 1);
    paint(await imageData(base + face.file), 0, await imageData(base + face.uv));
    const beardIdx = L.beard ?? (player.age >= 21 && (player.id * 13) % 5 < 2 ? (player.id * 3) % P.beards.length : -1);
    if (beardIdx >= 0 && P.beards[beardIdx]) paint(await imageData(base + P.beards[beardIdx].file), 0);
    paint(hairImg, 0);
    if (L.headband >= 0) {
      const acc = P.accessories.find(a => a.name === (L.accessory || 'headband'));
      if (acc) paint(await imageData(base + acc.file), 0);
    }
    c.getContext('2d').putImageData(out, 0, 0);
    return c;
  })();
  portraitCache.set(key, p);
  return p;
}

export const DIRS = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'];
export function dirFromVec(dx, dy) {
  if (Math.abs(dx) < 1e-6 && Math.abs(dy) < 1e-6) return 'S';
  const a = Math.atan2(dy, dx);                     // screen coords: +y down
  const k = ((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8;
  return DIRS[k];
}
