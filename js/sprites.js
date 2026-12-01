// Shared art helpers: crest recolouring and 8-way facing. Player sprites live in nes3.js.
const imgCache = {}, dataCache = {};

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

export const DIRS = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE'];
export function dirFromVec(dx, dy) {
  if (Math.abs(dx) < 1e-6 && Math.abs(dy) < 1e-6) return 'S';
  const a = Math.atan2(dy, dx);                     // screen coords: +y down
  const k = ((Math.round(a / (Math.PI / 4)) % 8) + 8) % 8;
  return DIRS[k];
}
