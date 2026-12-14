import { createFilm } from './scene.js';

const $ = id => document.getElementById(id);
const player = $('player');
const canvas = $('film');
const controls = document.querySelector('.controls');
const chapters = [...document.querySelectorAll('[data-frame]')];
const audio = $('audio');
const seek = $('seek');
const fps = 60;
const frames = 834;
const duration = frames / fps;
const view = { yaw: 0, pitch: 0, lens: 1 };
const clamp = (x, lo, hi) => Math.max(lo, Math.min(x, hi));
const icon = (id, name) => $(id).querySelector('use').setAttribute('href', '#i-' + name);
const label = (id, text, key = '') => {
  $(id).title = text + (key ? '（' + key + '）' : '');
  $(id).setAttribute('aria-label', text);
};
let film, time = 0, playing = false, rate = 1, nextFrame = 0;
let silent = false, anchor = 0, mediaSession = 0, scrub = null;
let fadeTimer, tapTimer, gesture, lastTap, resetMotion;
let inTheater = false, failed = false, localSound;

// Ball contacts measured on the source clock (25 Hz). The pitch is 68 × 105 m.
const contacts = [
  [10,-14.56,14.56], [31,-15.58,17.67], [46,-15.46,19.74], [75,-16.33,25.18],
  [97,-15.74,29.55], [121,-16.25,34.42], [135,-17.93,38.49], [152,-19.02,43.72],
  [178.5,-17.58,52.04], [222,-9.61,64.88], [269,-5.96,80.51], [291,-4.63,88.06],
  [310,-3.29,93.59], [324.35,1.24,105], [327.8,2.28,107.61],
].map(([tick,x,y]) => [701 + (tick - 310) * fps / 25, x, 52.5-y]);
const route = contacts.map(([,x,y], i) => (i ? 'L' : 'M') + x + ' ' + y);
$('route').setAttribute('d', route.join(' '));
function drawMap(frame) {
  let i = 1;
  while (i < contacts.length - 1 && contacts[i][0] < frame) i++;
  const [start, a, b] = contacts[i-1];
  const [end, x, y] = contacts[i];
  const f = clamp((frame - start) / (end - start), 0, 1);
  const point = [a + f * (x - a), b + f * (y - b)].join(' ');
  $('trail').setAttribute('d', route.slice(0, i).join(' ') + ' L' + point);
  $('dot').setAttribute('transform', 'translate(' + point + ')');
  chapters.forEach((button, j) => {
    if (frame >= +button.dataset.frame && (!chapters[j+1] || frame < +chapters[j+1].dataset.frame)) {
      button.setAttribute('aria-current', 'true');
    } else button.removeAttribute('aria-current');
  });
}

function reveal() {
  controls.classList.remove('idle');
  clearTimeout(fadeTimer);
  if (playing && controls.classList.contains('overlay')) {
    fadeTimer = setTimeout(() => {
      if (!controls.querySelector(':focus-visible')) controls.classList.add('idle');
    }, 1850);
  }
}
function setState(state) {
  document.body.dataset.state = state;
  const end = state === 'ended';
  const action = playing ? '一時停止' : end ? 'もう一度再生' : '再生';
  for (const id of ['play','start']) {
    icon(id, playing ? 'pause' : end ? 'replay' : 'play');
    label(id, action, 'スペース');
  }
  reveal();
}
function error(reason) {
  if (failed) return;
  failed = true;
  playing = false;
  audio.pause();
  $('loading').hidden = true;
  $('error').hidden = false;
  setState('error');
  document.querySelectorAll('button:not(#retry),input').forEach(el => el.disabled = true);
  console.error('Solo Run', reason);
}
function draw() {
  if (!film || failed) return;
  const frame = Math.min(frames - 1, time * fps);
  try {
    film.draw(frame, view);
  } catch (reason) {
    error(reason);
    return;
  }
  const text = '0:' + (Math.floor(time * 10 + 1e-6) / 10).toFixed(1).padStart(4,'0');
  if ($('elapsed').textContent !== text) {
    $('elapsed').textContent = text;
    seek.setAttribute('aria-valuetext', text + ' / 0:13.9');
  }
  seek.value = time * fps;
  seek.parentElement.style.setProperty('--pos', (time / duration * 100) + '%');
  $('reset').classList.toggle('changed', Math.abs(view.yaw) + Math.abs(view.pitch) > .003);
  drawMap(frame);
}
function requestDraw() {
  if (!nextFrame) nextFrame = requestAnimationFrame(update);
}
function update() {
  nextFrame = 0;
  if (failed) return;
  if (resetMotion) {
    const f = clamp((performance.now() - resetMotion.start) / 230, 0, 1);
    view.yaw = (1-f) ** 3 * resetMotion.yaw;
    view.pitch = (1-f) ** 3 * resetMotion.pitch;
    if (f === 1) resetMotion = null;
  }
  if (playing) {
    time = readClock();
    if (time >= duration || (!silent && audio.ended)) return finish();
  }
  draw();
  if (playing || resetMotion) requestDraw();
}

