// @ts-check
/**
 * Phase 1 & 2 modular Markdown note generation UI controller (Refs: ADR-012).
   Moved out to keep files small (SPEC-030 R8): studio-notes-library.js (reading and pushing generated notes). */

/** @type {Array<Record<string, any>>} */
let _ngPromptsCache = [];
/** @type {Array<Record<string, any>>} */
let _ngCoursesCache = [];
/** @type {Record<string, any> | null} */
let _ngActiveCourseDetail = null;

/**
 * Load standalone modular prompt template metadata and registered courses.
 * @returns {Promise<void>}
 */
async function initNoteGenPanel() {
  try {
    const res = await fetch('/api/notes/prompts');
    const data = await res.json();
    _ngPromptsCache = data.prompts || [];
    const sel = document.getElementById('ngPromptStep');
    if (sel && _ngPromptsCache.length) {
      sel.innerHTML = _ngPromptsCache
        .map((p) => `<option value="${escHtml(p.step_id)}">${escHtml(p.step_id)} — ${escHtml(p.title)}</option>`)
        .join('');
      const loadEditor = /** @type {any} */ (window).loadPromptEditorForSelectedStep;
      if (typeof loadEditor === 'function') await loadEditor();
      else await previewNotePrompt();
    }
  } catch (err) {
    console.error('Failed to load note prompt specs:', err);
  }
  await loadNoteGenCourses();
  await refreshGeminiAuthStatus();
}

/**
 * Refresh the Gemini Web authentication badge state (`#ngGeminiAuthBadge`).
 * @param {boolean} [liveCheck=false] Perform a live probe against gemini.google.com.
 * @returns {Promise<void>}
 */
async function refreshGeminiAuthStatus(liveCheck = false) {
  const badge = document.getElementById('ngGeminiAuthBadge');
  if (!badge) return;
  try {
    const res = await fetch(`/api/notes/gemini/auth-status?live_check=${liveCheck ? 'true' : 'false'}`);
    const data = await res.json();
    badge.textContent = data.logged_in
      ? `Gemini 網頁版：已登入 (${data.cookie_count || 0} cookies)`
      : 'Gemini 網頁版：未登入';
    const days = /** @type {HTMLInputElement | null} */ (document.getElementById('ngRetentionDays'));
    if (days && Number.isInteger(data.retention_days) && document.activeElement !== days) days.value = String(data.retention_days);
  } catch (err) {
    console.error('Failed to check Gemini Web auth status:', err);
    badge.textContent = 'Gemini 網頁版：狀態未知';
  }
}

/**
 * Open a real Google Chrome window to sign in to Gemini Web (`gemini_web` backend).
 * @returns {Promise<void>}
 */
async function startGeminiWebLogin() {
  const banner = document.getElementById('ngStatusBanner');
  if (banner) banner.textContent = '已啟動真實 Chrome 登入視窗，請在跳出的視窗完成 Google 登入…';
  try {
    const res = await fetch('/api/notes/gemini/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ timeout_seconds: 300 }),
    });
    const data = await res.json();
    if (banner) banner.textContent = data.message || (data.logged_in ? 'Gemini 登入成功。' : '未完成登入。');
    await refreshGeminiAuthStatus(false);
  } catch (err) {
    if (banner) banner.textContent = `啟動登入視窗失敗：${(/** @type {Error} */ (err)).message}`;
  }
}

/**
 * Clear persisted local Gemini Web Chrome session credentials.
 * @returns {Promise<void>}
 */
async function logoutGeminiWeb() {
  const banner = document.getElementById('ngStatusBanner');
  try {
    const res = await fetch('/api/notes/gemini/logout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: true }),
    });
    const data = await res.json();
    if (banner) banner.textContent = data.message || '已更新 Gemini 會話狀態。';
    await refreshGeminiAuthStatus(false);
  } catch (err) {
    if (banner) banner.textContent = `登出失敗：${(/** @type {Error} */ (err)).message}`;
  }
}

/**
 * Fetch registered courses into `#ngCourseSelect` for one-click auto-fill.
 * @returns {Promise<void>}
 */
async function loadNoteGenCourses() {
  const sel = document.getElementById('ngCourseSelect');
  if (!sel) return;
  try {
    const res = await fetch('/api/courses');
    const data = await res.json();
    _ngCoursesCache = data.courses || data || [];
    const opts = ['<option value="">（手動填寫或暫存 scratch）</option>'].concat(
      _ngCoursesCache.map((c) => `<option value="${escHtml(c.code)}">${escHtml(c.code)} — ${escHtml(c.name)}</option>`),
    );
    sel.innerHTML = opts.join('');
  } catch (err) {
    console.error('Failed to load courses for note generation:', err);
  }
}

