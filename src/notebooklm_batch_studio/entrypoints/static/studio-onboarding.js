// @ts-check
/* Gemini Notebook 學習工作室 — First-run 3-step onboarding checklist on the overview page (SPEC-037 S1). */

/** @type {Record<string, any> | null} */
let _onboardingStatus = null;

/**
 * Build HTML rows for the 3 onboarding steps.
 * @param {Array<{done: boolean, title: string, desc: string, btn: string}>} steps Step definitions
 * @returns {string} HTML string
 */
function _onboardingStepsHtml(steps) {
  return `<div class="col" data-style="gap:10px;margin-top:12px">${steps.map((s, idx) => `
    <div class="row" data-style="justify-content:space-between;align-items:center;gap:12px;padding:10px 12px;border-radius:10px;border:1px solid var(--border)">
      <div class="row" data-style="align-items:center;gap:10px;min-width:0">
        <span class="badge ${s.done ? 'badge-success' : 'badge-neutral'}">${s.done ? '✓' : idx + 1}</span>
        <div>
          <div><strong>${escHtml(s.title)}</strong></div>
          <div class="small muted">${escHtml(s.desc)}</div>
        </div>
      </div>
      ${s.btn}
    </div>`).join('')}</div>`;
}

/**
 * Render the 3-step onboarding checklist card when setup is incomplete; hide when all 3 steps are done.
 * @param {Record<string, any> | null} [statusData] Latest payload from GET /api/status
 * @returns {void}
 */
function renderOnboardingCard(statusData) {
  if (statusData) _onboardingStatus = statusData;
  const card = document.getElementById('onboardingCard');
  if (!card) return;
  const st = _onboardingStatus || {};
  const authOk = Boolean(st.auth && st.auth.authenticated);
  const courses = typeof currentCoursesList !== 'undefined' && Array.isArray(currentCoursesList) ? currentCoursesList : [];
  const hasCourse = courses.length > 0;
  const hasOutput = ((st.queue_counts || {}).done || 0) > 0 || courses.some(c => (c.done_jobs || 0) > 0);
  if (authOk && hasCourse && hasOutput) {
    card.style.display = 'none';
    card.innerHTML = '';
    return;
  }
  const collapsed = typeof prefLoad === 'function' && prefLoad('onboardingCollapsed', '0') === '1';
  const doneCount = Number(authOk) + Number(hasCourse) + Number(hasOutput);
  const steps = [
    { done: authOk, title: '登入 Gemini Notebook', desc: '連結 Google 帳號以讀取額度並建立遠端筆記本（憑證僅存於本機）。',
      btn: authOk ? '' : '<button type="button" class="btn btn-soft btn-sm" data-on-click="startNotebookLogin(this)">立即登入</button>' },
    { done: hasCourse, title: '加入第一門課程', desc: '選擇放有講義 PDF 的資料夾，系統會自動建立課程與講次。',
      btn: hasCourse ? '' : '<button type="button" class="btn btn-soft btn-sm" data-on-click="openAddModal()">加入課程</button>' },
    { done: hasOutput, title: '完成第一份產出', desc: '前往批次排程啟動生成，完成後即可使用測驗、閃卡與間隔複習。',
      btn: hasOutput ? '' : `<button type="button" class="btn btn-soft btn-sm" data-on-click="go('queue')">前往批次排程</button>` },
  ];
  card.style.display = 'block';
  card.innerHTML = `<div class="row" data-style="justify-content:space-between;align-items:center;gap:12px">
      <div><div class="eyebrow">快速開始（${doneCount} / 3）</div><h2 class="h2" data-style="margin-top:2px">3 步驟啟用學習工作室</h2></div>
      <button type="button" class="btn btn-ghost btn-sm" data-on-click="toggleOnboardingCollapse()">${collapsed ? '展開引導' : '收合'}</button>
    </div>${collapsed ? '' : _onboardingStepsHtml(steps)}`;
}

/**
 * Toggle collapsed state of the onboarding checklist card and persist the preference.
 * @returns {void}
 */
function toggleOnboardingCollapse() {
  const next = typeof prefLoad === 'function' && prefLoad('onboardingCollapsed', '0') === '1' ? '0' : '1';
  if (typeof prefSave === 'function') prefSave('onboardingCollapsed', next);
  renderOnboardingCard();
}

if (typeof window !== 'undefined' && window.StudioBus) {
  window.StudioBus.on('status:updated', data => renderOnboardingCard(data));
  window.StudioBus.on('store:changed', () => renderOnboardingCard());
}
