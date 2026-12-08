// @ts-check
/* studio-qa-notes.js — turn the ⌘J drawer conversation into QA notes: save one answer, summarize the conversation, collect explanations, open the notes tab, chat style (split from studio-qa-drawer.js, SPEC-030 R8). */

/**
 * Save a single Q&A turn as a structured course note.
 * @param {number} idx Message index in qaState.messages
 * @returns {Promise<void>} Resolves when saved
 */
async function saveSingleQaMessage(idx) {
  const msg = qaState.messages[idx];
  if (!msg || typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return;
  const title = (msg.question || '探索提問筆記').slice(0, 40);
  const memo = (/** @type {HTMLInputElement | null} */ (document.getElementById('qaQuickMemoInput'))?.value || '').trim();
  const body = msg.question ? `## 問題\n${msg.question}\n\n## 解答\n${msg.text}` : msg.text;
  await persistQaNote({
    title,
    content_markdown: body,
    lecture_no: selectedQaLectureNo(),
    tags: [],
    source_scene: 'chat_drawer',
    personal_memo: memo,
  });
}

/**
 * Synthesize the current multi-turn Q&A conversation into a structured note draft and save it.
 * @returns {Promise<void>} Resolves when summary is generated and saved
 */
async function summarizeQaConversation() {
  if (!qaState.conversationId || typeof currentStudyCourse === 'undefined' || !currentStudyCourse) {
    showToast('請先至少提問一輪再整理精華', 'info', 2200);
    return;
  }
  const btn = /** @type {HTMLButtonElement | null} */ (document.getElementById('qaSummarizeBtn'));
  if (btn) btn.disabled = true;
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/qa/summarize`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        conversation_id: qaState.conversationId,
        lecture_no: selectedQaLectureNo(),
        scene: 'chat_drawer',
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    const memo = (/** @type {HTMLInputElement | null} */ (document.getElementById('qaQuickMemoInput'))?.value || '').trim();
    await persistQaNote({
      title: data.title || '對話精華筆記',
      content_markdown: data.markdown || '',
      lecture_no: selectedQaLectureNo(),
      tags: data.tags || [],
      source_scene: 'chat_drawer',
      personal_memo: memo,
    });
  } catch (err) {
    showToast(`整理精華失敗：${err instanceof Error ? err.message : String(err)}`, 'error');
  } finally {
    if (btn) btn.disabled = false;
  }
}

/**
 * Persist a note payload via POST /api/courses/{code}/notes and refresh the notes tab if loaded.
 * @param {object} payload Note creation payload
 * @returns {Promise<object|null>} Saved note object or null on error
 */
async function persistQaNote(payload) {
  if (typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return null;
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/notes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    showToast('已收錄至問答筆記庫', 'success', 2400);
    if (typeof loadCourseNotes === 'function') loadCourseNotes();
    return data;
  } catch (err) {
    showToast(`儲存筆記失敗：${err instanceof Error ? err.message : String(err)}`, 'error');
    return null;
  }
}

/**
 * Collect a quiz or mistake explanation box directly into the QA notes library.
 * @param {HTMLElement} btn The collector button inside `.explain-box`
 * @returns {Promise<void>} Resolves when saved
 */
async function collectExplanationAsNote(btn) {
  const box = btn.closest('.explain-box');
  if (!box) return;
  const card = box.closest('.q-card, #mistakeDetail') || box.parentElement;
  const qTitle = card?.querySelector('.q-title')?.textContent?.trim() || '測驗詳解筆記';
  const clone = /** @type {HTMLElement} */ (box.cloneNode(true));
  clone.querySelector('.explain-head')?.remove();
  const explainText = (clone.innerText || clone.textContent || '').trim();
  const lec = typeof activeStudyLectureNo !== 'undefined' ? activeStudyLectureNo : null;
  await persistQaNote({
    title: qTitle.slice(0, 48),
    content_markdown: `## 題目\n${qTitle}\n\n## 解析\n${explainText}`,
    lecture_no: lec,
    tags: [],
    source_scene: 'quiz_explain',
    personal_memo: '',
  });
}

/**
 * Close the drawer and jump to the full QA notes studio tab.
 * @returns {void}
 */
function expandQaToStudioTab() {
  toggleQaDrawer(false);
  if (typeof showView === 'function') showView('studio');
  if (typeof setChoice === 'function') setChoice('studioPane', 'study', false);
  const pane = document.getElementById('paneStudy');
  if (pane && pane.dataset.layout === 'split' && pane.classList.contains('side-collapsed')) {
    /** @type {HTMLElement | null} */ (pane.querySelector(':scope > .col-resizer .col-toggle'))?.click();
  }
  if (typeof selectTool === 'function') selectTool('qa_notes');
  if (pane && pane.dataset.layout !== 'split') {
    document.getElementById('bench')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

/**
 * Update Gemini Notebook chat goal and response length for the current course.
 * @returns {Promise<void>} Resolves when configured
 */
async function configureQaChatStyle() {
  if (typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return;
  const goal = /** @type {HTMLSelectElement | null} */ (document.getElementById('qaChatGoalSelect'))?.value || 'default';
  const responseLength = /** @type {HTMLSelectElement | null} */ (document.getElementById('qaChatLenSelect'))?.value || 'default';
  const customEl = /** @type {HTMLTextAreaElement | null} */ (document.getElementById('qaChatCustomPrompt'));
  if (customEl) customEl.style.display = goal === 'custom' ? '' : 'none';
  const customPrompt = goal === 'custom' && customEl ? customEl.value.trim() : null;
  if (goal === 'custom' && !customPrompt) { customEl?.focus(); return; }
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/qa/configure`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ goal, response_length: responseLength, custom_prompt: customPrompt }),
    });
    if (!res.ok) throw new Error(res.statusText);
    showToast('已套用對話角色與篇幅設定', 'success', 1800);
  } catch (err) {
    showToast(`套用設定失敗：${err instanceof Error ? err.message : String(err)}`, 'error');
  }
}
