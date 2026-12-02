// @ts-check
/* studio-insights.js — 學習紀錄 cards (SPEC-031): learning insights (R21), features unused for 30 days
   that the user may move into 進階工具 (R22, R29), and data care: export CSV (R24), database check
   (R13) and permanently deleting old items in deleted/ only after confirmation (R23). */

/** Preference key listing the features the user moved into 進階工具. */
const ADVANCED_PREF = 'advanced.hidden';

/**
 * Format bytes as MB.
 * @param {number} n Bytes
 * @returns {string} e.g. "12.3 MB"
 */
function fmtMb(n) {
  return `${(n / 1e6).toFixed(1)} MB`;
}

/**
 * Load and draw the insights and usage card.
 * @returns {Promise<void>}
 */
async function loadInsightsCards() {
  const box = document.getElementById('insightsCard');
  showState(box, 'loading');
  try {
    const [ins, usage] = await Promise.all([fetchJson('/api/insights'), fetchJson('/api/usage')]);
    if (box) box.innerHTML = `<div class="card">${insightsHtml(ins)}${unusedHtml(usage)}</div>`;
  } catch (e) {
    showLoadError(box, e, 'loadInsightsCards()');
  }
  loadDataCareCard();
}

/**
 * HTML for lectures per week, second-attempt gain and streak.
 * @param {any} ins Insights payload
 * @returns {string} HTML
 */
function insightsHtml(ins) {
  const weeks = ins.weekly_reviewed_lectures || [];
  const max = Math.max(1, ...weeks.map(/** @param {any} w */ w => w.lectures));
  const bars = weeks.map(/** @param {any} w */ w => `<li><span class="ins-bar" data-style="height:${Math.round(100 * w.lectures / max)}%"></span><b class="num">${w.lectures}</b><small>${escHtml(w.week_start.slice(5))}</small></li>`).join('');
  const gain = ins.second_attempt_gain || {};
  const gainText = gain.average_points === null || gain.average_points === undefined
    ? '同一份測驗做第二次後才會顯示'
    : `${gain.average_points > 0 ? '+' : ''}${gain.average_points} 分（${gain.pairs} 份測驗）`;
  const goals = ins.goals || {}, prog = ins.progress || {};
  const pct = /** @param {number|null|undefined} v */ v => (v === null || v === undefined ? '—' : `${v}%`);
  const goalHtml = `<div class="ins-goals small">
    <span>本週目標：${weeks.length ? weeks[weeks.length - 1].lectures : 0} / ${goals.weekly_lectures ?? 5} 講（${pct(prog.weekly_lectures)}）</span>
    <span>進步目標：+${goals.gain ?? 15} 分（${pct(prog.gain)}）</span>
    <label>每週講數 <input id="goalWeekly" class="text-input" type="number" min="1" max="50" value="${goals.weekly_lectures ?? 5}"></label>
    <label>進步分數 <input id="goalGain" class="text-input" type="number" min="1" max="100" value="${goals.gain ?? 15}"></label>
    <button type="button" class="btn btn-soft btn-sm" data-on-click="saveLearningGoals()">儲存目標</button></div>`;
  return `<h2 class="h3">學習指標</h2>${goalHtml}<div class="ins-grid">
    <div><span class="field-label">每週研讀的講數（近 4 週）</span><ul class="ins-weeks">${bars}</ul></div>
    <div><span class="field-label">第二次測驗的進步</span><p class="num ins-big">${escHtml(gainText)}</p></div>
    <div><span class="field-label">連續學習</span><p class="num ins-big">${ins.streak_days} 天</p></div></div>`;
}

/**
 * HTML for features unused for 30 days, with the 收進進階工具 choice.
 * @param {any} usage Usage payload
 * @returns {string} HTML
 */
