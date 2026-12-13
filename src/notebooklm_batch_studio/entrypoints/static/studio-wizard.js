// @ts-check
/**
 * Gemini Notebook 學習工作室 — add-course wizard (folder picker, preview estimates, defaults, and submission).
 * Loaded immediately after studio-settings.js (relies on OPTION_LABELS, COURSE_FIELD_LABELS,
 * renderOptionField, collectOptions, getSelectedArtifacts, escHtml, showToast, wizardGo, fetchStatus, fetchCourses, initStudyPortal).
 */

/** Clear stale wizard preview and selection state. */
function resetAddWizardState() {
  const preview = document.getElementById('previewResults');
  if (preview) {
    preview.style.display = 'none';
    preview.innerHTML = '';
  }
  const confirmBtn = /** @type {HTMLButtonElement | null} */ (document.getElementById('btnConfirmAdd'));
  if (confirmBtn) confirmBtn.disabled = true;
  ['folderPaths', 'addTerm', 'addCourseNo', 'addCourseName'].forEach(id => {
    const el = /** @type {HTMLInputElement | HTMLTextAreaElement | null} */ (document.getElementById(id));
    if (el) el.value = '';
  });
  pickedFolders = [];
  renderPickedFolders();
}

/** Open the add-course modal, load folder browser and default options, and jump to step 1. */
function openAddModal() {
  resetAddWizardState();
  const modal = document.getElementById('addModal');
  if (modal) modal.style.display = 'flex';
  browseFolder(null);
  loadAddOptions();
  wizardGo(1);
}

/** @type {string | null} */
let currentBrowsePath = null;
/** @type {string | null} */
let currentBrowseParent = null;
/** Give up on a folder listing after this long (a macOS privacy prompt can hold it, ISSUE-079). */
const FOLDER_BROWSE_TIMEOUT_MS = 15000;
/** @type {Array<string>} */
let pickedFolders = [];

/**
 * Render sub-folder rows with direct checkboxes into the picker list.
 * @param {HTMLElement} list Target container element
 * @param {Array<Record<string, any>>} folders Folder entries from /api/folders
 */
function renderFolderList(list, folders) {
  list.innerHTML = folders.length ? folders.map((f, i) => {
    const checked = pickedFolders.includes(f.path) ? ' checked' : '';
    return `
    <div class="folder-item">
      <button type="button" data-idx="${i}" class="folder-open"><i class="icon-folder"></i>${escHtml(f.name)} ${f.pdf_count ? `<span class="badge badge-success">${f.pdf_count} 個 PDF</span>` : ''}</button>
      ${f.pdf_count ? `<label class="folder-check-wrap" title="勾選這個課程資料夾"><input type="checkbox" data-path="${escHtml(f.path)}" class="folder-check"${checked}><span>選擇</span></label>` : ''}
    </div>`;
  }).join('') : '<p class="small muted">（這裡沒有子資料夾）</p>';
  list.querySelectorAll('.folder-open').forEach(node => {
    const b = /** @type {HTMLElement} */ (node);
    b.onclick = () => browseFolder(folders[Number(b.dataset.idx)].path);
  });
  list.querySelectorAll('.folder-check').forEach(node => {
    const cb = /** @type {HTMLInputElement} */ (node);
    cb.onchange = () => {
      const folderPath = cb.dataset.path || '';
      if (!folderPath) return;
      if (cb.checked) addPickedFolder(folderPath);
      else removePickedFolderByPath(folderPath);
    };
  });
}

/**
 * Show the sub-folders of a folder (the start location when path is null).
 * @param {string|null} path Folder path
 * @returns {Promise<void>} Resolves when folder listing is rendered
 */
