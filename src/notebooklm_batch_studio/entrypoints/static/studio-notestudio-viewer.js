// @ts-check
/* studio-notestudio-viewer.js — view NoteStudio generated Markdown notes & exported PDFs inside 研讀工作室. */

/** @type {Array<{relative_path: string, kind: string, size: number, is_chapter: boolean}>} */
let _nsStudyFiles = [];

/**
 * Format a byte size into a compact human-readable string.
 * @param {number} bytes File size in bytes
 * @returns {string} Formatted size label
 */
function _formatNoteSize(bytes) {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/**
 * Check whether a NoteStudio file path belongs to the active lecture number.
 * @param {string} relPath Relative path inside NoteStudio folder
 * @param {number | null} lecNo Active lecture number or null for whole course
 * @returns {boolean} True when the file matches the active lecture
 */
function _matchesActiveLecture(relPath, lecNo) {
  if (lecNo === null) return false;
  const pad = String(lecNo).padStart(2, '0');
  const lower = relPath.toLowerCase();
  return (
    lower.startsWith(`ch${pad}`) ||
    lower.startsWith(`l${pad}`) ||
    lower.includes(`/ch${pad}`) ||
    lower.includes(`_${pad}_`)
  );
}

/**
 * Extract a short display label for a NoteStudio file pill.
 * @param {string} relPath Relative path inside NoteStudio folder
 * @param {string} kind File extension ('md' or 'pdf')
 * @returns {string} Short chip label
 */
function _noteFileLabel(relPath, kind) {
  const name = relPath.split('/').pop() || relPath;
  const stem = name.replace(/\.(md|pdf)$/i, '').replace(/_學習筆記$/, '');
  return `${kind.toUpperCase()} · ${stem}`;
}

/**
 * Load NoteStudio files for the active Study Studio course and open the best matching file.
 * @returns {Promise<void>} Resolves when rendered
 */
async function loadStudyNoteStudioPanel() {
  if (typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return;
  const btnBox = document.getElementById('nsStudyFileButtons');
  const metaBar = document.getElementById('nsStudyMetaBar');
  const container = document.getElementById('nsStudyContentContainer');
  if (!btnBox || !container) return;

  showState(container, 'loading');
  try {
    const res = await fetch(`/api/notes/files/${encodeURIComponent(currentStudyCourse.code)}`);
    const data = await res.json();
    _nsStudyFiles = Array.isArray(data.files) ? data.files : [];
  } catch (err) {
    showLoadError(container, err, 'loadStudyNoteStudioPanel()');
    return;
  }

  if (!_nsStudyFiles.length) {
    btnBox.innerHTML = '';
    if (metaBar) metaBar.innerHTML = '';
    container.innerHTML =
      '<div class="empty-state">這門課還沒有 NoteStudio 生成的筆記。<br>可前往「筆記生成」使用 7 模組提示詞產出單章筆記與 PDF。<br><button type="button" class="btn btn-soft" data-on-click="go(\'notesgen\')">前往筆記生成</button></div>';
    return;
  }

  const lecNo = typeof activeStudyLectureNo === 'number' ? activeStudyLectureNo : null;
  const sorted = [..._nsStudyFiles].sort((a, b) => {
    const ma = _matchesActiveLecture(a.relative_path, lecNo) ? 0 : 1;
    const mb = _matchesActiveLecture(b.relative_path, lecNo) ? 0 : 1;
    if (ma !== mb) return ma - mb;
    if (a.is_chapter !== b.is_chapter) return a.is_chapter ? -1 : 1;
    if (a.kind !== b.kind) return a.kind === 'md' ? -1 : 1;
    return a.relative_path.localeCompare(b.relative_path);
  });
  _nsStudyFiles = sorted;
  openStudyNoteStudioFile(sorted[0].relative_path);
}

/**
 * Render one NoteStudio `.md` or `.pdf` file inside the Study Studio workbench stage.
 * @param {string} relPath Relative path inside the course NoteStudio folder
 * @returns {void}
 */
function openStudyNoteStudioFile(relPath) {
  if (typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return;
  const btnBox = document.getElementById('nsStudyFileButtons');
  const metaBar = document.getElementById('nsStudyMetaBar');
  const container = document.getElementById('nsStudyContentContainer');
  if (!btnBox || !container) return;

  const file = _nsStudyFiles.find(f => f.relative_path === relPath) || _nsStudyFiles[0];
  if (!file) return;

  btnBox.innerHTML = _nsStudyFiles
    .map(f => {
      const on = f.relative_path === file.relative_path ? ' on' : '';
      return `<button type="button" class="reader-pill-btn${on}" data-on-click="openStudyNoteStudioFile(${jsAttr(f.relative_path)})">${escHtml(_noteFileLabel(f.relative_path, f.kind))}</button>`;
    })
    .join('');

  const code = encodeURIComponent(currentStudyCourse.code);
  const qPath = encodeURIComponent(file.relative_path);
  const dlUrl = `/api/notes/file/${code}?path=${qPath}`;
  const viewUrl = file.kind === 'md' ? `/api/notes/view/${code}?path=${qPath}` : dlUrl;

  if (metaBar) {
    metaBar.innerHTML = `<span class="tag">${escHtml(file.kind.toUpperCase())}</span>
      <span class="tag">${escHtml(_formatNoteSize(file.size))}</span>
      <a class="reader-pill-btn" href="${dlUrl}" target="_blank" rel="noopener">新分頁 / 下載</a>
      <button type="button" class="reader-pill-btn" data-on-click="go('notesgen')">前往筆記生成</button>`;
  }

  container.innerHTML = `<iframe class="report-frame" src="${viewUrl}" title="${escHtml(file.relative_path)}"></iframe>`;
}

Object.assign(window, { loadStudyNoteStudioPanel, openStudyNoteStudioFile });
