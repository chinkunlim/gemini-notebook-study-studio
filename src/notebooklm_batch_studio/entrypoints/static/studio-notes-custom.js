// @ts-check
/**
 * Multi-version prompt editor, AI prompt drafting, custom steps, Notebook selector, and PDF export (SPEC-043).
 * Loaded immediately after studio-notes-gen.js.
 */

/** @param {Record<string, any>} data Prompt editor state from API */
function _applyPromptEditorState(data) {
  const previewEl = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview'));
  const pathEl = document.getElementById('ngPromptPath');
  const badgeEl = document.getElementById('ngPromptVersionBadge');
  const verSel = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptVersionSelect'));
  if (previewEl) previewEl.value = data.template || '';
  if (pathEl) {
    pathEl.textContent = data.is_custom
      ? `目前啟用版本：${data.active_version || '自訂'}（${data.custom_path}）`
      : `目前使用原廠檔：${data.bundled_path}`;
  }
  if (badgeEl) {
    badgeEl.textContent = data.is_custom ? `自訂：${data.active_version || 'custom'}` : '原廠預設';
    badgeEl.className = data.is_custom ? 'badge badge-success' : 'badge badge-neutral';
  }
  if (verSel) {
    const opts = data.is_custom_step ? [] : ['<option value="default">原廠預設</option>'];
    (/** @type {Array<string>} */ (data.versions || [])).forEach((v) => {
      opts.push(`<option value="${escHtml(v)}">${escHtml(v)}</option>`);
    });
    verSel.innerHTML = opts.join('') || '<option value="default">預設</option>';
    verSel.value = data.active_version || 'default';
  }
}