function unusedHtml(usage) {
  const hidden = hiddenFeatures();
  const toggle = `<button type="button" class="btn btn-ghost btn-sm" data-on-click="toggleAdvancedTools()">${document.documentElement.dataset.showAdvanced === 'on' ? '隱藏進階工具' : `顯示進階工具（${hidden.length}）`}</button>`;
  if (!usage.tracking_since) return `<p class="small muted">使用統計累積中（只存在這台電腦）。${hidden.length ? toggle : ''}</p>`;
  const since = usage.tracking_since.slice(0, 10);
  const unused = (usage.unused || []).filter(/** @param {any} u */ u => !hidden.includes(u.name));
  if (!unused.length) return `<p class="small muted">使用統計自 ${escHtml(since)} 起；目前沒有超過 ${usage.idle_days} 天沒用的功能。${hidden.length ? toggle : ''}</p>`;
  const rows = unused.map(/** @param {any} u */ u => `<label class="row small"><input type="checkbox" class="adv-pick" value="${escHtml(u.name)}"> ${escHtml(u.name)}（${u.idle_days} 天沒用）</label>`).join('');
  return `<h3 class="h4">這些功能 ${usage.idle_days} 天沒用過</h3><p class="small muted">要收進「進階工具」嗎？收起後隨時可以按「顯示進階工具」找回來。</p>${rows}
    <div class="row"><button type="button" class="btn btn-soft btn-sm" data-on-click="hideSelectedFeatures()">收進進階工具</button>${hidden.length ? toggle : ''}</div>`;
}

/**
 * Save the learning goals typed in the card (SPEC-032 R26).
 * @returns {Promise<void>}
 */
async function saveLearningGoals() {
  const num = /** @param {string} id */ id => Number(/** @type {HTMLInputElement} */ (document.getElementById(id)).value);
  try {
    await fetchJson('/api/insights/goals', {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ weekly_lectures: num('goalWeekly'), gain: num('goalGain') }),
    });
    showToast('已儲存學習目標', 'success', 2000);
    loadInsightsCards();
  } catch (e) {
    showToast(`儲存失敗：${e instanceof Error ? e.message : e}`, 'error');
  }
}

/**
 * Feature names the user moved into 進階工具.
 * @returns {string[]} Names
 */
function hiddenFeatures() {
  try {
    const v = JSON.parse(prefLoad(ADVANCED_PREF, '[]'));
    return Array.isArray(v) ? v.filter(n => typeof n === 'string' && /^((view|tool):)?[A-Za-z_$][\w$-]*$/.test(n)) : [];
  } catch (e) {
    return [];
  }
}

/**
 * Hide buttons of the chosen features with a constructed stylesheet (allowed by the strict CSP).
 */
function applyHiddenFeatures() {
  const sheet = new CSSStyleSheet();
  const names = document.documentElement.dataset.showAdvanced === 'on' ? [] : hiddenFeatures();
  sheet.replaceSync(names.map(hideRule).join('\n'));
  document.adoptedStyleSheets = [...document.adoptedStyleSheets.filter(s => !(/** @type {any} */ (s)).__advanced), Object.assign(sheet, { __advanced: true })];
}

/**
 * CSS rule hiding every entry point of one feature (SPEC-032 R17): a button that calls it, a tool card
 * (`tool:<id>`), or a page in the dock (`view:<page>`).
 * @param {string} name Feature name as recorded by studio-usage.js
 * @returns {string} CSS rule
 */
function hideRule(name) {
  if (name.startsWith('tool:')) return `[data-tool="${name.slice(5)}"] { display: none !important; }`;
  if (name.startsWith('view:')) return `.dock-btn[data-view="${name.slice(5)}"] { display: none !important; }`;
  return `[data-on-click^="${name}("], [data-feature="${name}"] { display: none !important; }`;
}

/** Move the ticked features into 進階工具. */
function hideSelectedFeatures() {
  const picked = [...document.querySelectorAll('.adv-pick:checked')].map(el => /** @type {HTMLInputElement} */ (el).value);
  if (!picked.length) { showToast('先勾選要收起的功能', 'warning'); return; }
  prefSave(ADVANCED_PREF, JSON.stringify([...new Set([...hiddenFeatures(), ...picked])]));
  applyHiddenFeatures();
  showToast(`已收進進階工具（${picked.length} 項）`, 'success');
  loadInsightsCards();
}

