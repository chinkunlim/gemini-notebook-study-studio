// @ts-check
/* studio-course-detail.js — one course on 批次排程: its detail panel and actions (pause, clear preferences, delete, regenerate an artifact) (split from studio-batch.js, SPEC-030 R8). */

/**
 * The course's pause / start button and its advanced tools menu.
 * @param {string} code Course code
 * @param {boolean} paused Whether the course is paused
 * @param {string} [status='active'] Lifecycle status ('active' or 'archived')
 * @returns {string} HTML
 */
function courseActionsHtml(code, paused, status = 'active') {
  const canDelete = status === 'archived';
  const archiveBtn = canDelete
    ? `<button class="btn btn-ghost" data-on-click="toggleCourseArchived(${jsAttr(code)}, false)">恢復課程（解除封存）</button>`
    : `<button class="btn btn-ghost" data-on-click="toggleCourseArchived(${jsAttr(code)}, true)">封存課程</button>`;
  const renameBtn = `<button class="btn btn-ghost" data-on-click="openCourseDisplayNameFlow(${jsAttr(code)})">修改課程名稱…</button>` +
    `<button class="btn btn-ghost" data-on-click="openRenameCourseFlow(${jsAttr(code)})">更改課程代碼…</button>`;
  const deleteBtn = canDelete
    ? `<button class="btn btn-ghost" data-on-click="deleteCourse(${jsAttr(code)})" data-style="color:var(--danger)">刪除課程</button>`
    : `<button class="btn btn-ghost" disabled title="請先封存" data-style="color:var(--muted);opacity:.6;cursor:not-allowed">刪除課程（請先封存）</button>`;
  return (paused
    ? `<span class="badge badge-warning">暫停中</span><button class="btn btn-primary btn-sm" data-on-click="setCoursePaused(${jsAttr(code)}, false)">開始生成</button>`
    : `<button class="btn btn-soft btn-sm" data-on-click="setCoursePaused(${jsAttr(code)}, true)">暫停這門課</button>`) +
    `<details class="more-menu"><summary class="btn btn-ghost btn-sm">進階工具</summary><div class="menu">
      <button class="btn btn-ghost" data-on-click="loadCourseRemoteNotebooks(${jsAttr(code)})">搜尋並連結既有筆記本…</button>
      <button class="btn btn-ghost" data-on-click="syncFromNotebookLM(${jsAttr(code)})">從 Gemini Notebook 同步網頁上做的產出</button>
      <button class="btn btn-ghost" data-on-click="openAdoptOutputsFlow(${jsAttr(code)})">從既有檔案建立產出紀錄</button>
      <button class="btn btn-ghost" data-on-click="openCourseProfileFlow(${jsAttr(code)})">變更產出模式…</button>
      <button class="btn btn-ghost" data-on-click="openTextbookSplitFlow(${jsAttr(code)})">課本切割…</button>
      <button class="btn btn-ghost" data-on-click="openRelocateHandoutsFlow(${jsAttr(code)})">把講義資料夾的課本章節移到 01 Materials…</button>
      <button class="btn btn-ghost" data-on-click="refinePrompts(${jsAttr(code)})">用本機模型潤飾 Prompt</button>
      ${archiveBtn}
      ${renameBtn}
      ${deleteBtn}</div></details>`;
}

const BATCH_ACCORDION_MQ = window.matchMedia('(max-width: 859px)');

/** Move `#courseDetailSection` back to `#batchSplit` before `#courseContainer` re-renders. */
function rescueBatchDetailCard() {
  const split = document.getElementById('batchSplit');
  const detail = document.getElementById('courseDetailSection');
  if (split && detail && detail.parentElement !== split) {
    split.appendChild(detail);
  }
}

/** Place `#courseDetailSection` in the right column on desktop, or inline under the selected course on mobile. */
function syncBatchDetailPlacement() {
  const split = document.getElementById('batchSplit');
  const detail = document.getElementById('courseDetailSection');
  if (!split || !detail) return;
  const isOpen = detail.style.display !== 'none' && Boolean(activeCourseCode);
  split.classList.toggle('has-detail', isOpen);
  if (!isOpen || !BATCH_ACCORDION_MQ.matches) {
    detail.classList.remove('is-accordion');
    rescueBatchDetailCard();
    return;
  }
  const activeBtn = document.querySelector(`#courseContainer button[data-code="${CSS.escape(activeCourseCode || '')}"]`);
  const activeRow = activeBtn ? activeBtn.closest('li') : null;
  if (activeRow) {
    detail.classList.add('is-accordion');
    activeRow.after(detail);
  } else {
    detail.classList.remove('is-accordion');
    rescueBatchDetailCard();
  }
}