/** Load the editable raw template and version list for the currently selected step. */
async function loadPromptEditorForSelectedStep() {
  const stepEl = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep'));
  const stepId = stepEl?.value || '';
  if (!stepId) return;
  try {
    const res = await fetch(`/api/notes/prompts/editor/${encodeURIComponent(stepId)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '載入失敗');
    _applyPromptEditorState(data);
  } catch (err) {
    const ngView = document.getElementById('view-notesgen');
    if (ngView && ngView.classList.contains('on')) {
      showToast(`載入提示詞失敗：${(/** @type {Error} */ (err)).message}`, 'error');
    }
  }
}

/** Switch the active version when `#ngPromptVersionSelect` changes. */
async function onPromptVersionChange() {
  const stepId = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep')))?.value || '';
  const versionName = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptVersionSelect')))?.value || '';
  if (!stepId || !versionName) return;
  try {
    const res = await fetch('/api/notes/prompts/activate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ step_id: stepId, version_name: versionName }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '切換失敗');
    _applyPromptEditorState(data);
    showToast(`已切換為「${versionName === 'default' ? '原廠預設' : versionName}」`, 'success');
  } catch (err) {
    showToast(`切換版本失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Save the edited template in `#ngPromptPreview` as a named custom version under DATA_DIR. */
async function saveCustomNotePrompt() {
  const stepId = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep')))?.value || '';
  const template = (/** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview')))?.value || '';
  if (!stepId || !template.trim()) {
    showToast('請先選擇步驟並輸入提示詞內容。', 'warning');
    return;
  }
  const curVer = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptVersionSelect')))?.value || '';
  const nameInput = /** @type {HTMLInputElement | null} */ (document.getElementById('ngPromptVersionName'));
  const defaultName = curVer && curVer !== 'default' ? curVer : '我的自訂版';
  const versionName = (nameInput?.value || defaultName).trim();
  if (!versionName) {
    showToast('請輸入版本名稱。', 'warning');
    return;
  }
  try {
    const res = await fetch(`/api/notes/prompts/custom/${encodeURIComponent(stepId)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ template, version_name: versionName.trim() }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '儲存失敗');
    _applyPromptEditorState(data);
    showToast(`已儲存版本「${versionName.trim()}」（系統已保留必要佔位符與結尾規範）`, 'success');
  } catch (err) {
    showToast(`儲存失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Delete the currently selected custom version (or revert to default). */
async function deleteActivePromptVersion() {
  const stepId = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep')))?.value || '';
  const versionName = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptVersionSelect')))?.value || '';
  if (!stepId || versionName === 'default') {
    showToast('目前是原廠預設版本，無需刪除。', 'info');
    return;
  }
  try {
    const url = `/api/notes/prompts/custom/${encodeURIComponent(stepId)}?version_name=${encodeURIComponent(versionName)}`;
    const res = await fetch(url, { method: 'DELETE' });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '刪除失敗');
    _applyPromptEditorState(data);
    showToast(`已刪除版本「${versionName}」`, 'info');
  } catch (err) {
    showToast(`刪除失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Create a brand-new custom step (`09+`) initialized with the standard compliant skeleton. */
async function createNewCustomStep() {
  const idInput = /** @type {HTMLInputElement | null} */ (document.getElementById('ngNewStepId'));
  const titleInput = /** @type {HTMLInputElement | null} */ (document.getElementById('ngNewStepTitle'));
  const stepId = (idInput?.value || '').trim().toLowerCase();
  const title = (titleInput?.value || '自訂延伸模組').trim();
  if (!stepId) {
    showToast('請先在「新步驟代號」欄輸入代號（例如 09_clinical_case）。', 'warning');
    idInput?.focus();
    return;
  }
  try {
    const res = await fetch('/api/notes/prompts/steps', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ step_id: stepId.trim().toLowerCase(), title: title.trim(), template: '' }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || '建立失敗');
    await initNoteGenPanel();
    const stepSel = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep'));
    if (stepSel) {
      stepSel.value = data.step_id;
      await loadPromptEditorForSelectedStep();
    }
    showToast(`已建立新步驟「${data.title}」並填入標準基本框架`, 'success');
  } catch (err) {
    showToast(`建立步驟失敗：${(/** @type {Error} */ (err)).message}`, 'error');
  }
}

/** Ask Ollama, signed-in Gemini Web, or copy meta-prompt for Claude/external AI to draft a prompt. */
async function aiDraftNotePrompt() {
  const stepSel = /** @type {HTMLSelectElement | null} */ (document.getElementById('ngPromptStep'));
  const stepId = stepSel?.value || '09_custom';
  const stepTitle = stepSel?.options[stepSel.selectedIndex]?.text || stepId;
  const mode = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngAiDraftMode')))?.value || 'gemini_web';
  const model = (/** @type {HTMLSelectElement | null} */ (document.getElementById('ngModel')))?.value || 'Hydrogen';
  const baseTemplate = (/** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview')))?.value || '';
  const goal = (/** @type {HTMLInputElement | null} */ (document.getElementById('ngAiDraftGoal')))?.value.trim() || '';
  const banner = document.getElementById('ngStatusBanner');
  if (banner) banner.textContent = mode === 'copy' ? '正在產生可複製的 AI 幫寫框架…' : `正在以 ${mode} 依系統框架撰寫提示詞…`;
  try {
    const res = await fetch('/api/notes/prompts/ai-draft', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ step_id: stepId, title: stepTitle, goal, base_template: baseTemplate, mode, model }),
    });
    const data = await res.json();
    const previewEl = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('ngPromptPreview'));
    if (mode === 'copy' && data.meta_prompt) {
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(data.meta_prompt);
      if (banner) banner.textContent = '已複製 AI 幫寫提示詞（Meta-Prompt）到剪貼簿，請貼給 Claude / ChatGPT / Gemini，再把結果貼回下方後按「另存新版本」。';
      showToast('已複製給 Claude / 外部 AI 的幫寫框架！', 'success');
      return;
    }
    if (previewEl && data.template) previewEl.value = data.template;
    if (data.used_ai) {
      if (banner) banner.textContent = 'AI 已產生符合系統框架的新版提示詞，確認後點「另存新版本」即可使用。';
      showToast('AI 已依基本框架產生新提示詞，確認後請點「另存新版本」', 'success');
    } else {
      if (banner) banner.textContent = data.warning || '已填入標準基本框架。';
      showToast(data.warning || '已填入標準基本框架', 'info');
    }
  } catch (err) {
    showToast(`AI 幫寫失敗：${(/** @type {Error} */ (err)).message}`, 'error');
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
