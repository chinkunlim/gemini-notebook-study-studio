// @ts-check
/* Gemini Notebook 學習工作室 — Floating exploratory Q&A drawer (⌘J), multi-turn conversation,
   one-click summary synthesis, citation jumping, and quiz explanation collector.
   Moved out to keep files small (SPEC-030 R8): studio-qa-notes.js (saving answers and summaries as notes). */

/** @type {{conversationId: string|null, messages: Array<Record<string, any>>, busy: boolean, loadedCode: string|null, abortCtrl: AbortController|null}} */
const qaState = {
  conversationId: null,
  messages: [],
  busy: false,
  loadedCode: null,
  abortCtrl: null,
};

/**
 * Persist the current course's Q&A drawer history to localStorage.
 * @returns {void}
 */
function saveQaHistory() {
  const code = typeof currentStudyCourse !== 'undefined' && currentStudyCourse?.code;
  if (!code) return;
  try {
    localStorage.setItem(`nb_qa_chat_${code}`, JSON.stringify({
      conversationId: qaState.conversationId,
      messages: qaState.messages.slice(-40),
    }));
  } catch {}
}

/**
 * Restore the current course's Q&A drawer history from localStorage when switching courses or reloading.
 * @returns {void}
 */
function loadQaHistory() {
  const code = typeof currentStudyCourse !== 'undefined' && currentStudyCourse?.code;
  if (!code || qaState.loadedCode === code) return;
  qaState.loadedCode = code;
  try {
    const raw = localStorage.getItem(`nb_qa_chat_${code}`);
    const saved = raw ? JSON.parse(raw) : null;
    qaState.conversationId = saved?.conversationId || null;
    qaState.messages = Array.isArray(saved?.messages) ? saved.messages : [];
  } catch {
    qaState.conversationId = null;
    qaState.messages = [];
  }
  renderQaMessages();
}

/**
 * Toggle the floating Q&A drawer open or closed and sync lecture scope options.
 * @param {boolean|null} forceOpen Optional explicit open state
 * @returns {void}
 */
function toggleQaDrawer(forceOpen = null) {
  const drawer = document.getElementById('qaDrawer');
  if (!drawer) return;
  const shouldOpen = forceOpen === null ? !drawer.classList.contains('open') : Boolean(forceOpen);
  // Hand focus back before hiding, so typing never lands in the hidden drawer (TASK-036 #6).
  if (!shouldOpen && drawer.contains(document.activeElement)) document.getElementById('qaDrawerToggleBtn')?.focus();
  drawer.classList.toggle('open', shouldOpen);
  drawer.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
  if (shouldOpen) {
    loadQaHistory();
    syncQaScopeOptions();
    document.getElementById('qaQuestionInput')?.focus();
  }
}

/**
 * Populate the lecture scope dropdown inside the Q&A drawer from the active course.
 * @returns {void}
 */
function syncQaScopeOptions() {
  const select = /** @type {HTMLSelectElement | null} */ (document.getElementById('qaScopeSelect'));
  if (!select) return;
  const lectures = (typeof currentStudyCourse !== 'undefined' && currentStudyCourse && currentStudyCourse.lectures) || [];
  const opts = ['<option value="all">全部講義</option>'];
  lectures.forEach((/** @type {Record<string, any>} */ lec) => {
    const no = lec.no ?? lec.lecture_no;
    const title = lec.topic ?? lec.title ?? '';
    if (no === undefined || no === null) return;
    const label = `L${String(no).padStart(2, '0')} ${title}`.trim();
    opts.push(`<option value="${no}">${escHtml(label)}</option>`);
  });
  select.innerHTML = opts.join('');
  if (typeof activeStudyLectureNo !== 'undefined' && activeStudyLectureNo !== null) {
    select.value = String(activeStudyLectureNo);
  }
  syncQaPicker(select);
}

/**
 * Create the `.qa-pick` wrapper, button, and listbox popover around a native select.
 * @param {HTMLSelectElement} select Native select element
 * @returns {Element} Created wrapper element
 */