async function browseFolder(path) {
  const list = /** @type {HTMLElement} */ (document.getElementById('folderList'));
  list.innerHTML = '<p class="small muted">讀取中…</p>';
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), FOLDER_BROWSE_TIMEOUT_MS);
  try {
    const res = await fetch('/api/folders' + (path ? `?path=${encodeURIComponent(path)}` : ''), { signal: ctrl.signal });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    currentBrowsePath = data.path;
    currentBrowseParent = data.parent;
    const curEl = document.getElementById('folderCurrent');
    if (curEl) curEl.textContent = data.path ? `${data.path}（${data.pdf_count} 個 PDF）` : '從這裡開始找課程資料夾';
    (/** @type {HTMLButtonElement} */ (document.getElementById('btnFolderUp'))).disabled = !data.parent;
    (/** @type {HTMLButtonElement} */ (document.getElementById('btnPickFolder'))).disabled = !data.path || data.pdf_count === 0;
    renderFolderList(list, data.folders || []);
  } catch (e) {
    const err = /** @type {Error} */ (e);
    const msg = err.name === 'AbortError'
      ? '讀取資料夾太久沒有回應。macOS 可能正在詢問是否允許存取這個資料夾，請在系統視窗選擇後再按一次。'
      : `無法開啟：${err.message}`;
    list.innerHTML = `<p data-style="color:var(--danger)">${escHtml(msg)}</p>`;
  } finally {
    clearTimeout(timer);
  }
}

/** Pick the folder being shown. */
function pickCurrentFolder() {
  if (currentBrowsePath) addPickedFolder(currentBrowsePath);
}

/**
 * Add a course folder to the picks.
 * @param {string} path Folder path
 */
function addPickedFolder(path) {
  if (!pickedFolders.includes(path)) pickedFolders.push(path);
  renderPickedFolders();
}

/**
 * Remove one picked folder.
 * @param {number} idx Index in the picks
 */
function removePickedFolder(idx) {
  pickedFolders.splice(idx, 1);
  renderPickedFolders();
}

/**
 * Remove one picked folder by its path.
 * @param {string} path Folder path
 */
function removePickedFolderByPath(path) {
  pickedFolders = pickedFolders.filter(p => p !== path);
  renderPickedFolders();
}

/**
 * Infer default term, course number, and course name from a picked folder path.
 * @param {string} folderPath Selected folder path
 */
function prefillCourseIdentityFromPath(folderPath) {
  const parts = String(folderPath || '').replace(/\\/g, '/').split('/').filter(Boolean);
  const base = parts[parts.length - 1] || '';
  const parent = parts[parts.length - 2] || '';
  const termEl = /** @type {HTMLInputElement | null} */ (document.getElementById('addTerm'));
  const noEl = /** @type {HTMLInputElement | null} */ (document.getElementById('addCourseNo'));
  const nameEl = /** @type {HTMLInputElement | null} */ (document.getElementById('addCourseName'));
  if (!termEl || !noEl || !nameEl) return;
  if (!termEl.value && /^\d{2,4}-\d{1,2}$/.test(parent)) termEl.value = parent;
  const m = base.match(/^([A-Za-z]{1,6})_{1,2}([0-9A-Za-z]+)[\s-]+(.+)$/);
  if (m) {
    if (!noEl.value) noEl.value = `${m[1]}${m[2]}`.toUpperCase();
    if (!nameEl.value) nameEl.value = m[3];
  } else if (!nameEl.value) {
    nameEl.value = base;
  }
}