// The soundtrack is the master clock, even when muted. A slow GPU may skip a
// rendered frame, but changing playback rate or seeking cannot accumulate drift.
function readClock() {
  return clamp(silent ? (performance.now() - anchor) * rate / 1000 : audio.currentTime, 0, duration);
}
function switchToSilent() {
  if (silent) return;
  silent = true;
  anchor = performance.now() - time * 1000 / rate;
  audio.pause();
  $('mute').disabled = true;
  icon('mute','mute');
  label('mute','音声を利用できません');
}
function play() {
  if (!film || failed || playing) return;
  if (time >= duration) {
    time = 0;
    resetView(true);
  }
  playing = true;
  const session = ++mediaSession;
  anchor = performance.now() - time * 1000 / rate;
  if (!silent) {
    try {
      audio.playbackRate = rate;
      audio.currentTime = time;
      audio.play().catch(() => {
        if (playing && session === mediaSession) switchToSilent();
      });
    } catch { switchToSilent(); }
  }
  setState('playing');
  requestDraw();
}
function pause() {
  if (!playing) return;
  time = readClock();
  playing = false;
  audio.pause();
  setState('paused');
  requestDraw();
}
function finish() {
  playing = false;
  audio.pause();
  time = duration;
  setState('ended');
  draw();
}
function toggle() {
  if (scrub) return;
  playing ? pause() : play();
}
function jump(t, resume = playing) {
  if (playing) pause();
  time = clamp(t, 0, duration);
  if (time >= duration) return finish();
  setState('paused');
  if (resume) play();
  requestDraw();
}
function changeRate() {
  if (playing) time = readClock();
  rate = rate === 1 ? .5 : 1;
  anchor = performance.now() - time * 1000 / rate;
  audio.playbackRate = rate;
  $('speed').textContent = rate + '×';
  $('speed').setAttribute('aria-pressed', rate !== 1);
  label('speed', rate === 1 ? 'スロー再生' : '標準速度に戻す', 'S');
}
function toggleSound() {
  if (silent) return;
  audio.muted = !audio.muted;
  icon('mute',audio.muted ? 'mute' : 'sound');
  $('mute').setAttribute('aria-pressed', audio.muted);
  label('mute',audio.muted ? '消音を解除' : '消音','M');
}
function quality() {
  const hd = canvas.width === 540;
  canvas.width = hd ? 720 : 540;
  canvas.height = hd ? 1280 : 960;
  $('quality').textContent = canvas.width + 'p';
  $('quality').setAttribute('aria-pressed', hd);
  label('quality',hd ? '540pで表示' : '720pで表示');
  requestDraw();
}

// Native range semantics are preserved for keyboard and assistive input.
seek.addEventListener('pointerdown', e => {
  scrub = { resume: playing };
  seek.setPointerCapture(e.pointerId);
  if (playing) pause();
});
seek.addEventListener('input', () => {
  if (scrub) {
    time = +seek.value / fps;
    setState('paused');
    requestDraw();
  } else jump(+seek.value / fps);
});
function endScrub() {
  if (!scrub) return;
  const { resume } = scrub;
  scrub = null;
  jump(+seek.value / fps, resume);
}
seek.addEventListener('lostpointercapture', endScrub);
seek.addEventListener('change', endScrub);

function resetView(instant = false) {
  if (instant || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    resetMotion = null;
    view.yaw = view.pitch = 0;
  } else resetMotion = { ...view, start: performance.now() };
  requestDraw();
}
canvas.addEventListener('pointerdown', e => {
  if (!film || failed || e.button !== 0 || !e.isPrimary) return;
  canvas.setPointerCapture(e.pointerId);
  resetMotion = null;
  gesture = { x:e.clientX, y:e.clientY, yaw:view.yaw, pitch:view.pitch, moved:false };
});
canvas.addEventListener('pointermove', e => {
  if (!gesture || !e.isPrimary) return;
  const dx = e.clientX - gesture.x;
  const dy = e.clientY - gesture.y;
  if (!gesture.moved && Math.hypot(dx,dy) < 5) return;
  gesture.moved = true;
  canvas.classList.add('dragging');
  const yaw = gesture.yaw + 2.3 * dx / canvas.clientWidth;
  view.yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw));
  view.pitch = clamp(gesture.pitch - 2.75 * dy / canvas.clientHeight, -.58, 1.17);
  requestDraw();
});
canvas.addEventListener('pointerup', e => {
  if (!gesture || !e.isPrimary) return;
  if (!gesture.moved) {
    const now = performance.now();
    if (lastTap && now - lastTap.time < 280 && Math.hypot(e.clientX - lastTap.x,e.clientY - lastTap.y) < 44) {
      clearTimeout(tapTimer);
      lastTap = null;
      resetView();
    } else {
      lastTap = {time:now,x:e.clientX,y:e.clientY};
      tapTimer = setTimeout(toggle, 280);
    }
  }
  gesture = null;
  canvas.classList.remove('dragging');
});
canvas.addEventListener('pointercancel', () => {
  gesture = null;
  canvas.classList.remove('dragging');
});
canvas.addEventListener('webglcontextlost', e => {
  e.preventDefault();
  error(new Error('WebGL context lost'));
});