/**
 * Fill the chapter PDF picker with the course's lecture PDFs (paths are chosen, never typed).
 * @param {Array<Record<string, any>>} lectures Course detail lectures
 * @param {string} sourceDir Course folder
 */
function _fillNotePdfOptions(lectures, sourceDir) {
  const sel = document.getElementById('ngPdfPath');
  if (!sel) return;
  const opts = sourceDir
    ? lectures.map((l) => {
        const rel = l.relative_path || l.filename;
        return `<option value="${escHtml(`${sourceDir}/${rel}`)}">${String(l.no).padStart(2, '0')} — ${escHtml(rel)}</option>`;
      })
    : [];
  sel.innerHTML = ['<option value="">（不指定 PDF）</option>'].concat(opts).join('');
}

/**
 * Auto-fill course fields and populate lecture selector when a course is chosen.
 * @returns {Promise<void>}
 */
async function onNoteGenCourseSelect() {
  const code = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngCourseSelect')))?.value || '';
  const lecSel = document.getElementById('ngLectureSelect');
  if (!code) {
    _ngActiveCourseDetail = null;
    if (lecSel) lecSel.innerHTML = '<option value="">（手動填寫章節）</option>';
    _fillNotePdfOptions([], '');
    return;
  }
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(code)}`);
    const detail = await res.json();
    _ngActiveCourseDetail = detail;
    const keyEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'));
    const nameEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseName'));
    const nbEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngNotebookId'));
    if (keyEl) keyEl.value = detail.code || code;
    if (nameEl) nameEl.value = detail.name || code;
    if (nbEl) nbEl.value = detail.notebook_id || '';
    const lectures = detail.lectures || [];
    if (lecSel) {
      lecSel.innerHTML = ['<option value="">（手動填寫章節）</option>']
        .concat(
          lectures.map(
            (/** @type {Record<string, any>} */ l) => `<option value="${escHtml(l.no)}">${String(l.no).padStart(2, '0')} — ${escHtml(l.topic || l.filename)}</option>`,
          ),
        )
        .join('');
    }
    _fillNotePdfOptions(lectures, detail.source_dir || '');
    await previewNotePrompt();
    await loadGeneratedChaptersList();
  } catch (err) {
    console.error('Failed to load course detail:', err);
  }
}

/**
 * Auto-fill chapter ID, title, PDF path, and source_id when a lecture is chosen.
 * @returns {Promise<void>}
 */
async function onNoteGenLectureSelect() {
  const lecNo = Number((/** @type {HTMLSelectElement | null} */ (document.getElementById('ngLectureSelect')))?.value || 0);
  if (!lecNo || !_ngActiveCourseDetail) return;
  // Course detail lectures use `no` (not `lecture_no`). Refs: ISSUE-056
  const lec = (_ngActiveCourseDetail.lectures || []).find((/** @type {Record<string, any>} */ l) => l.no === lecNo);
  if (!lec) return;
  const chId = `ch${String(lec.no).padStart(2, '0')}`;
  const stem = String(lec.filename || '').replace(/\.pdf$/i, '');
  const chEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId'));
  const titleEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterTitle'));
  const pdfEl = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPdfPath'));
  const srcEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngSourceIds'));
  if (chEl) chEl.value = chId;
  if (titleEl) titleEl.value = lec.topic || stem;
  if (pdfEl && _ngActiveCourseDetail.source_dir) {
    const rel = lec.relative_path || lec.filename;
    pdfEl.value = `${_ngActiveCourseDetail.source_dir}/${rel}`;
  }
  if (srcEl) srcEl.value = lec.source_id || '';
  await previewNotePrompt();
  await loadStitchedNoteContent();
}

/**
 * Render the selected `.md` prompt template with the current course and chapter fields.
 * @returns {Promise<void>}
 */
async function previewNotePrompt() {
  const stepId = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep')))?.value || '01_mindmap';
  const courseName = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseName')))?.value.trim() || '測試課程';
  const chapterId = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId')))?.value.trim() || 'ch01';
  const chapterTitle = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterTitle')))?.value.trim() || '';
  const meta = _ngPromptsCache.find((p) => p.step_id === stepId);
  const pathEl = document.getElementById('ngPromptPath');
  if (pathEl && meta) pathEl.textContent = `範本檔案：${meta.path}`;
  try {
    const res = await fetch('/api/notes/prompts/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        step_id: stepId,
        course_name: courseName,
        chapter_id: chapterId,
        chapter_title: chapterTitle,
      }),
    });
    const data = await res.json();
    const box = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview'));
    if (box) box.value = data.prompt || data.detail || '';
  } catch (err) {
    console.error('Failed to preview prompt:', err);
  }
}

/**
 * Copy the rendered prompt text to the clipboard for manual browser testing.
 * @returns {Promise<void>}
 */
async function copyNotePrompt() {
  const box = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview'));
  if (!box || !box.value) return;
  await navigator.clipboard.writeText(box.value);
  const banner = document.getElementById('ngStatusBanner');
  if (banner) banner.textContent = '已複製完整提示詞到剪貼簿，可直接貼入 Gemini 手動測試。';
}

/**
 * Trigger Phase 1 modular note generation and stitching for the specified chapter.
 * @returns {Promise<void>}
 */
async function startNoteChapterGeneration() {
  const courseKey = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey')))?.value.trim();
  const courseName = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseName')))?.value.trim() || courseKey;
  const chapterId = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId')))?.value.trim() || 'ch01';
  if (!courseKey) {
    showToast('請先填寫課程代碼。', 'error');
    return;
  }
  const srcRaw = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngSourceIds')))?.value.trim() || '';
  const payload = {
    course_key: courseKey,
    course_name: courseName,
    chapter_id: chapterId,
    chapter_title: (/** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterTitle')))?.value.trim() || '',
    pdf_path: (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPdfPath')))?.value.trim() || '',
    backend: (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngBackend')))?.value || 'gemini_web',
    model: (/** @type {HTMLInputElement | null} */ (document.getElementById('ngModel')))?.value.trim() || 'Hydrogen',
    notebook_id: (/** @type {HTMLInputElement | null} */ (document.getElementById('ngNotebookId')))?.value.trim() || '',
    source_ids: srcRaw ? srcRaw.split(',').map((s) => s.trim()).filter(Boolean) : [],
  };
  const banner = document.getElementById('ngStatusBanner');
  if (banner) banner.textContent = `正在以 ${payload.backend} 生成 ${chapterId}...`;
  try {
    const res = await fetch('/api/notes/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '生成失敗');
    if (banner) banner.textContent = `狀態：${data.status}（${data.stitched_path || ''}）`;
    await loadGeneratedChaptersList();
    await loadStitchedNoteContent();
  } catch (err) {
    if (banner) banner.textContent = `錯誤：${(/** @type {Error} */ (err)).message}`;
  }
}

/**
 * Request a clean pause for the active course note generation pipeline.
 * @returns {Promise<void>}
 */
async function pauseNoteGeneration() {
  const courseKey = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey')))?.value.trim();
  if (!courseKey) return;
  await fetch(`/api/notes/pause/${encodeURIComponent(courseKey)}`, { method: 'POST' });
  await refreshNoteGenStatus();
}

/**
 * Clear the pause request so note generation for the active course can continue (SPEC-019).
 * @returns {Promise<void>}
 */
async function resumeNoteGeneration() {
  const courseKey = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey')))?.value.trim();
  if (!courseKey) return;
  await fetch(`/api/notes/resume/${encodeURIComponent(courseKey)}`, { method: 'POST' });
  await refreshNoteGenStatus();
}

/**
 * Save how many days the local Gemini Web sign-in is kept (0 = follow Google's expiry; SPEC-019).
 * @returns {Promise<void>}
 */
async function saveGeminiRetention() {
  const input = /** @type {HTMLInputElement | null} */ (document.getElementById('ngRetentionDays'));
  const banner = document.getElementById('ngStatusBanner');
  const days = Number(input?.value);
  if (!Number.isInteger(days) || days < 0 || days > 3650) {
    if (banner) banner.textContent = '保留天數需為 0–3650 的整數（0 = 跟隨 Google 到期日）';
    return;
  }
  try {
    const res = await fetch('/api/notes/gemini/retention', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ retention_days: days, confirm: true }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    if (banner) banner.textContent = `已儲存：Gemini 憑證保留 ${days} 天`;
    await refreshGeminiAuthStatus(false);
  } catch (err) {
    if (banner) banner.textContent = `儲存保留天數失敗：${(/** @type {Error} */ (err)).message}`;
  }
}

/**
 * Fetch and display the current course note generation status and pause flag.
 * @returns {Promise<void>}
 */
async function refreshNoteGenStatus() {
  const courseKey = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey')))?.value.trim();
  if (!courseKey) return;
  const res = await fetch(`/api/notes/status/${encodeURIComponent(courseKey)}`);
  const data = await res.json();
  const banner = document.getElementById('ngStatusBanner');
  if (banner) {
    const count = Object.keys(data.chapters || {}).length;
    banner.textContent = `課程 ${courseKey}：已記錄 ${count} 章${data.paused ? '（已請求暫停）' : ''}`;
  }
  await loadGeneratedChaptersList();
  await loadOtherNoteFiles();
}

document.addEventListener('DOMContentLoaded', initNoteGenPanel);
