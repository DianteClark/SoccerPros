// Sprite engine: loads v2 atlases, recolours slot sheets into a player's look,
// paints jersey patterns from UV maps, overlays hair at head anchors. Everything is cached.
import { KIT_COLOURS, SKIN, HAIR_COL, BOOTS } from './data.js';

const BASE = 'assets/sprites/';
let SLOTMAP = null;          // 'r,g,b' -> slot char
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
  for (const [ch, v] of Object.entries(slots.slots)) SLOTMAP[v.rgb.join(',')] = ch;
  HAIRMETA = await (await fetch(BASE + 'hair/hair.json')).json();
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

// ---------------------------------------------------------------- looks -> palettes
const shade = (c, k = 0.68) => c.map(v => Math.round(v * k));
export function lookPalette(player, team, opts = {}) {
  const kit = team.kit, L = player.look;
  const keeper = player.role === 'GK';
  const jersey = keeper ? (team.keeperKit || [250, 210, 30]) : KIT_COLOURS[kit.jersey];
  const trim = keeper ? [20, 20, 24] : KIT_COLOURS[kit.trim];
  const skin = SKIN[L.skin];
  const pal = {
    K: [20, 12, 28], E: [24, 16, 20], S: skin, J: jersey, T: trim, U: jersey,
    A: L.armband ? [250, 200, 20] : jersey, L: (L.longSleeve || keeper) ? jersey : skin, N: keeper ? [240, 240, 240] : skin,
    H: keeper ? [20, 20, 24] : KIT_COLOURS[kit.shorts], Q: L.longSock ? KIT_COLOURS[kit.sock] : skin, O: KIT_COLOURS[kit.sock],
    F: BOOTS[L.boot], C: HAIR_COL[L.hairCol], X: L.headband >= 0 ? KIT_COLOURS[L.headband] : [250, 250, 250],
  };
  for (const k of Object.keys(pal)) if (k >= 'A' && k <= 'Z' && k !== 'K' && k !== 'E') pal[k.toLowerCase()] = shade(pal[k]);
  pal.pattern = keeper ? 'plain' : kit.pattern;
  return pal;
}
const lookKey = (player, team) => `${team.id}:${player.id}:${JSON.stringify(player.look)}:${team.kit.jersey},${team.kit.trim},${team.kit.pattern}`;

function patternTrim(p, u, v) {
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
async function hairCanvas(styleIdx, colourIdx, dir, layer, rot) {
  const key = `${styleIdx}:${colourIdx}:${dir}:${layer}:${rot}`;
  if (hairCache.has(key)) return hairCache.get(key);
  const p = (async () => {
    const meta = HAIRMETA.styles[styleIdx % HAIRMETA.styles.length];
    const data = await imageData(BASE + 'hair/' + meta.file);
    const cell = HAIRMETA.cell, col = HAIRMETA.dirs.indexOf(dir), row = layer === 'front' ? 0 : 1;
    const c = document.createElement('canvas'); c.width = cell; c.height = cell;
    const g = c.getContext('2d'), out = g.createImageData(cell, cell);
    const hc = HAIR_COL[colourIdx], hs = shade(hc);
    for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) {
      const si = ((row * cell + y) * data.width + col * cell + x) * 4;
      if (!data.data[si + 3]) continue;
      const ch = SLOTMAP[`${data.data[si]},${data.data[si + 1]},${data.data[si + 2]}`];
      const rgb = ch === 'C' ? hc : ch === 'c' ? hs : [20, 12, 28];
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
      const ch = SLOTMAP[`${body.data[si]},${body.data[si + 1]},${body.data[si + 2]}`] || 'K';
      let rgb = pal[ch] || [255, 0, 255];
      if ((ch === 'J' || ch === 'j') && uv.data[si + 2] && patternTrim(pal.pattern, uv.data[si] / 255, uv.data[si + 1] / 255)) rgb = ch === 'J' ? pal.T : pal.t;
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
  }
  if (fx) g.drawImage(await fxFrame(a, dir, frame), 0, 0);
  return c;
}

export const DIRS = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'];
export function dirFromVec(dx, dy) {
  if (Math.abs(dx) < 1e-6 && Math.abs(dy) < 1e-6) return 'S';
  const a = Math.atan2(dy, dx);                     // screen coords: +y down
  const k = ((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8;
  return DIRS[k];
}
