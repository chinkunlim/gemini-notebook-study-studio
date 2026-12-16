// SPEC-045: the ESP32 Companion follows the course and lecture chosen on the page.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript } from './load.mjs';

const load = (globals = {}) => loadScript('entrypoints/static/studio-companion.js', globals);

test('S1 a new course or lecture is sent once; no change sends nothing', () => {
  const ctx = load();
  const msg = ctx.companionStudyMessage({ course: null, lecture: null }, { course: 'C1', lecture: 3 });
  assert.deepEqual({ ...msg }, { cmd: 'study_ctx', course: 'C1', lecture: 3 });
  assert.equal(ctx.companionStudyMessage({ course: 'C1', lecture: 3 }, { course: 'C1', lecture: 3 }), null);
});

test('S2 back to the whole course sends lecture null; no course sends course null', () => {
  const ctx = load();
  const back = ctx.companionStudyMessage({ course: 'C1', lecture: 3 }, { course: 'C1', lecture: null });
  assert.deepEqual({ ...back }, { cmd: 'study_ctx', course: 'C1', lecture: null });
  ctx.run('currentStudyCourse = null; activeStudyLectureNo = null;');
  assert.deepEqual({ ...ctx.companionStudyCtx() }, { course: null, lecture: null });
  ctx.run("currentStudyCourse = { code: 'C1' }; activeStudyLectureNo = 3;");
  assert.deepEqual({ ...ctx.companionStudyCtx() }, { course: 'C1', lecture: 3 });
});

test('S3 the course and lecture are sent again after the socket reconnects', () => {
  const made = [];
  class FakeWS {
    constructor(url) { this.url = url; this.readyState = 0; this.sent = []; made.push(this); }
    send(s) { this.sent.push(JSON.parse(s)); }
    close() { if (this.onclose) this.onclose(); }
  }
  FakeWS.OPEN = 1;
  const ticks = [];
  const timers = [];
  const ctx = load({
    WebSocket: FakeWS, document: {}, setInterval: fn => { ticks.push(fn); return 0; },
    setTimeout: fn => { timers.push(fn); return timers.length; }, clearTimeout: () => {},
  });
  ctx.run("var currentStudyCourse = { code: 'C1' }; var activeStudyLectureNo = 3;");
  const studyMsgs = ws => ws.sent.filter(m => m.cmd === 'study_ctx');
  ctx.companionSetEnabled(true);
  made[0].readyState = 1; made[0].onopen();
  ticks.forEach(fn => fn()); ticks.forEach(fn => fn());
  assert.deepEqual(studyMsgs(made[0]), [{ cmd: 'study_ctx', course: 'C1', lecture: 3 }]);
  made[0].readyState = 3; made[0].onclose();
  timers.forEach(fn => fn());
  made[1].readyState = 1; made[1].onopen();
  ticks.forEach(fn => fn());
  assert.deepEqual(studyMsgs(made[1]), [{ cmd: 'study_ctx', course: 'C1', lecture: 3 }]);
});
