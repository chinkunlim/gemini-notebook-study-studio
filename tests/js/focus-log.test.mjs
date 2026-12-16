// SPEC-044: the 專注習慣 card shows focus rounds stored from the ESP32 Companion.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript } from './load.mjs';

const load = () => loadScript('entrypoints/static/studio-focus-log.js');

test('S7 summary lines for today and the last 7 days', () => {
  const ctx = load();
  const lines = ctx.focusLogLines({ today: { minutes: 75, rounds: 2 }, week: { minutes: 105, rounds: 3 }, days: [] });
  assert.deepEqual([...lines], ['今天 75 分鐘 · 2 輪', '近 7 天 105 分鐘 · 3 輪']);
  const empty = ctx.focusLogLines({ today: { minutes: 0, rounds: 0 }, week: { minutes: 0, rounds: 0 }, days: [] });
  assert.deepEqual([...empty], ['還沒有專注紀錄']);
});