function _createQaPickerWrap(select) {
  const wrap = document.createElement('div');
  wrap.className = 'qa-pick';
  select.parentNode?.insertBefore(wrap, select);
  wrap.appendChild(select);
  select.classList.add('sr-only');
  select.tabIndex = -1;
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'qa-pick-btn';
  btn.innerHTML = '<span></span><i class="icon-chevron-down"></i>';
  btn.addEventListener('click', e => {
    e.stopPropagation();
    const wasOpen = wrap.classList.contains('open');
    document.querySelectorAll('#qaDrawer .qa-pick.open').forEach(p => p.classList.remove('open'));
    if (!wasOpen) wrap.classList.add('open');
  });
  const pop = document.createElement('div');
  pop.className = 'qa-pop';
  pop.setAttribute('role', 'listbox');
  wrap.append(btn, pop);
  return wrap;
}

/**
 * Sync or build the custom pill dropdown (.qa-pick) for a QA drawer <select>.
 * @param {HTMLSelectElement|null} select Native select element to mirror
 * @returns {void}
 */
function syncQaPicker(select) {
  if (!select) return;
  const wrap = select.closest('.qa-pick') || _createQaPickerWrap(select);
  const activeOpt = select.options[select.selectedIndex] || select.options[0];
  const txtSpan = wrap.querySelector('.qa-pick-btn span');
  if (txtSpan) txtSpan.textContent = activeOpt ? activeOpt.textContent : '';
  const pop = wrap.querySelector('.qa-pop');
  if (!pop) return;
  pop.innerHTML = Array.from(select.options).map(o => {
    const on = o.value === select.value ? ' on' : '';
    return `<button type="button" class="qa-pop-item${on}" role="option" aria-selected="${o.value === select.value}" data-val="${escHtml(o.value)}"><span>${escHtml(o.textContent)}</span>${on ? '<i class="icon-circle-check" data-style="font-size:14px;flex:none"></i>' : ''}</button>`;
  }).join('');
  pop.querySelectorAll('.qa-pop-item').forEach(item => item.addEventListener('click', e => {
    e.stopPropagation();
    select.value = (/** @type {HTMLElement} */ (item)).dataset.val || '';
    wrap.classList.remove('open');
    syncQaPicker(select);
    select.dispatchEvent(new Event('change', { bubbles: true }));
  }));
}

document.querySelectorAll('#qaDrawer select.qa-select').forEach(el => syncQaPicker(/** @type {HTMLSelectElement} */ (el)));
document.addEventListener('click', e => {
  if (!(e.target instanceof Element && e.target.closest('.qa-pick'))) {
    document.querySelectorAll('#qaDrawer .qa-pick.open').forEach(p => p.classList.remove('open'));
  }
});

/**
 * Resolve the currently selected lecture number in the Q&A drawer, or null for all.
 * @returns {number|null} Selected lecture number or null
 */
function selectedQaLectureNo() {
  const val = (/** @type {HTMLSelectElement | null} */ (document.getElementById('qaScopeSelect')))?.value;
  if (!val || val === 'all') return null;
  const num = Number(val);
  return Number.isFinite(num) ? num : null;
}

/**
 * Reset the drawer conversation to start a fresh topic.
 * @returns {void}
 */
function resetQaConversation() {
  qaState.conversationId = null;
  qaState.messages = [];
  saveQaHistory();
  renderQaMessages();
  showToast('已開啟新話題', 'info', 1800);
}

/**
 * Toggle web search supplementation in the Q&A drawer and persist the preference.
 * @param {boolean} on Whether web search is enabled
 */
function toggleQaWebSearch(on) {
  try { localStorage.setItem('v05.qaWebSearch', on ? '1' : '0'); } catch (e) { /* ignore */ }
}

/**
 * Initialize the Q&A web-search toggle from saved user preferences.
 */
