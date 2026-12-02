// @ts-check
/* studio-states.js — one look for the four list states: loading, timed out, error, empty
   (SPEC-031 R14). Every state says what happened and offers the next step (retry or an action),
   and fetchJson gives up after a timeout instead of waiting forever (ISSUE-079). */

/** Default time before a request counts as timed out. */
const STATE_TIMEOUT_MS = 20000;

/** @type {Record<string, string>} Default text per state. */
const STATE_TEXT = {
  loading: '讀取中…',
  timeout: '等太久沒有回應。網頁服務可能忙碌或已停止，請再試一次。',
  error: '讀取失敗。',
  empty: '這裡還沒有內容。',
};

/**
 * HTML for one state box.
 * @param {'loading'|'timeout'|'error'|'empty'} kind State
 * @param {string} [message] Text (defaults per state)
 * @param {{label: string, call: string}} [action] Button: label and a data-on-click call
 * @returns {string} HTML
 */
function stateHtml(kind, message, action) {
  const text = escHtml(message || STATE_TEXT[kind]);
  const role = kind === 'error' || kind === 'timeout' ? 'alert' : 'status';
  const btn = action ? `<button type="button" class="btn btn-soft btn-sm" data-on-click="${escHtml(action.call)}">${escHtml(action.label)}</button>` : '';
  return `<div class="state state-${kind}" role="${role}" aria-live="polite"><p>${text}</p>${btn}</div>`;
}

/**
 * Show a state inside an element.
 * @param {Element|null} el Container
 * @param {'loading'|'timeout'|'error'|'empty'} kind State
 * @param {string} [message] Text
 * @param {{label: string, call: string}} [action] Optional next step
 */
function showState(el, kind, message, action) {
  if (el) el.innerHTML = stateHtml(kind, message, action);
}

/**
 * Fetch JSON with a timeout; errors carry the server's detail and hint (SPEC-031 R10).
 * @param {string} url URL
 * @param {RequestInit} [init] Fetch options
 * @param {number} [timeoutMs] Give up after this long
 * @returns {Promise<any>} Parsed JSON
 */
async function fetchJson(url, init = {}, timeoutMs = STATE_TIMEOUT_MS) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(url, { ...init, signal: ctrl.signal });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = typeof data.detail === 'string' ? data.detail : res.statusText;
      const err = new Error(data.hint ? `${detail}（${data.hint}）` : detail);
      err.name = 'HttpError';
      throw err;
    }
    return data;
  } catch (e) {
    if (e instanceof Error && e.name === 'AbortError') {
      const err = new Error(STATE_TEXT.timeout);
      err.name = 'TimeoutError';
      throw err;
    }
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Show the right state for a failed load: timeout or error, with a retry button.
 * @param {Element|null} el Container
 * @param {unknown} err The error
 * @param {string} retryCall data-on-click call that loads again, e.g. "fetchCourses()"
 */
function showLoadError(el, err, retryCall) {
  const e = err instanceof Error ? err : new Error(String(err));
  const kind = e.name === 'TimeoutError' ? 'timeout' : 'error';
  showState(el, kind, kind === 'error' ? `讀取失敗：${e.message}` : undefined, { label: '再試一次', call: retryCall });
}
