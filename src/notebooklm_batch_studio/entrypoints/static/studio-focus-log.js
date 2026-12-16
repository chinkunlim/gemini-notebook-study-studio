// @ts-check
/* studio-focus-log.js — focus rounds finished on the ESP32 Companion, shown in 設計與自訂 → 專注習慣
   (SPEC-044 R5). The bridge stores each round with POST /api/focus-sessions; this reads
   GET /api/focus-sessions/summary when the page loads, when the tab comes back, and after the device
   reports a finished round (studio-companion.js calls refreshFocusLog on pomo_done). */

/**
 * Display lines for a summary.
 * @param {{today: {minutes: number, rounds: number}, week: {minutes: number, rounds: number}}} s Summary
 * @returns {string[]} One or two lines
 */
function focusLogLines(s) {
  if (!s || !s.week || !s.week.rounds) return ['還沒有專注紀錄'];
  return [
    `今天 ${s.today.minutes} 分鐘 · ${s.today.rounds} 輪`,
    `近 7 天 ${s.week.minutes} 分鐘 · ${s.week.rounds} 輪`,
  ];
}

/**
 * Read the summary and show it in the 專注習慣 card; leaves the old text when the request fails.
 * @returns {Promise<void>}
 */
async function refreshFocusLog() {
  const el = document.getElementById('focusLogText');
  if (!el) return;
  try {
    const res = await fetch('/api/focus-sessions/summary');
    if (!res.ok) return;
    const lines = focusLogLines(await res.json());
    el.replaceChildren(...lines.flatMap((line, i) => (i ? [document.createElement('br'), line] : [line])));
  } catch (e) {
    console.debug('focus log not loaded', e);
  }
}

if (typeof document !== 'undefined' && typeof fetch !== 'undefined') {
  refreshFocusLog();
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshFocusLog(); });
}
