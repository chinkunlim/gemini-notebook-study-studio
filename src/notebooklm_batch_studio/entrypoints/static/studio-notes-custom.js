// @ts-check
/**
 * Custom prompt editor, remote Notebook selector, and deterministic PDF export for Note Studio (SPEC-043).
 * Loaded immediately after studio-notes-gen.js.
 */

/** Load the editable raw template for the currently selected step into `#ngPromptPreview`. */
async function loadPromptEditorForSelectedStep() {
  const stepEl = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep'));
  const stepId = stepEl?.value || '';
  if (!stepId) return;
  try {
    const res = await fetch(`/api/notes/prompts/editor/${encodeURIComponent(stepId)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '載入失敗');
    const previewEl = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview'));
    const pathEl = document.getElementById('ngPromptPath');
    const badgeEl = document.getElementById('ngPromptVersionBadge');
    if (previewEl) previewEl.value = data.template || '';
    if (pathEl) pathEl.textContent = data.is_custom ? `目前使用自訂檔：${data.custom_path}` : `目前使用原廠檔：${data.bundled_path}`;
    if (badgeEl) {
      badgeEl.textContent = data.is_custom ? '我的自訂版本' : '原廠預設';
      badgeEl.className = data.is_custom ? 'badge badge-success' : 'badge badge-neutral';
    }
  } catch (err) {
    showToast(`載入提示詞失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Save the edited template in `#ngPromptPreview` as the user's custom version under DATA_DIR. */
async function saveCustomNotePrompt() {
  const stepEl = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep'));
  const previewEl = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview'));
  const stepId = stepEl?.value || '';
  const template = previewEl?.value || '';
  if (!stepId || !template.trim()) {
    showToast('請先選擇步驟並輸入提示詞內容。', 'warning');
    return;
  }
  try {
    const res = await fetch(`/api/notes/prompts/custom/${encodeURIComponent(stepId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ template }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '儲存失敗');
    showToast('已儲存為你的自訂提示詞版本（生成與預覽將自動套用）', 'success');
    await loadPromptEditorForSelectedStep();
  } catch (err) {
    showToast(`儲存自訂提示詞失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Delete the user's custom prompt override and revert to the bundled default. */
async function resetCustomNotePrompt() {
  const stepEl = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep'));
  const stepId = stepEl?.value || '';
  if (!stepId) return;
  try {
    const res = await fetch(`/api/notes/prompts/custom/${encodeURIComponent(stepId)}`, { method: 'DELETE' });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '還原失敗');
    showToast('已還原為原廠預設提示詞', 'info');
    await loadPromptEditorForSelectedStep();
  } catch (err) {
    showToast(`還原失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Load remote Gemini Notebooks into `#ngNotebookSelect` for direct selection without re-uploading. */
async function loadRemoteNotebooksForNotesGen() {
  const sel = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngNotebookSelect'));
  if (!sel) return;
  sel.innerHTML = '<option value="">讀取 Gemini Notebook 清單中…</option>';
  try {
    const res = await fetch('/api/remote-notebooks');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '無法讀取筆記本');
    const books = /** @type {Array<Record<string, any>>} */ (data.notebooks || []);
    sel.innerHTML = '<option value="">（選既有 Gemini Notebook，免重傳）</option>' + books.map(
      (b) => `<option value="${escHtml(b.id || '')}">${escHtml(b.title || b.id || '')}</option>`
    ).join('');
  } catch (err) {
    sel.innerHTML = '<option value="">（讀取失敗，請先確認已登入）</option>';
    console.error('loadRemoteNotebooksForNotesGen failed:', err);
  }
}

/** Apply selected remote Notebook ID and switch backend to `notebooklm` (no PDF re-upload needed). */
function onNoteGenNotebookSelect() {
  const sel = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngNotebookSelect'));
  const nbId = sel?.value || '';
  if (!nbId) return;
  const nbInput = /** @type {HTMLInputElement | null} */ (document.getElementById('ngNotebookId'));
  const backendSel = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngBackend'));
  const titleText = sel?.options[sel.selectedIndex]?.text || '';
  const nameInput = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseName'));
  const keyInput = /** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey'));
  if (nbInput) nbInput.value = nbId;
  if (backendSel) backendSel.value = 'notebooklm';
  if (nameInput && !nameInput.value.trim() && titleText) nameInput.value = titleText;
  if (keyInput && !keyInput.value.trim()) keyInput.value = nbId.slice(0, 12);
  showToast('已選取既有 Notebook，將直接以現有來源生成（免重傳 PDF）', 'success');
}

/** Export the active chapter `.md` note to deterministic PDF (justified, hanging indent, uniform fractions). */
async function exportCurrentNotePdf() {
  const courseKey = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngCourseKey')))?.value.trim() || '';
  const chapterId = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngChapterId')))?.value.trim() || 'ch01';
  if (!courseKey) {
    showToast('請先選擇課程與章節。', 'warning');
    return;
  }
  const banner = document.getElementById('ngStatusBanner');
  if (banner) banner.textContent = `正在轉出 ${courseKey}/${chapterId} 確定性 PDF…`;
  try {
    const res = await fetch('/api/notes/export-pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ course_key: courseKey, chapter_id: chapterId }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '匯出失敗');
    if (banner) banner.textContent = `已匯出 PDF：${data.pdf_path}`;
    showToast(`已匯出 PDF：${String(data.pdf_path || '').split('/').pop()}`, 'success');
  } catch (err) {
    const msg = (/** @type {Error} */ (err)).message;
    if (banner) banner.textContent = `匯出 PDF 失敗：${msg}`;
    showToast(`匯出 PDF 失敗：${msg}`, 'error');
  }
}
