// @ts-check
/* studio-companion.js — keeps an ESP32 Companion desk device in step with the page (SPEC-038).
   The device talks BLE to a bridge on this Mac, which serves ws://127.0.0.1:8765 (the only extra
   connect-src the CSP allows, ADR-028). The page sends its focus timer (pomo) and lecture audio state;
   the device sends back audio remote commands (play/pause, ±15 s, speed, bookmark) and focus start/pause.
   Off by default (preference "companion", ISSUE-102): only when switched on does the page connect,
   then it retries quietly with a growing delay while the bridge is not running.
   Loaded after studio-focus.js (pomo, setPomoRunning) and studio-player.js (player, setPlaying, seek). */

const COMPANION_URL = 'ws://127.0.0.1:8765';
const COMPANION_RATES = [1, 1.25, 1.5, 2];
const COMPANION_BOOKMARK_KEY = 'companion.bookmarks';
const COMPANION_BOOKMARK_MAX = 200;
const COMPANION_AUDIO_EVERY_MS = 5000;

/**
 * Message for the device when the focus timer changed in a way it should mirror.
 * @param {{running: boolean, phase: string, left: number}|null} prev State at the last check
 * @param {{running: boolean, phase: string, left: number}} cur State now
 * @returns {{pomo_cmd: number, pomo_sec: number}|null} 1 focus, 2 break, 3 paused; null when nothing changed
 */
function companionPomoMessage(prev, cur) {
  const same = prev && prev.running === cur.running && prev.phase === cur.phase;
  if (same) return null;
  const sec = Math.max(0, Math.round(cur.left));
  if (!cur.running) return prev && prev.running ? { pomo_cmd: 3, pomo_sec: sec } : null;
  return { pomo_cmd: cur.phase === 'focus' ? 1 : 2, pomo_sec: sec };
}

/**
 * Audio state for the device's remote card.
 * @param {{playing: boolean, t: number, dur: number, speed: number, track: {title: string}|null}} p The page's player state
 * @returns {{a_title: string, a_play: number, a_pos: number, a_dur: number, a_rate: string}} Compact state
 */
function companionAudioMessage(p) {
  const title = (p.track && p.track.title) || 'Audio Overview';
  return {
    a_title: title.slice(0, 40),
    a_play: p.playing ? 1 : 0,
    a_pos: Math.floor(p.t || 0),
    a_dur: Math.floor(p.dur || 0),
    a_rate: `${p.speed || 1}x`,
  };
}

/**
 * Carry out one audio remote command on the page's player.
 * @param {string} act play_pause | seek_back | seek_fwd | rate_cycle
 * @param {{player: {src: string, t: number, speed: number, playing?: boolean}, seek: (t: number) => void,
 *   setPlaying: (on: boolean) => void, setRate: (r: number) => void}} deps The player and its controls
 * @returns {boolean} True when the command did something
 */
function companionHandleAudio(act, deps) {
  const p = deps.player;
  if (!p.src) return false;
  if (act === 'play_pause') deps.setPlaying(!p.playing);
  else if (act === 'seek_back') deps.seek(Math.max(0, p.t - 15));
  else if (act === 'seek_fwd') deps.seek(p.t + 15);
  else if (act === 'rate_cycle') deps.setRate(COMPANION_RATES[(COMPANION_RATES.indexOf(p.speed) + 1) % COMPANION_RATES.length]);
  else return false;
  return true;
}

/**
 * Add a bookmark and keep only the newest entries.
 * @param {Array<object>} list Bookmarks so far, oldest first
 * @param {{lecture: number|null, title: string, t: number, at: string}} mark New bookmark
 * @returns {Array<object>} New list, at most COMPANION_BOOKMARK_MAX long
 */
function companionAddBookmark(list, mark) {
  return [...list, mark].slice(-COMPANION_BOOKMARK_MAX);
}

/**
 * Start or pause the page's focus timer when the device asks.
 * @param {string} action focus_start | focus_pause
 * @param {{running: boolean}} state Current timer
 * @param {(on: boolean) => void} setRunning The page's setPomoRunning
 * @returns {void}
 */
function companionHandleAction(action, state, setRunning) {
  if (action === 'focus_start' && !state.running) setRunning(true);
  else if (action === 'focus_pause' && state.running) setRunning(false);
}

/**
 * Save a bookmark at the current audio time and say so.
 * @returns {void}
 */
function companionBookmark() {
  if (typeof player === 'undefined' || !player.src) return;
  /** @type {Array<object>} */
  let list = [];
  try { list = JSON.parse(localStorage.getItem(COMPANION_BOOKMARK_KEY) || '[]'); } catch (e) { list = []; }
  const t = Math.floor(player.t || 0);
  const lecture = player.track ? player.track.lecture : null;
  const mark = { lecture, title: player.track ? player.track.title : '', t, at: new Date().toISOString() };
  try { localStorage.setItem(COMPANION_BOOKMARK_KEY, JSON.stringify(companionAddBookmark(list, mark))); } catch (e) { /* storage full or blocked */ }
  showToast(`已標記 ${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`, 'success', 2500);
}

/**
 * Apply one message from the device.
 * @param {{cmd?: string, act?: string, action?: string, mode?: string}} msg Parsed message
 * @param {(o: object) => void} send Sends a reply to the device
 * @returns {void}
 */