function initQaWebSearchToggle() {
  const el = /** @type {HTMLInputElement | null} */ (document.getElementById('qaWebSearchToggle'));
  if (!el) return;
  const raw = localStorage.getItem('v05.qaWebSearch');
  if (raw !== null) { el.checked = raw === '1'; return; }
  const prefs = typeof loadMultiPrefs === 'function' ? loadMultiPrefs() : { aiPrefs: /** @type {Array<string>} */ ([]) };
  el.checked = (prefs.aiPrefs || []).includes('web_search');
}

/**
 * Build the question string with any user-selected AI answer style hints.
 * @param {string} question Raw user question
 * @returns {string} Question with optional style instruction
 */
function buildStyledQuestion(question) {
  const prefs = typeof loadMultiPrefs === 'function' ? loadMultiPrefs() : { aiPrefs: /** @type {Array<string>} */ ([]) };
  const hints = [];
  if (prefs.aiPrefs.includes('bullets')) hints.push('以條列重點整理');
  if (prefs.aiPrefs.includes('examples')) hints.push('附白話生活舉例');
  if (prefs.aiPrefs.includes('exam')) hints.push('標註常見考點');
  return hints.length ? `${question}\n（請${hints.join('、')}）` : question;
}

/**
 * Post a single Q&A question to the backend and return parsed response JSON.
 * @param {string} question User question text
 * @param {AbortSignal} [signal] Optional abort signal to cancel waiting
 * @returns {Promise<Record<string, any>>} Backend answer payload
 */
