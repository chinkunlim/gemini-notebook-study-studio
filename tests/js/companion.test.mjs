// SPEC-038: ESP32 Companion sync — focus messages, audio state, device commands and bookmarks.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript } from './load.mjs';

const load = () => loadScript('entrypoints/static/studio-companion.js');

test('S2 focus start, break, pause and no change', () => {
  const ctx = load();
  const idle = { running: false, phase: 'focus', left: 1500 };
  const focus = { running: true, phase: 'focus', left: 1499 };
  const brk = { running: true, phase: 'short', left: 300 };
  assert.deepEqual({ ...ctx.companionPomoMessage(idle, focus) }, { pomo_cmd: 1, pomo_sec: 1499 });
  assert.deepEqual({ ...ctx.companionPomoMessage(focus, brk) }, { pomo_cmd: 2, pomo_sec: 300 });
  assert.deepEqual({ ...ctx.companionPomoMessage(brk, { ...brk, running: false }) }, { pomo_cmd: 3, pomo_sec: 300 });
  assert.equal(ctx.companionPomoMessage(focus, { ...focus, left: 1490 }), null);
});

test('S3 audio state has a short title, integer times and rate', () => {
  const ctx = load();
  const msg = ctx.companionAudioMessage(
    { playing: true, t: 724.6, dur: 1835.2, speed: 1.25, track: { title: 'L03 ' + 'x'.repeat(60), lecture: 3 } },
  );
  assert.equal(msg.a_title.length, 40);
  assert.equal(msg.a_play, 1);
  assert.equal(msg.a_pos, 724);
  assert.equal(msg.a_dur, 1835);
  assert.equal(msg.a_rate, '1.25x');
});

test('S4 seek_back never goes below zero', () => {
  const ctx = load();
  const calls = [];
  const deps = { player: { src: 'a.mp3', t: 9, speed: 1 }, seek: t => calls.push(t), setPlaying: () => {}, setRate: () => {} };
  ctx.companionHandleAudio('seek_back', deps);
  deps.player.t = 100;
  ctx.companionHandleAudio('seek_back', deps);
  ctx.companionHandleAudio('seek_fwd', deps);
  assert.deepEqual(calls, [0, 85, 115]);
});

test('S4 commands do nothing when no audio is loaded', () => {
  const ctx = load();
  let touched = false;
  const deps = { player: { src: '', t: 0, speed: 1 }, seek: () => { touched = true; }, setPlaying: () => { touched = true; }, setRate: () => {} };
  ctx.companionHandleAudio('play_pause', deps);
  ctx.companionHandleAudio('seek_fwd', deps);
  assert.equal(touched, false);
});

test('S5 bookmark keeps at most 200 entries, newest last', () => {
  const ctx = load();
  const many = Array.from({ length: 200 }, (_, i) => ({ t: i }));
  const out = ctx.companionAddBookmark(many, { lecture: 3, title: 'L03', t: 724, at: '2026-12-13T09:00:00' });
  assert.equal(out.length, 200);
  assert.equal(out[0].t, 1);
  assert.deepEqual({ ...out[199] }, { lecture: 3, title: 'L03', t: 724, at: '2026-12-13T09:00:00' });
});

test('S6 focus_start starts the page timer only when it is stopped', () => {
  const ctx = load();
  const runs = [];
  ctx.companionHandleAction('focus_start', { running: false }, on => runs.push(on));
  ctx.companionHandleAction('focus_start', { running: true }, on => runs.push(on));
  ctx.companionHandleAction('focus_pause', { running: true }, on => runs.push(on));
  assert.deepEqual(runs, [true, false]);
});

/** Fake WebSocket that records every connection attempt (ISSUE-102). */
function fakeSockets() {
  const made = [];
  class FakeWS {
    constructor(url) { this.url = url; this.readyState = 0; this.closed = false; made.push(this); }
    close() { this.closed = true; if (this.onclose) this.onclose(); }
  }
  FakeWS.OPEN = 1;
  return { made, FakeWS };
}

test('S7 no connection to the Bridge until the Companion is switched on, and none after it is switched off', () => {
  const { made, FakeWS } = fakeSockets();
  const timers = [];
  const ctx = loadScript('entrypoints/static/studio-companion.js', {
    WebSocket: FakeWS, document: {}, setInterval: () => 0,
    setTimeout: (fn) => { timers.push(fn); return timers.length; }, clearTimeout: () => {},
  });
  assert.equal(made.length, 0, 'loading the page must not open a socket');
  ctx.companionSetEnabled(true);
  assert.equal(made.length, 1);
  assert.equal(made[0].url, 'ws://127.0.0.1:8765');
  ctx.companionSetEnabled(false);
  assert.equal(made[0].closed, true);
  timers.forEach(fn => fn());
  assert.equal(made.length, 1, 'no retry after switching off');
});