/** Draw the picked folders. */
function renderPickedFolders() {
  (/** @type {HTMLTextAreaElement} */ (document.getElementById('folderPaths'))).value = pickedFolders.join('\n');
  (/** @type {HTMLButtonElement} */ (document.getElementById('btnConfirmAdd'))).disabled = true;
  const noEl = /** @type {HTMLInputElement | null} */ (document.getElementById('addCourseNo'));
  const nameEl = /** @type {HTMLInputElement | null} */ (document.getElementById('addCourseName'));
  if (pickedFolders.length > 1) {
    if (noEl) { noEl.value = ''; noEl.disabled = true; noEl.placeholder = '多門課會各自從資料夾解析'; }
    if (nameEl) { nameEl.value = ''; nameEl.disabled = true; nameEl.placeholder = '多門課會各自從資料夾解析'; }
  } else {
    if (noEl) { noEl.disabled = false; noEl.placeholder = '課號（例如 CP90000）'; }
    if (nameEl) { nameEl.disabled = false; nameEl.placeholder = '自動從資料夾解析'; }
    if (pickedFolders.length === 1) prefillCourseIdentityFromPath(pickedFolders[0]);
  }
  const pickedEl = document.getElementById('pickedFolders');
  if (pickedEl) {
    pickedEl.innerHTML = pickedFolders.length ? pickedFolders.map((p, i) =>
      `<span class="badge">${escHtml(p.split('/').pop())}<button type="button" data-on-click="removePickedFolder(${i})" aria-label="移除">✕</button></span>`).join('')
      : '<span class="muted small">（還沒選）</span>';
  }
  document.querySelectorAll('#folderList .folder-check').forEach(node => {
    const cb = /** @type {HTMLInputElement} */ (node);
    cb.checked = pickedFolders.includes(cb.dataset.path || '');
  });
}

/** Close the wizard and forget the picks. */
function closeAddModal() {
  const modal = document.getElementById('addModal');
  if (modal) modal.style.display = 'none';
  resetAddWizardState();
}

/**
 * Estimate lectures, jobs and quota for the picked folders.
 * @returns {Promise<void>} Resolves when preview HTML is rendered
 */
async function previewFolders() {
  const folders = (/** @type {HTMLTextAreaElement} */ (document.getElementById('folderPaths'))).value.split('\n').map(s => s.trim()).filter(Boolean);
  if (folders.length === 0) {
    showToast('請先點選至少一個課程資料夾', 'warning');
    return;
  }
  const { chapterArts, courseArts } = getSelectedArtifacts();
  try {
    const res = await fetch('/api/courses/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ folders, chapter_artifacts: chapterArts, course_artifacts: courseArts }),
    });
    const results = await res.json();
    const box = /** @type {HTMLElement} */ (document.getElementById('previewResults'));
    box.style.display = 'block';
    box.innerHTML = results.map((/** @type {Record<string, any>} */ r) => `
      <div data-style="margin-bottom:8px">
        <strong>${r.is_valid ? escHtml(r.course_code + '（' + r.course_name + '）') : '無效資料夾'}</strong>
        <div>${r.is_valid ? '掃描到 ' + r.lecture_count + ' 講，依目前勾選預估 ' + r.estimated_jobs + ' 項工作' + (r.quota_estimate_available ? '，約用 ' + r.estimated_quota_percent + '% 的 5 小時額度（目前剩 ' + r.five_hour_remaining_percent + '%）' + (r.estimated_wait_hours > 0 ? '，需等額度重置約 ' + r.estimated_wait_hours + ' 小時' : '，目前額度足夠') + (r.weekly_remaining_percent !== null ? '；本週額度剩 ' + r.weekly_remaining_percent + '%' : '') + (r.weekly_warning ? '<br>' + escHtml(r.weekly_warning) : '') : '（無法讀取額度，未估算時間）') : escHtml(r.error)}</div>
      </div>`).join('');
    (/** @type {HTMLButtonElement} */ (document.getElementById('btnConfirmAdd'))).disabled = !results.some((/** @type {Record<string, any>} */ r) => r.is_valid);
  } catch (e) {
    showToast('預覽失敗：' + (/** @type {Error} */ (e)).message, 'error');
  }
}

/** @type {Record<string, any> | null} */
let addDefaults = null;

/**
 * Draw the advanced settings of the wizard (project defaults).
 * @returns {Promise<void>} Resolves when wizard option fields are rendered
 */