/** Show or hide the features kept in 進階工具. */
function toggleAdvancedTools() {
  const root = document.documentElement;
  root.dataset.showAdvanced = root.dataset.showAdvanced === 'on' ? 'off' : 'on';
  applyHiddenFeatures();
  loadInsightsCards();
}

/**
 * Load and draw the data care card.
 * @returns {Promise<void>}
 */
async function loadDataCareCard() {
  const box = document.getElementById('dataCareCard');
  showState(box, 'loading');
  try {
    const ret = await fetchJson('/api/data/deleted');
    const rows = (ret.expired || []).map(/** @param {any} r */ r => `<label class="row small"><input type="checkbox" class="purge-pick" value="${escHtml(r.name)}"> ${escHtml(r.name)}（${fmtMb(r.bytes)}，${r.age_days} 天前）</label>`).join('');
    const purge = rows ? `<p class="small muted">deleted/ 裡超過 ${ret.retention_days} 天的項目，共 ${fmtMb(ret.total_bytes)}。勾選後可以永久刪除（無法復原）。</p>${rows}
      <button type="button" class="btn btn-danger btn-sm" data-on-click="purgeExpiredDeleted()">永久刪除勾選的項目</button>` : `<p class="small muted">deleted/ 沒有超過 ${ret.retention_days} 天的項目。</p>`;
    const disk = Object.entries(ret.disk || {}).filter(([, n]) => n > 0)
      .map(([name, n]) => `<li><span>${escHtml(name)}/</span><b class="num">${fmtMb(n)}</b></li>`).join('');
    if (box) box.innerHTML = `<div class="card"><h2 class="h3">資料照護</h2>
      ${disk ? `<p class="small muted">資料資料夾用量</p><ul class="disk-usage">${disk}</ul>` : ''}
      <div class="row"><a class="btn btn-soft btn-sm" href="/api/study/export.zip" download>匯出學習資料（CSV）</a>
      <button type="button" class="btn btn-soft btn-sm" data-on-click="runDbCheck()">立即檢查資料庫並備份</button></div>${purge}</div>`;
  } catch (e) {
    showLoadError(box, e, 'loadDataCareCard()');
  }
}

/**
 * Run the database check now.
 * @returns {Promise<void>}
 */
async function runDbCheck() {
  try {
    const r = await fetchJson('/api/system/db-check', { method: 'POST' }, 120000);
    showToast(r.ok ? '資料庫正常，已備份' : `資料庫檢查：${r.status}（${r.detail}）`, r.ok ? 'success' : 'error', 8000);
  } catch (e) {
    showToast(`檢查失敗：${e instanceof Error ? e.message : e}`, 'error');
  }
}

/**
 * Permanently delete the ticked expired items after confirmation.
 * @returns {Promise<void>}
 */
async function purgeExpiredDeleted() {
  const names = [...document.querySelectorAll('.purge-pick:checked')].map(el => /** @type {HTMLInputElement} */ (el).value);
  if (!names.length) { showToast('先勾選要刪除的項目', 'warning'); return; }
  if (!(await askConfirm(`永久刪除 ${names.length} 個項目？刪除後無法復原。`, { okLabel: '永久刪除', danger: true }))) return;
  try {
    const r = await fetchJson('/api/data/deleted/purge', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ names, confirm: true }),
    });
    showToast(`已刪除 ${r.removed.length} 項，釋出 ${fmtMb(r.freed_bytes)}`, 'success');
  } catch (e) {
    showToast(`刪除失敗：${e instanceof Error ? e.message : e}`, 'error');
  }
  loadDataCareCard();
}

document.addEventListener('DOMContentLoaded', applyHiddenFeatures);