async function postQaAsk(question, signal) {
  const useWeb = !!(/** @type {HTMLInputElement | null} */ (document.getElementById('qaWebSearchToggle')))?.checked;
  const res = await fetch(`/api/courses/${currentStudyCourse.code}/qa/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    signal,
    body: JSON.stringify({
      question: buildStyledQuestion(question),
      lecture_no: selectedQaLectureNo(),
      conversation_id: qaState.conversationId,
      use_web_search: useWeb,
    }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

/**
 * Abort the active Q&A request if one is currently waiting.
 * @returns {void}
 */
function abortQaQuestion() {
  if (qaState.abortCtrl) qaState.abortCtrl.abort();
}

/**
 * Send the user's question in the Q&A drawer to the backend.
 * Clicking while busy aborts the in-flight request.
 * @returns {Promise<void>} Resolves when the answer is rendered or aborted
 */
async function sendQaQuestion() {
  if (qaState.busy) {
    abortQaQuestion();
    return;
  }
  if (typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return;
  const input = /** @type {HTMLInputElement | null} */ (document.getElementById('qaQuestionInput'));
  const sendBtn = /** @type {HTMLButtonElement | null} */ (document.getElementById('qaSendBtn'));
  const question = (input?.value || '').trim();
  if (!question) return;
  const ctrl = new AbortController();
  qaState.abortCtrl = ctrl;
  qaState.busy = true;
  if (sendBtn) { sendBtn.disabled = false; sendBtn.textContent = '停止'; }
  qaState.messages.push({ role: 'user', text: question, references: [] });
  saveQaHistory();
  if (input) input.value = '';
  renderQaMessages();
  try {
    const data = await postQaAsk(question, ctrl.signal);
    qaState.conversationId = data.conversation_id || qaState.conversationId;
    qaState.messages.push({
      role: 'ai',
      question,
      text: data.answer || '',
      references: data.references || [],
      web_references: data.web_references || [],
    });
    if (typeof window.registerQaCitations === 'function') window.registerQaCitations(data.references || []);
  } catch (err) {
    if ((/** @type {Error} */ (err)).name === 'AbortError') {
      qaState.messages.push({ role: 'ai', text: '（已中斷提問）', references: [] });
    } else {
      qaState.messages.push({ role: 'ai', text: `提問失敗：${(/** @type {Error} */ (err)).message}`, references: [], error: true });
    }
  } finally {
    qaState.busy = false;
    qaState.abortCtrl = null;
    if (sendBtn) { sendBtn.disabled = false; sendBtn.textContent = '發問'; }
    saveQaHistory();
    renderQaMessages();
  }
}

/**
 * Render all chat turns inside the Q&A drawer.
 * @returns {void}
 */
function renderQaMessages() {
  const box = document.getElementById('qaDrawerMsgs');
  if (!box) return;
  if (!qaState.messages.length && !qaState.busy) {
    box.innerHTML = '<div class="empty-state small">針對本講或整門課向 Gemini Notebook 發問，多輪追問後可一鍵整理成結構化筆記。</div>';
    return;
  }
  const typingHtml = qaState.busy
    ? '<div class="qa-msg ai qa-typing" aria-live="polite"><span class="qa-typing-dots" aria-hidden="true"><i></i><i></i><i></i></span><span>已連線，正在等待 Gemini Notebook 回應…</span></div>'
    : '';
  box.innerHTML = qaState.messages.map((m, idx) => renderOneQaMessage(m, idx)).join('') + typingHtml;
  box.scrollTop = box.scrollHeight;
}

/**
 * Render a single Q&A message bubble with citation chips and save button.
 * @param {Record<string, any>} msg Message record
 * @param {number} idx Index in qaState.messages
 * @returns {string} HTML string
 */
function renderOneQaMessage(msg, idx) {
  if (msg.role === 'user') return `<div class="qa-msg user">${escHtml(msg.text)}</div>`;
  const cites = (msg.references || []).map((/** @type {Record<string, any>} */ r, /** @type {number} */ rIdx) => (
    `<button type="button" class="qa-cite" data-on-click="jumpToQaCitation(${idx}, ${rIdx})" title="${escHtml(r.cited_text || '')}">[${r.citation_number || rIdx + 1}] 引用片段</button>`
  )).join('');
  const webRefs = (msg.web_references || []).map((/** @type {Record<string, any>} */ w) => (
    `<a class="qa-web-ref" href="${escHtml(w.url || '#')}" target="_blank" rel="noopener">${escHtml(w.title || w.url || '網路來源')}${w.snippet ? `<small>${escHtml(w.snippet)}</small>` : ''}</a>`
  )).join('');
  const saveBtn = msg.error ? '' : `<button type="button" class="btn btn-soft btn-sm" data-on-click="saveSingleQaMessage(${idx})">存為筆記</button>`;
  return `<div class="qa-msg ai"><div>${escHtml(msg.text).replace(/\n/g, '<br>')}</div>${cites ? `<div class="qa-cites">${cites}</div>` : ''}${webRefs ? `<div class="qa-web-refs"><span class="small muted">網路補充參考</span>${webRefs}</div>` : ''}${saveBtn ? `<div class="qa-msg-actions">${saveBtn}</div>` : ''}</div>`;
}

/**
 * Show cited text or jump the PDF reader when clicking a citation chip.
 * @param {number} msgIdx Message index
 * @param {number} refIdx Reference index
 * @returns {void}
 */
function jumpToQaCitation(msgIdx, refIdx) {
  const msg = qaState.messages[msgIdx];
  const ref = msg?.references?.[refIdx];
  if (!ref) return;
  if (typeof window.highlightQaCitationInPdf === 'function' && ref.cited_text) {
    window.highlightQaCitationInPdf(ref.cited_text);
    return;
  }
  const pageMatch = String(ref.cited_text || '').match(/(?:p\.?|page|第)\s*(\d+)/i);
  if (pageMatch && typeof window.jumpToPdfPage === 'function') {
    window.jumpToPdfPage(Number(pageMatch[1]));
    return;
  }
  showToast(ref.cited_text ? `引用內容：${ref.cited_text.slice(0, 140)}` : '已定位引用來源', 'info', 4000);
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && document.getElementById('qaDrawer')?.classList.contains('open') && !visibleOverlays().length) toggleQaDrawer(false);
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'j') {
    e.preventDefault();
    toggleQaDrawer();
  }
});

document.getElementById('qaQuestionInput')?.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendQaQuestion();
  }
});
initQaWebSearchToggle();
