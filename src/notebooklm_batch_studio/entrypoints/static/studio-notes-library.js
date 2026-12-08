// @ts-check
/* studio-notes-library.js — notes already generated: chapter list, other note files, reading the stitched note and pushing it to the notebook (split from studio-notes-gen.js, SPEC-030 R8). */

/**
 * Load generated `.md` chapter pills for the active course.
 * @returns {Promise<void>}
 */
async function loadGeneratedChaptersList() {
  const courseKey = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'))?.value.trim();
  const host = document.getElementById('ngChaptersList');
  if (!courseKey || !host) return;
  try {
    const res = await fetch(`/api/notes/chapters/${encodeURIComponent(courseKey)}`);
    const data = await res.json();
    const chapters = data.chapters || [];
    host.innerHTML = chapters.length
      ? chapters
          .map(
            (/** @type {any} */ ch) =>
              `<button type="button" class="btn btn-soft btn-sm" data-on-click="selectGeneratedChapter(${jsAttr(ch.chapter_id)})">${escHtml(ch.chapter_id)} ${escHtml(ch.title)}</button>`,
          )
          .join('')
      : '<span class="small muted">尚無已縫合筆記</span>';
  } catch (err) {
    console.error('Failed to list chapters:', err);
  }
}

/**
 * List the course's other NoteStudio files (overview, PDFs, module drafts) under the chapter pills (SPEC-017).
 * @returns {Promise<void>}
 */
async function loadOtherNoteFiles() {
  const courseKey = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'))?.value.trim();
  const host = document.getElementById('ngOtherFiles');
  if (!courseKey || !host) return;
  try {
    const res = await fetch(`/api/notes/files/${encodeURIComponent(courseKey)}`);
    const data = await res.json();
    const others = (data.files || []).filter((/** @type {any} */ f) => !f.is_chapter);
    host.innerHTML = others.length
      ? `<div class="small muted" data-style="margin:4px 0">其他筆記檔案（${others.length}）</div>` +
        others
          .map(
            (/** @type {any} */ f) =>
              `<button type="button" class="btn btn-ghost btn-sm" data-on-click="openOtherNoteFile(${jsAttr(f.relative_path)}, ${jsAttr(f.kind)})">${f.kind === 'pdf' ? 'PDF' : 'MD'}　${escHtml(f.relative_path)}</button>`,
          )
          .join('')
      : '';
  } catch (err) {
    console.error('Failed to list note files:', err);
  }
}

/**
 * Show a Markdown note in the preview box, or open a PDF note in a new tab.
 * @param {string} relPath Path relative to the NoteStudio folder
 * @param {string} kind 'md' or 'pdf'
 * @returns {Promise<void>}
 */
async function openOtherNoteFile(relPath, kind) {
  const courseKey = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'))?.value.trim();
  if (!courseKey) return;
  const url = `/api/notes/file/${encodeURIComponent(courseKey)}?path=${encodeURIComponent(relPath)}`;
  if (kind === 'pdf') {
    window.open(url, '_blank', 'noopener');
    return;
  }
  const res = await fetch(url);
  const data = await res.json();
  const pathEl = document.getElementById('ngNoteFilePath');
  const box = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngNoteContent'));
  if (pathEl) pathEl.textContent = res.ok ? data.path : (data.detail || '讀取失敗');
  if (box) box.value = res.ok ? data.content || '' : '';
}

/**
 * Select a generated chapter pill and display its stitched `.md` content.
 * @param {string} chapterId Chapter identifier such as `ch01`.
 * @returns {Promise<void>}
 */
async function selectGeneratedChapter(chapterId) {
  const chEl = /** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId'));
  if (chEl) chEl.value = chapterId;
  await loadStitchedNoteContent();
}

/**
 * Load and display the stitched chapter Markdown note content.
 * @returns {Promise<void>}
 */
async function loadStitchedNoteContent() {
  const courseKey = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'))?.value.trim();
  const chapterId = /** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId'))?.value.trim() || 'ch01';
  if (!courseKey) return;
  const res = await fetch(
    `/api/notes/content/${encodeURIComponent(courseKey)}/${encodeURIComponent(chapterId)}`,
  );
  const data = await res.json();
  const pathEl = document.getElementById('ngNoteFilePath');
  const box = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngNoteContent'));
  if (pathEl) pathEl.textContent = data.exists ? data.path : '尚未產出';
  if (box) box.value = data.content || '';
}

/**
 * Render the current chapter `.md` note to PDF and upload it to Gemini Notebook.
 * @returns {Promise<void>}
 */
async function pushCurrentNoteToNotebook() {
  const courseKey = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'))?.value.trim();
  const chapterId = /** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId'))?.value.trim() || 'ch01';
  const notebookId = /** @type {HTMLInputElement | null} */ (document.getElementById('ngNotebookId'))?.value.trim() || '';
  if (!courseKey) return;
  const banner = document.getElementById('ngStatusBanner');
  if (banner) banner.textContent = `正在將 ${chapterId} 轉為 PDF 並推送至 Gemini Notebook...`;
  try {
    const res = await fetch('/api/notes/push_to_source', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ course_key: courseKey, chapter_id: chapterId, notebook_id: notebookId }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '推送失敗');
    if (banner) banner.textContent = `已推送至 Gemini Notebook（source_id: ${data.source_id}）`;
  } catch (err) {
    if (banner) banner.textContent = `推送錯誤：${err instanceof Error ? err.message : String(err)}`;
  }
}