BATCH_ACCORDION_MQ.addEventListener('change', () => syncBatchDetailPlacement());

/**
 * Open a course on the batch page: settings, output selection and every job grouped by lecture.
 * @param {string} code Course code
 * @param {boolean} silent True for the automatic refresh (keeps scroll, open groups and the forms)
 * @returns {Promise<void>}
 */
async function viewCourseDetail(code, silent = false) {
  activeCourseCode = code;
  const content = /** @type {HTMLElement} */ (document.getElementById('detailContent'));
  /** @type {HTMLElement} */ (document.getElementById('courseDetailSection')).style.display = 'block';
  document.querySelectorAll('#courseContainer button[data-code]').forEach(b => b.classList.toggle('on', /** @type {HTMLElement} */ (b).dataset.code === code));
  syncBatchDetailPlacement();
  if (!silent) {
    content.innerHTML = '<p class="loading-line">載入中…</p>';
    loadCourseOptions(code);
    loadArtifactSelection(code);
    if (typeof loadCourseSources === 'function') loadCourseSources(code);
    if (typeof loadCourseRemoteArtifacts === 'function') loadCourseRemoteArtifacts(code);
  }
  try {
    const res = await fetch(`/api/courses/${code}`);
    const data = await res.json();
    /** @type {HTMLElement} */ (document.getElementById('detailTitle')).textContent = `${data.name || code}（${code}）`;
    // Keep the groups the user opened or closed when the page refreshes itself.
    const openState = new Map([...content.querySelectorAll('details.job-group')].map(d => [d.querySelector('summary span')?.textContent || '', /** @type {HTMLDetailsElement} */ (d).open]));
    content.innerHTML = renderStatusBar(data.jobs || [], data.paused, code) + jobGroupsHtml(data, code);
    if (silent) {
      content.querySelectorAll('details.job-group').forEach(d => {
        const key = d.querySelector('summary span')?.textContent || '';
        if (openState.has(key)) /** @type {HTMLDetailsElement} */ (d).open = Boolean(openState.get(key));
      });
      if (typeof loadCourseSources === 'function') loadCourseSources(code);
      if (typeof loadCourseRemoteArtifacts === 'function') loadCourseRemoteArtifacts(code);
    }
    /** @type {HTMLElement} */ (document.getElementById('detailCourseActions')).innerHTML = courseActionsHtml(code, data.paused, data.status);
    renderActiveJobs(data.jobs || [], code);
  } catch (e) {
    content.innerHTML = `<p data-style="color:var(--danger)">載入失敗：${escHtml(e instanceof Error ? e.message : String(e))}</p>`;
  }
}

/**
 * Pause or start one course.
 * @param {string} code Course code
 * @param {boolean} paused True to pause
 * @returns {Promise<void>}
 */