function companionOnMessage(msg, send) {
  if (msg.cmd === 'audio_ctrl' && typeof player !== 'undefined') {
    if (msg.act === 'bookmark') companionBookmark();
    else if (msg.act !== 'sync') {
      const audioEl = /** @type {HTMLAudioElement|null} */ (document.getElementById('portalAudio'));
      /**
       * Change the playback speed of the page's audio.
       * @param {number} r New rate
       * @returns {void}
       */
      const setRate = r => { player.speed = r; if (audioEl) audioEl.playbackRate = r; };
      companionHandleAudio(msg.act || '', { player, seek, setPlaying, setRate });
    }
    send(companionAudioMessage(player));
  } else if (msg.cmd === 'studio_action' && typeof pomo !== 'undefined') {
    companionHandleAction(msg.action || '', pomo, setPomoRunning);
  } else if (msg.cmd === 'pomo_done' && msg.mode === 'focus' && typeof refreshFocusLog === 'function') {
    setTimeout(refreshFocusLog, 1500); // the bridge stores the round right after forwarding this (SPEC-044 R5)
  }
}

/**
 * The course and lecture chosen on the page right now (SPEC-045).
 * @returns {{course: string|null, lecture: number|null}} Course code (null when none) and lecture (null = whole course)
 */
function companionStudyCtx() {
  const course = typeof currentStudyCourse !== 'undefined' && currentStudyCourse ? currentStudyCourse.code || null : null;
  const lecture = typeof activeStudyLectureNo !== 'undefined' && course ? activeStudyLectureNo : null;
  return { course, lecture: typeof lecture === 'number' ? lecture : null };
}

/**
 * Message telling the bridge which course and lecture to show on the device, or null when unchanged.
 * @param {{course: string|null, lecture: number|null}|null} prev What was sent last (null = nothing yet)
 * @param {{course: string|null, lecture: number|null}} cur Current course and lecture
 * @returns {{cmd: string, course: string|null, lecture: number|null}|null} Message or null
 */
function companionStudyMessage(prev, cur) {
  if (prev && prev.course === cur.course && prev.lecture === cur.lecture) return null;
  return { cmd: 'study_ctx', course: cur.course, lecture: cur.lecture };
}

/**
 * Send the timer and audio state to the device when they changed (called every second).
 * @param {{pomo: {running: boolean, phase: string, left: number}|null, audio: string, audioAt: number, study: {course: string|null, lecture: number|null}|null}} last What was sent last (updated in place)
 * @param {(o: object) => void} send Sends one message to the device
 * @returns {void}
 */
function companionMirror(last, send) {
  const study = companionStudyCtx();
  const sm = companionStudyMessage(last.study, study);
  if (sm) send(sm);
  last.study = study;
  if (typeof pomo !== 'undefined') {
    const cur = { running: pomo.running, phase: pomo.phase, left: pomo.left };
    const m = companionPomoMessage(last.pomo, cur);
    if (m) send(m);
    last.pomo = cur;
  }
  if (typeof player !== 'undefined' && player.src) {
    const a = companionAudioMessage(player);
    const key = `${a.a_title}|${a.a_play}|${a.a_rate}`;
    if (key !== last.audio || (a.a_play && Date.now() - last.audioAt >= COMPANION_AUDIO_EVERY_MS)) {
      send(a); last.audio = key; last.audioAt = Date.now();
    }
  }
}

/**
 * Mirror the timer and audio, keeping a socket to the bridge only while the Companion is switched on.
 * A refused connection always leaves an error in the browser console, so nothing connects until the
 * user turns the Companion on (ISSUE-102); while on, the socket retries with a growing delay.
 * @returns {(on: boolean) => void} Switches the connection on or off
 */
function companionStart() {
  /** @type {WebSocket|null} */
  let ws = null;
  let delay = 1500, enabled = false, retry = 0;
  const last = {
    pomo: /** @type {{running: boolean, phase: string, left: number}|null} */ (null), audio: '', audioAt: 0,
    study: /** @type {{course: string|null, lecture: number|null}|null} */ (null),
  };
  /**
   * Send one message to the device when the socket is open (dropped otherwise).
   * @param {object} o Message
   * @returns {void}
   */
  const send = o => { if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(o)); };
  /**
   * Open the socket; on close, try again after a growing delay (1.5 s up to 10 s) while still switched on.
   * @returns {void}
   */
  const connect = () => {
    if (!enabled) return;
    try { ws = new WebSocket(COMPANION_URL); } catch (e) { retry = Number(setTimeout(connect, delay)); return; }
    const sock = ws;
    sock.onopen = () => { delay = 1500; last.pomo = null; last.audio = ''; last.study = null; };
    sock.onclose = () => {
      if (ws !== sock || !enabled) return;
      ws = null; delay = Math.min(10000, Math.round(delay * 1.5)); retry = Number(setTimeout(connect, delay));
    };
    sock.onerror = () => {};
    sock.onmessage = ev => { try { companionOnMessage(JSON.parse(String(ev.data)), send); } catch (e) { /* not JSON */ } };
  };
  setInterval(() => companionMirror(last, send), 1000);
  return on => {
    enabled = on;
    clearTimeout(retry);
    if (on && !ws) { delay = 1500; connect(); }
    if (!on && ws) { const old = ws; ws = null; old.close(); }
  };
}

/** @type {(on: boolean) => void} */
let companionToggle = () => {};

/**
 * Switch the ESP32 Companion connection on or off (preference "companion", off by default).
 * @param {boolean} on True to connect to the bridge
 * @returns {void}
 */
function companionSetEnabled(on) { companionToggle(on); }

if (typeof WebSocket !== 'undefined' && typeof document !== 'undefined') companionToggle = companionStart();