function layout() {
  const expanded = inTheater || document.fullscreenElement === player;
  player.classList.toggle('expanded', expanded);
  const overlay = getComputedStyle(controls).position === 'absolute';
  controls.classList.toggle('overlay', overlay);
  player.classList.toggle('compact', player.clientWidth < 374);
  icon('full', expanded ? 'contract' : 'expand');
  label('full',expanded ? '全画面を終了' : '全画面','F');
  reveal();
}
async function fullscreen() {
  if (document.fullscreenElement) {
    await document.exitFullscreen();
  } else if (inTheater) inTheater = false;
  else if (player.requestFullscreen && document.fullscreenEnabled) {
    try { await player.requestFullscreen(); } catch { inTheater = true; }
  } else inTheater = true;
  layout();
}
window.addEventListener('resize', layout);
document.addEventListener('fullscreenchange', layout);
player.addEventListener('pointermove', reveal);
player.addEventListener('pointerdown', reveal);
player.addEventListener('focusin', reveal);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pause();
});
window.addEventListener('pagehide', e => {
  pause();
  if (!e.persisted) {
    film?.dispose();
    if (localSound) URL.revokeObjectURL(localSound);
  }
});
document.addEventListener('keydown', e => {
  if (!film || e.altKey || e.ctrlKey || e.metaKey || failed) return;
  if (e.key === 'Escape' && inTheater) { inTheater = false; layout(); return; }
  if (e.key === ' ' && e.target instanceof HTMLButtonElement && e.target.matches(':focus-visible')) return;
  const step = e.shiftKey ? 1/fps : 1;
  const actions = {
    ' ': toggle, k: toggle, f: fullscreen, s: changeRate, m: toggleSound, r: () => resetView(),
    arrowleft: () => jump(time - step), arrowright: () => jump(time + step),
    home: () => jump(0), end: finish,
  };
  const action = actions[e.key.toLowerCase()];
  if (!action) return;
  e.preventDefault();
  reveal();
  action();
});
$('play').onclick = $('start').onclick = toggle;
$('reset').onclick = () => resetView();
$('mute').onclick = toggleSound;
$('speed').onclick = changeRate;
$('quality').onclick = quality;
$('full').onclick = fullscreen;
$('retry').onclick = () => location.reload();
chapters.forEach(b => b.onclick = () => { resetView(true); jump(+b.dataset.frame/fps, true); });
audio.addEventListener('error', switchToSilent);
audio.addEventListener('ended', () => {
  if (playing && !silent && audio.ended) finish();
});

async function loadSound() {
  const source = window.filmURL ? window.filmURL('Mix.wav') : './Mix.wav';
  try {
    // A static server need not support byte-range requests. A local blob gives
    // the browser a seekable stream in that case, exactly like the offline film.
    if (source.startsWith('blob:')) audio.src = source;
    else {
      const res = await fetch(source);
      if (!res.ok) throw new Error('Soundtrack unavailable');
      localSound = URL.createObjectURL(new Blob([await res.arrayBuffer()], {type:'audio/wav'}));
      audio.src = localSound;
    }
  } catch { switchToSilent(); }
}

async function boot() {
  layout();
  drawMap(0);
  $('loadtext').textContent = 'スタジアムを準備中';
  const soundReady = loadSound();
  film = await createFilm(canvas, {
    quality:'live',
    onProgress:f => {
      const percent = Math.round(clamp(f,0,1) * 100) + '%';
      $('loadfill').style.width = percent;
      $('loadpercent').textContent = percent;
    },
  });
  await soundReady;
  draw();
  if (failed) return;
  document.querySelectorAll('button,input').forEach(el => el.disabled = false);
  $('mute').disabled = silent;
  $('loading').hidden = true;
  setState('ready');
}
boot().catch(error);