async function setCoursePaused(code, paused) {
  try {
    const res = await fetch(`/api/courses/${code}/${paused ? 'pause' : 'start'}`, { method: 'POST' });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    await viewCourseDetail(code, true);
    await fetchCourses();
  } catch (e) {
    showToast('操作失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Forget every browser/server UI preference scoped to a deleted course (ISSUE-034).
 * @param {string} code Deleted course code
 */
function clearCoursePreferences(code) {
  if (typeof forget !== 'function') return;
  forget('place:' + code);
  forget('examNotice:' + code);
  const prefix = `audio:${code}:`;
  if (typeof mem === 'object' && mem) {
    Object.keys(mem).filter(k => k.startsWith(prefix)).forEach(k => forget(k));
  }
  try {
    Object.keys(localStorage)
      .filter(k => k.startsWith('v05.' + prefix))
      .forEach(k => forget(k.slice(4)));
  } catch (e) { /* cache unavailable */ }
  if (prefLoad('course', '') === code || (currentStudyCourse && currentStudyCourse.code === code)) {
    forget('course');
    currentStudyCourse = null;
  }
}

/**
 * Delete a course's local records after confirmation (files move to DATA_DIR/deleted/).
 * @param {string} code Course code
 * @returns {Promise<void>}
 */
async function deleteCourse(code) {
  if (!(await askConfirm(`刪除已封存課程 ${code}？\n\n• 只從本程式移除資料庫紀錄（含學習紀錄）\n• study/ 內的所有檔案、個人隨筆與 Gemini Notebook 不會動`, { okLabel: '刪除', danger: true }))) return;
  try {
    const res = await fetch(`/api/courses/${code}`, { method: 'DELETE' });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    clearCoursePreferences(code);
    showToast(`已刪除 ${code}（${data.removed_jobs} 項工作）` + (data.moved_to ? `\n產出已移到：${data.moved_to}` : ''), 'success', 7000);
    closeDetail();
    activeCourseCode = null;
    if (window.StudioStore) window.StudioStore.patch({ activeCourseCode: null });
    await fetchStatus();
    await fetchCourses();
    await initStudyPortal();
  } catch (e) {
    showToast('刪除失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Generate a new version of one output (the old one is kept).
 * @param {string} code Course code
 * @param {number|null} lectureNo Lecture number (null = whole course)
 * @param {string} artifactType Artifact type
 * @param {{label: string, nextVersion: number}} opts Display label and next version number
 * @returns {Promise<void>} Resolves when queued
 */
async function regenerateArtifact(code, lectureNo, artifactType, opts) {
  const { label, nextVersion } = opts;
  const scope = lectureNo === null ? '全課程' : `L${pad2(lectureNo)}`;
  if (!(await askConfirm(`重新生成 ${scope}「${label}」為 v${nextVersion}？\n舊版本會保留，這會使用 Gemini Notebook 額度。`, { okLabel: '重新生成' }))) return;
  try {
    const res = await fetch(`/api/courses/${code}/jobs/regenerate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ artifact_type: artifactType, lecture_no: lectureNo }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    await fetchCourses();
    await viewCourseDetail(code, true);
  } catch (e) {
    showToast('重新生成失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Fetch remote Gemini Notebooks ranked by similarity to the course and let the user pick one to link.
 * @param {string} code Course code
 * @returns {Promise<void>} Resolves when user picks or cancels
 */
async function loadCourseRemoteNotebooks(code) {
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(code)}/remote-notebooks`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    const list = /** @type {Array<{id: string, title: string, matched?: boolean, sources_count?: number}>} */ (data.notebooks || []);
    if (list.length === 0) {
      showToast('Gemini Notebook 帳號內目前沒有遠端筆記本，啟動時會自動新建。', 'info');
      return;
    }
    const choices = list.map(nb => ({
      value: nb.id,
      label: `${nb.matched ? '★ 相近｜' : ''}${nb.title || nb.id}${nb.sources_count !== undefined ? ` (${nb.sources_count} 來源)` : ''}`,
    }));
    const pickedId = await askPick('選擇要連結的既有 Gemini Notebook（取消則不變更，啟動時會自動新建）：', choices, { okLabel: '連結這本' });
    if (!pickedId) return;
    const sync = await askConfirm('是否同時將這本筆記本裡已生成的遠端產出同步下載回本機？', { okLabel: '連結並同步' });
    await linkCourseRemoteNotebook(code, pickedId, sync);
  } catch (e) {
    showToast('查詢遠端筆記本失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Link an existing remote notebook ID to a course and optionally sync its artifacts.
 * @param {string} code Course code
 * @param {string} notebookId Target remote notebook ID
 * @param {boolean} syncArtifacts Whether to also sync remote artifacts
 * @returns {Promise<void>} Resolves after updating course detail
 */
async function linkCourseRemoteNotebook(code, notebookId, syncArtifacts = false) {
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(code)}/link-notebook`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ notebook_id: notebookId, sync_artifacts: syncArtifacts }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    const synced = data.sync && typeof data.sync.synced_count === 'number' ? `，已同步 ${data.sync.synced_count} 件產出` : '';
    showToast(`已連結筆記本 ${notebookId}${synced}`, 'success');
    await fetchCourses();
    await viewCourseDetail(code, true);
    await initStudyPortal();
  } catch (e) {
    showToast('連結筆記本失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}
