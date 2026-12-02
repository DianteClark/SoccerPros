// Keep the screen awake while a match is on.
// 1) Screen Wake Lock API where the browser has it (re-acquired whenever the page becomes visible again).
// 2) Fallback for browsers without it (older iOS Safari): a tiny silent, muted, looping inline video,
//    which the OS treats as media playback and so does not dim the screen.
let want = false, lock = null, video = null;

async function grab() {
  if (!want) return;
  try {
    if ('wakeLock' in navigator && !lock) {
      lock = await navigator.wakeLock.request('screen');
      lock.addEventListener('release', () => { lock = null; if (want && document.visibilityState === 'visible') grab(); });
    }
  } catch (e) { lock = null; }
  if (!lock) startVideo();
}

function startVideo() {
  if (!video) {
    video = document.createElement('video');
    video.setAttribute('playsinline', ''); video.setAttribute('webkit-playsinline', '');
    video.muted = true; video.loop = true; video.preload = 'auto';
    video.style.cssText = 'position:fixed;left:0;top:0;width:2px;height:2px;opacity:0.01;pointer-events:none;z-index:-1';
    for (const [src, type] of [['assets/ui/awake.mp4', 'video/mp4'], ['assets/ui/awake.webm', 'video/webm']]) {
      const s = document.createElement('source'); s.src = src; s.type = type; video.append(s);
    }
    document.body.append(video);
  }
  const p = video.play(); if (p && p.catch) p.catch(() => {});
}

function onVisible() { if (document.visibilityState === 'visible' && want) grab(); }
document.addEventListener('visibilitychange', onVisible);
// a fresh tap is a valid gesture for video playback / wake lock on strict browsers
for (const ev of ['touchend', 'click']) document.addEventListener(ev, () => { if (want && !lock) grab(); }, { passive: true });

export function keepAwake(on) {
  want = !!on;
  if (want) grab();
  else {
    if (lock) { lock.release().catch(() => {}); lock = null; }
    if (video) video.pause();
  }
}