async function loadAddOptions() {
  const box = /** @type {HTMLElement} */ (document.getElementById('addOptions'));
  try {
    const data = await (await fetch('/api/generation-options')).json();
    addDefaults = data.defaults;
    /** @type {Record<string, any>} */
    const all = { mock_exam_questions: COURSE_FIELD_LABELS.mock_exam_questions, ...OPTION_LABELS };
    box.innerHTML = `<div class="settings-grid">
      ${Object.keys(all).map(key => renderOptionField(key, all[key], { value: data.defaults[key], choices: data.choices, defaults: data.defaults })).join('')}
    </div>`;
  } catch (e) {
    box.innerHTML = `<p data-style="color:var(--danger)">載入失敗：${escHtml((/** @type {Error} */ (e)).message)}</p>`;
  }
}

/**
 * Only the wizard settings that differ from the defaults (untouched ones stay on the project defaults).
 * @returns {Record<string, any>|null} Changed options or null
 */
function changedAddOptions() {
  if (!addDefaults || !document.getElementById('addOptions')?.querySelector('[data-opt]')) return null;
  const defaults = addDefaults;
  const picked = collectOptions('#addOptions');
  const changed = Object.fromEntries(Object.entries(picked).filter(([k, v]) => v !== defaults[k]));
  return Object.keys(changed).length ? changed : null;
}

/**
 * Register the picked folders as courses (and start the queue when asked).
 * @returns {Promise<void>} Resolves after creating courses
 */
async function confirmAddFolders() {
  const btn = /** @type {HTMLButtonElement | null} */ (document.getElementById('btnConfirmAdd'));
  if (btn && btn.disabled) return;
  const origLabel = btn ? btn.textContent : '確認加入';
  if (btn) { btn.disabled = true; btn.textContent = '處理中…'; }
  const folders = (/** @type {HTMLTextAreaElement} */ (document.getElementById('folderPaths'))).value.split('\n').map(s => s.trim()).filter(Boolean);
  const { chapterArts, courseArts, language } = getSelectedArtifacts();
  const autoStart = (/** @type {HTMLInputElement} */ (document.getElementById('autoStartQueue'))).checked;
  const reuseNotebook = (/** @type {HTMLInputElement} */ (document.getElementById('reuseNotebook'))).checked;
  const profile = (chapterArts.length === 0 && courseArts.length === 0) ? 'record-only' : 'full';
  const startNow = autoStart && profile !== 'record-only';
  try {
    const res = await fetch('/api/courses', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        folders,
        profile,
        chapter_artifacts: chapterArts,
        course_artifacts: courseArts,
        language,
        paused: !startNow,
        reuse_notebook: reuseNotebook,
        options: changedAddOptions(),
        term: ((/** @type {HTMLInputElement | null} */ (document.getElementById('addTerm')))?.value || '').trim(),
        course_no: ((/** @type {HTMLInputElement | null} */ (document.getElementById('addCourseNo')))?.value || '').trim(),
        course_name: ((/** @type {HTMLInputElement | null} */ (document.getElementById('addCourseName')))?.value || '').trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    if (startNow) await fetch('/api/queue/start', { method: 'POST' });
    const msg = profile === 'record-only'
      ? '已加入課程（只記錄、不產生）。'
      : (startNow ? '已加入課程，開始自動生成。' : '已加入課程並暫停。確認設定後按「開始生成」。');
    showToast(msg, 'success');
    closeAddModal();
    await fetchStatus();
    await fetchCourses();
    await initStudyPortal();
    if (typeof loadNewCourseFolders === 'function') await loadNewCourseFolders();  // SPEC-027
  } catch (e) {
    showToast('加入失敗：' + (/** @type {Error} */ (e)).message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.textContent = origLabel; }
  }
}

/** Go to the parent of the folder being browsed (the 上一層 button). */
function browseFolderUp() {
  browseFolder(currentBrowseParent);
}
