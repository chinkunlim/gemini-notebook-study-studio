// @ts-check
/* studio-usage.js — counts which page actions and views are used, only on this computer (SPEC-031 R22).
   Names and counts only (the data-on-* function name, or "view:<page>"), batched and sent to
   POST /api/usage every minute, when the page is hidden, and when the tab closes. Nothing is sent anywhere else. */

/** @type {Record<string, number>} Counts not yet reported. */
const usagePending = {};

/**
 * Count one use of a page action or view.
 * @param {string} name Function name or "view:<page>"
 */
function recordUsage(name) {
  if (!name || name === 'recordUsage') return;
  usagePending[name] = (usagePending[name] || 0) + 1;
}

/**
 * Send the pending counts (keepalive, so it also works while the page closes).
 */
function flushUsage() {
  const counts = { ...usagePending };
  if (!Object.keys(counts).length) return;
  Object.keys(usagePending).forEach(k => delete usagePending[k]);
  fetch('/api/usage', {
    method: 'POST', keepalive: true, headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ counts }),
  }).catch(() => Object.entries(counts).forEach(([k, n]) => { usagePending[k] = (usagePending[k] || 0) + n; }));
}

/**
 * Count dock page switches as views.
 * @param {MouseEvent} ev Click event
 */
function countViewClick(ev) {
  const el = ev.target instanceof Element ? ev.target : null;
  const view = el && el.closest('.dock-btn[data-view]');
  if (view) recordUsage(`view:${view.getAttribute('data-view')}`);
  const tool = el && el.closest('[data-tool]');
  if (tool) recordUsage(`tool:${tool.getAttribute('data-tool')}`); // tool cards count too (SPEC-032 R17)
}

document.addEventListener('click', countViewClick, true);
setInterval(flushUsage, 60000);
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') flushUsage(); });
window.addEventListener('pagehide', flushUsage); // closing the tab or the app window (SPEC-036 R10)
