// @ts-check
/* Gemini Notebook 學習工作室 — the 研讀工作室 workbench and the study pages built around it: item tiles and their
   order / pins / arrangements, moving feature panels into the stage, the three layouts with draggable
   blocks, 本講重點, the overview's continue card, and today's review cards.
   Loaded after studio-player.js (uses the player and the shell helpers).
   Moved out to keep files small (SPEC-030 R8): studio-today.js (the overview greeting, continue card and review cards). */

/* ---------- Workbench: 講義 + 9 outputs, 4 arrangements ---------- */
/* The audio overview is always shown by the player itself, so it is not repeated as a tile */
const BENCH = TOOLS.filter(t => t.id !== 'audio');
/**
 * The pinned workbench items as stored in preferences.
 * @returns {Array<string>} Item ids
 */
function readPins() {
  try { return JSON.parse(load('pins', '["notes","quiz","flash"]')); } catch (e) { return ['notes', 'quiz', 'flash']; }
}
/** @type {Array<string>} */
let pinnedIds = readPins();
const groups = ['輸入理解', '結構提煉', '主動提取'];
let currentTool = 'notes';
const readerContent = $('#readerContent');

$('#benchTiles').innerHTML = BENCH.map(t => `<div class="tile" role="button" tabindex="0" data-tool="${t.id}" data-style="--hue:var(${t.hue})"><span class="tile-name">${t.name}</span><span class="tile-meta" data-meta="${t.id}"></span></div>`).join('') + '<p class="pin-empty">還沒有釘選的項目。請到「設計與自訂 → 學習產出物排列」勾選常用項目。</p>';
$('#benchTiles').insertAdjacentHTML('afterend', '<p class="hint order-hint">拖曳卡片可以調整順序（鍵盤：Alt + 方向鍵），所有排列方式都會跟著這個順序。</p>');
/* Order: users drag tiles to reorder; every arrangement follows the same order */
const DEFAULT_ORDER = BENCH.map(t => t.id);
const DEFAULT_PINS = ['notes', 'notestudio', 'quiz', 'flash'];
/**
 * The user's item order as stored in preferences (the default when the set of items changed).
 * @returns {Array<string>} Item ids
 */
function readOrder() {
  try {
    const o = JSON.parse(load('order', 'null'));
    if (Array.isArray(o) && o.length === DEFAULT_ORDER.length && DEFAULT_ORDER.every(id => o.includes(id))) return o;
  } catch (e) { /* stored value unreadable: use the default */ }
  return [...DEFAULT_ORDER];
}
/** @type {Array<string>} */
let order = readOrder();
$('#triad').innerHTML = groups.map((g, gi) => `<div class="triad-group"><span class="eyebrow">${gi + 1}　${g}</span><div class="chips">${BENCH.filter(t => t.group === gi).map(t => `<button class="chip" data-tool="${t.id}" data-style="--hue:var(${t.hue})">${t.name}</button>`).join('')}</div></div>`).join('');
/**
 * Put tiles and triad chips in the user's order, then refresh the pinned list.
 * @param {boolean} persist Remember the order
 */
function applyOrder(persist = true) {
  const tiles = $('#benchTiles'), empty = $('.pin-empty', tiles);
  order.forEach(id => tiles.insertBefore($(`.tile[data-tool="${id}"]`, tiles), empty));
  $$('#triad .chips').forEach(c => order.forEach(id => { const ch = $(`[data-tool="${id}"]`, c); if (ch) c.append(ch); }));
  renderPins();
  if (persist) save('order', JSON.stringify(order));
}
/**
 * Move one workbench item to a new position in the order (tiles glide there).
 * @param {string} id Item id
 * @param {number} to New index
 */
function moveTool(id, to) {
  const from = order.indexOf(id); if (from < 0 || to < 0 || to >= order.length || from === to) return;
  order.splice(from, 1); order.splice(to, 0, id);
  flip($$('#benchTiles .tile'), () => applyOrder());
}
/** @type {string | null} */
let dragId = null;
const tilesEl = $('#benchTiles');
$$('.tile', tilesEl).forEach(t => { t.draggable = true; });
tilesEl.addEventListener('dragstart', (/** @type {DragEvent} */ e) => { const t = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('.tile')); if (!t) return; dragId = t.dataset.tool || null; t.classList.add('dragging'); if (e.dataTransfer) { e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', dragId || ''); } });
tilesEl.addEventListener('dragover', (/** @type {DragEvent} */ e) => { const t = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('.tile')); if (!t || !dragId) return; e.preventDefault(); $$('.drop-target', tilesEl).forEach(x => x !== t && x.classList.remove('drop-target')); if (t.dataset.tool !== dragId) t.classList.add('drop-target'); });
tilesEl.addEventListener('drop', (/** @type {DragEvent} */ e) => { const t = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('.tile')); e.preventDefault(); if (t && dragId) moveTool(dragId, order.indexOf(t.dataset.tool || '')); });
tilesEl.addEventListener('dragend', () => { dragId = null; $$('.dragging, .drop-target', tilesEl).forEach(x => x.classList.remove('dragging', 'drop-target')); });
tilesEl.addEventListener('keydown', (/** @type {KeyboardEvent} */ e) => {
  const t = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('.tile')); if (!t || !e.altKey) return;
  /** @type {Record<string, number>} */
  const dirs = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 };
  const d = dirs[e.key]; if (!d) return;
  e.preventDefault(); const id = t.dataset.tool || ''; moveTool(id, order.indexOf(id) + d); $(`.tile[data-tool="${id}"]`, tilesEl).focus();
});
/** Apply the pinned set: mark tiles, list the rest as chips, remember the choice. */
function renderPins() {
  $$('#benchTiles .tile').forEach(t => {
    const on = pinnedIds.includes(t.dataset.tool);
    t.classList.toggle('pinned', on);
  });
  const rest = order.map(id => BENCH.find(t => t.id === id)).filter((/** @type {any} */ t) => t && !pinnedIds.includes(t.id));
  $('#moreRow').innerHTML = rest.length ? `<span class="small muted">未釘選　可在「設計與自訂」調整常用項目</span>` + rest.map((/** @type {any} */ t) => `<button class="chip${t.id === currentTool ? ' on' : ''}" data-tool="${t.id}" data-status="${toolStatusKind(t.id)}" data-style="--hue:var(${t.hue})">${t.name}</button>`).join('') : '';
  $('#bench').classList.toggle('no-pins', !BENCH.some(t => pinnedIds.includes(t.id)));
  if (typeof renderCustomPinChips === 'function') renderCustomPinChips();
  save('pins', JSON.stringify(pinnedIds));
}
$('#bench').addEventListener('click', (/** @type {MouseEvent} */ e) => {
  const b = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('[data-tool]')); if (b && b.dataset.tool) selectTool(b.dataset.tool);
});
$('#benchTiles').addEventListener('keydown', (/** @type {KeyboardEvent} */ e) => { const t = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('.tile')); if (t && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); if (t.dataset.tool) selectTool(t.dataset.tool); } });


/* Feature panels are loaded once per lecture; switching items back and forth keeps a quiz in progress */
/** @type {Record<string, string>} */
let loadedFor = {};
/**
 * Run a panel loader unless it already ran for the current course and lecture.
 * @param {string} name Panel name
 * @param {function(): *} fn Loader
 */
function ensureLoaded(name, fn) {
  if (!currentStudyCourse) return;
  const key = `${currentStudyCourse.code}|${activeStudyLectureNo}`;
  if (loadedFor[name] === key) return;
  loadedFor[name] = key;
  fn();
}
/** The reader was asked for while 研讀工作室 was not on screen; open it when the page is shown. */
let readerPending = false;
/** Load the lecture PDF reader (it lives in the notes item, or in its own card in 雙欄). The PDF and
 * pdf.js (1.7 MB) load only while 研讀工作室 is on screen (SPEC-036 R8). */
function ensureReader() {
  if (typeof currentView !== 'undefined' && currentView !== 'studio') { readerPending = true; return; }
  readerPending = false;
  if (typeof loadReader === 'function') ensureLoaded('notes', loadReader);
}
/** Open a reader that waited for 研讀工作室 to be shown. */
function ensurePendingReader() {
  if (readerPending) ensureReader();
}
/** Put every feature panel back in its hidden home (so moving them never destroys their state). */
function parkPanels() {
  $('#readerHome').append(readerContent);
  ['panelQuiz', 'panelFlash', 'panelReports', 'panelTutor', 'panelQaNotes', 'panelNoteStudio'].forEach(id => $('#panelHome').append($('#' + id)));
}
/**
 * Select a workbench item: highlight it in every arrangement and show its panel in the stage.
 * @param {string} id Workbench item id
 */
function selectTool(id) {
  const isSplit = $('#paneStudy').dataset.layout === 'split';
  currentTool = id;
  const t = TOOLS.find(x => x.id === id) || TOOLS[0];
  $$('#bench [data-tool]').forEach(b => b.classList.toggle('on', b.dataset.tool === id));
  const st = $('#benchStage'), sp = $('#splitStage'), rh = $('#readerHome');
  parkPanels();
  st.innerHTML = '';
  if (sp) sp.innerHTML = '';
  if (isSplit) {
    // in 雙欄 the notes have their own card on the left
    renderSplitStage(id, t);
  } else {
    rh.hidden = false;
    if (sp) sp.hidden = true;
    st.hidden = false;
    st.style.setProperty('--hue', `var(${t.hue})`);
    if (id === 'notes') { st.append(readerContent); ensureReader(); }
    else { st.append($('#' + (/** @type {Record<string, string>} */ (PANEL_FOR))[id])); loadToolPanel(id); }
    st.style.animation = 'none'; void st.offsetWidth; st.style.animation = '';
  }
  const rptGroups = /** @type {Record<string, Array<string>>} */ (REPORT_GROUPS);
  if (rptGroups[id]) currentReportGroup = rptGroups[id];
  // the report viewer is shared: show this item's output again when coming back from another report item
  if (rptGroups[id] && loadedFor.reportShown !== id) { loadedFor.reportShown = id; loadReportInViewer(rptGroups[id][0]); }
  if (currentStudyCourse && typeof rememberPlace === 'function') rememberPlace({ tab: (/** @type {Record<string, string>} */ (TAB_FOR))[id] });
  renderPins();
  requestAnimationFrame(refreshThumbs);
}

/**
 * Render the selected workbench tool inside the left-hand #readerCard in 雙欄 layout.
 * @param {string} id Workbench item id
 * @param {{name: string, hue: string}} t Tool descriptor
 */
function renderSplitStage(id, t) {
  const st = $('#benchStage'), sp = $('#splitStage'), rh = $('#readerHome');
  st.hidden = true;
  if (id === 'notes') {
    rh.hidden = false;
    if (sp) sp.hidden = true;
    ensureReader();
    return;
  }
  rh.hidden = true;
  sp.hidden = false;
  sp.style.setProperty('--hue', `var(${t.hue})`);
  const head = Object.assign(document.createElement('div'), { className: 'card-head split-stage-head' });
  const title = document.createElement('span');
  title.className = 'eyebrow';
  title.textContent = `${typeof lectureName === 'function' ? lectureName(activeStudyLectureNo) : ''}　${t.name}`.trim();
  head.appendChild(title);
  sp.append(head, $('#' + (/** @type {Record<string, string>} */ (PANEL_FOR))[id]));
  loadToolPanel(id);
}

/**
 * Load the data for a non-notes workbench tool panel.
 * @param {string} id Workbench item id
 */
function loadToolPanel(id) {
  if (id === 'quiz') ensureLoaded('quiz', () => loadQuizForChapter(null));
  else if (id === 'flash') ensureLoaded('flash', loadFlashcardsViewer);
  else if (id === 'tutor') ensureLoaded('tutor', loadTutor);
  else if (id === 'qa_notes') ensureLoaded('qa_notes', loadCourseNotes);
  else if (id === 'notestudio') ensureLoaded('notestudio', loadStudyNoteStudioPanel);
}
/**
 * Return status kind ('done' | 'running' | 'queued' | 'missing') for a workbench item.
 * @param {string} id Workbench item id
 * @returns {string} Status kind
 */
function toolStatusKind(id) {
  if (typeof currentStudyCourse === 'undefined' || !currentStudyCourse) return 'done';
  if (id === 'notes') return activeStudyLectureNo === null ? 'missing' : 'done';
  if (id === 'tutor' || id === 'qa_notes' || id === 'notestudio') return 'done';
  const lec = activeStudyLectureNo;
  const wanted = ((/** @type {Record<string, Array<string>>} */ (TOOL_TYPES))[id] || []).map(t => (lec === null ? `course_${t}` : t));
  const jobs = (currentStudyCourse.jobs || []).filter((/** @type {Record<string, any>} */ j) => wanted.includes(j.artifact_type) && (lec === null ? j.lecture_no === null : j.lecture_no === lec));
  if (jobs.some((/** @type {Record<string, any>} */ j) => ['done', 'needs_review'].includes(j.status))) return 'done';
  if (jobs.some((/** @type {Record<string, any>} */ j) => j.status === 'running')) return 'running';
  if (jobs.some((/** @type {Record<string, any>} */ j) => ['pending', 'quota_wait'].includes(j.status))) return 'queued';
  return 'missing';
}

/** Write each item's status (generated, queued, missing) under its name and update gray-out state. */
function updateToolMeta() {
  $$('[data-meta]').forEach(el => { el.textContent = toolMeta(el.dataset.meta); });
  $$('#bench [data-tool]').forEach(el => { el.setAttribute('data-status', toolStatusKind(el.dataset.tool)); });
}

/**
 * Called whenever the current lecture changes: titles, item status, key points, audio and the open panel.
 */
function onLectureChanged() {
  loadedFor = {};
  const course = currentStudyCourse, no = activeStudyLectureNo;
  $('#crumbs').innerHTML = course
    ? `課程　/　${escHtml(course.code)} ${escHtml(course.name)}　/　<b>${lectureName(no)}${no !== null ? '　' + escHtml(lectureTopic(no)) : ''}</b>`
    : '課程';
  if (typeof syncStudyLectureSwitcher === 'function') syncStudyLectureSwitcher();
  $('#readerEyebrow').textContent = `${lectureName(no)}　講義`;
  updateToolMeta();
  loadSideKeypoints();
  loadLectureAudio();
  if ($('#paneStudy').dataset.layout === 'split') ensureReader();
  selectTool(currentTool === 'notes' && $('#paneStudy').dataset.layout === 'split' ? 'report' : currentTool);
}

/**
 * Called after the course data changes (a quiz saved, a course switched): refresh what shows numbers.
 */
function onStudyDataChanged() {
  updateToolMeta();
  renderContinue();
}

/* ---------- 本講重點: the key points of the lecture; a click opens the notes at that sentence ---------- */
/** @type {Array<any>} */
let sidePoints = [];
/** Load and list the current lecture's key points (most important first). */
async function loadSideKeypoints() {
  const box = $('#sideKeypoints');
  const course = currentStudyCourse, no = activeStudyLectureNo;
  if (!course) { box.innerHTML = ''; return; }
  if (no === null) { box.innerHTML = '<p class="small muted">整門課沒有單一講義。選一講後，這裡會列出它的重點。</p>'; return; }
  box.innerHTML = '<p class="loading-line">讀取重點中…</p>';
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(course.code)}/lectures/${no}/key-points`);
    sidePoints = res.ok ? (await res.json()).points || [] : [];
  } catch (e) {
    sidePoints = [];
  }
  if (activeStudyLectureNo !== no) return;
  if (!sidePoints.length) {
    box.innerHTML = '<p class="small muted" data-style="margin-bottom:12px">還沒有重點。請 Gemini Notebook 從講義挑出重點，並在課件上標出原文（只會問一次）。</p><button class="btn btn-soft" data-on-click="openNotesAndGenerate()">產生重點</button>';
    return;
  }
  const ranked = sidePoints.map((p, i) => ({ ...p, i })).sort((a, b) => b.importance - a.importance || a.i - b.i).slice(0, 8);
  box.innerHTML = `<ul class="keypoints">${ranked.map(p => `<li data-point="${p.i}"><span>${escHtml(p.note || p.quote)}</span></li>`).join('')}</ul>`;
}
/**
 * Open the notes and wait until the PDF pages exist, then run a callback.
 * @param {function(): void} then Called when the reader is ready (or after 6 seconds)
 */
function openNotes(then) {
  selectTool('notes');
  const t0 = performance.now();
  /**
   * Check every 150 ms whether the PDF pages exist; then (or after 6 seconds) run the callback.
   */
  const wait = () => {
    if ($('#readerPage-1') || performance.now() - t0 > 6000) { then(); return; }
    setTimeout(wait, 150);
  };
  wait();
}
/** Open the notes and ask Gemini Notebook for the key points. */
function openNotesAndGenerate() {
  openNotes(() => { generateKeyPoints(false).then(() => loadSideKeypoints()); });
}
$('#sideKeypoints').addEventListener('click', (/** @type {MouseEvent} */ e) => {
  const li = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('li[data-point]')); if (!li) return;
  const i = +(li.dataset.point || 0);
  openNotes(() => jumpToPoint(i));
});

/** Place the study parts for the chosen layout: 主舞台 (stage) or 雙欄 (split). */
/* Each layout remembers where its blocks are (users drag the handle on top of a block) */
/** @type {Record<string, {main: Array<string>, side: Array<string>}>} */
const BLOCK_DEFAULTS = {
  stage: { main: ['bench'], side: ['playerCard', 'sideInfo'] },
  split: { main: ['readerCard'], side: ['playerCard', 'bench'] },
  stack: { main: ['playerCard', 'bench'], side: [] },
};
/**
 * The remembered block arrangement for a layout, falling back to its default.
 * @param {string} v Layout: stage | split | stack
 * @returns {{main: Array<string>, side: Array<string>}} Block ids per column
 */
function blocksFor(v) {
  const def = BLOCK_DEFAULTS[v], ids = [...def.main, ...def.side].sort().join();
  try { const b = JSON.parse(load('blocks.' + v, 'null')); if (b && [...b.main, ...b.side].sort().join() === ids) return b; } catch (e) {}
  return { main: [...def.main], side: [...def.side] };
}
/**
 * Place the study blocks for a layout (主舞台, 雙欄 or 上下) and refresh the columns and the open item.
 * @param {string} v Layout: stage | split | stack
 */
function applyLayout(v) {
  if (v === 'stage') v = 'split';
  const main = $('#studyMain'), side = $('#studySide'), parts = $('#studyParts'), ps = $('#paneStudy');
  ps.dataset.layout = v;
  const b = blocksFor(v);
  $$('.blk').forEach(el => parts.append(el));
  b.main.forEach(id => main.append($('#' + id)));
  b.side.forEach(id => side.append($('#' + id)));
  ps.classList.toggle('side-empty', v !== 'stack' && b.side.length === 0);
  $('#benchTitle').textContent = v === 'split' ? '學習產出物' : '講義與學習產出物';
  selectTool(currentTool || 'notes');
  renderPins();
  applyColumns($('#paneStudy'));
  if (typeof switchStudySidePane === 'function') switchStudySidePane();
  updateMini();
  requestAnimationFrame(() => { sizeCanvases(); refreshThumbs(); updateSticky(); });
}
/* Block drag and drop between and within columns */
/** @type {string | null} */
let dragBlk = null;
document.addEventListener('dragstart', e => {
  const target = /** @type {Element | null} */ (e.target);
  const g = target?.closest && target.closest('.blk-grip'); if (!g) return;
  const blk = g.closest('.blk'); if (!blk) return;
  dragBlk = blk.id; blk.classList.add('blk-dragging');
  if (e.dataTransfer) { e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', blk.id); }
  try { e.dataTransfer?.setDragImage(blk, 40, 20); } catch (err) {}
});
/**
 * Which block the pointer is above (insert before it), or null for the end of the column.
 * @param {HTMLElement} col Column element
 * @param {number} y Pointer y position
 * @returns {HTMLElement|null} Block to insert before
 */
function blockBefore(col, y) {
  return $$(':scope > .blk', col).filter(b => b.id !== dragBlk).find(b => { const r = b.getBoundingClientRect(); return y < r.top + r.height / 2; }) || null;
}
/**
 * Move a block to a column (before another block, or at the end) and remember it for this layout.
 * @param {string} id Block id
 * @param {boolean} toSide True for the right column
 * @param {string|null} beforeId Block to insert before (null = end)
 */
function moveBlock(id, toSide, beforeId) {
  const v = $('#paneStudy').dataset.layout, b = blocksFor(v);
  b.main = b.main.filter((/** @type {string} */ x) => x !== id); b.side = b.side.filter((/** @type {string} */ x) => x !== id);
  const target = toSide ? b.side : b.main;
  target.splice(beforeId && target.includes(beforeId) ? target.indexOf(beforeId) : target.length, 0, id);
  if (!b.main.length) b.main = b.side.splice(0, 1);
  save('blocks.' + v, JSON.stringify(b));
  flip($$('.blk'), () => applyLayout(v));
}
$$('#studyMain, #studySide').forEach(col => {
  col.addEventListener('dragover', (/** @type {DragEvent} */ e) => {
    if (!dragBlk) return; e.preventDefault();
    $$('.drop-before, .drop-end').forEach(x => x.classList.remove('drop-before', 'drop-end'));
    const before = blockBefore(col, e.clientY);
    if (before) before.classList.add('drop-before'); else col.classList.add('drop-end');
  });
  col.addEventListener('drop', (/** @type {DragEvent} */ e) => {
    if (!dragBlk) return; e.preventDefault();
    const before = blockBefore(col, e.clientY);
    moveBlock(dragBlk, col.id === 'studySide', before && before.id); notify('已移動區塊');
  });
});
document.addEventListener('dragend', () => { dragBlk = null; $$('.blk-dragging, .drop-before, .drop-end').forEach(x => x.classList.remove('blk-dragging', 'drop-before', 'drop-end')); });

/** Sticky columns only while they fit the window, so nothing needs an inner scrollbar. */
function updateSticky() {
  $$('.study-side, .queue > .side-col').forEach(el => { el.classList.remove('no-stick'); el.classList.toggle('no-stick', el.offsetHeight > innerHeight - 32); });
}
window.addEventListener('resize', updateSticky);
new ResizeObserver(updateSticky).observe($('#studySide'));

/* ---------- 研讀總覽: greeting, today's choices, the continue card ---------- */
tickClock();
setInterval(tickClock, 15000);
$('#goalOptions').addEventListener('click', (/** @type {MouseEvent} */ e) => {
  const b = /** @type {HTMLElement | null} */ ((/** @type {Element | null} */ (e.target))?.closest('button')); if (!b) return;
  $$('#goalOptions button').forEach(x => x.classList.toggle('on', x === b));
  save('goal', b.dataset.goal);
});
// today only: the habit itself is changed in 設計與自訂 → 專注習慣
$('#focusRange').addEventListener('input', (/** @type {Event} */ e) => {
  const val = (/** @type {HTMLInputElement} */ (e.target)).value;
  $('#focusMin').textContent = val;
  save('focusToday', JSON.stringify({ date: new Date().toDateString(), min: parseInt(val, 10) }));
  if (typeof renderPomo === 'function' && !pomo.total) renderPomo();
});

/* ---------- 今日學習卡 (弱點複習) and the review boxes ---------- */
/** @type {Array<Record<string, any>>} */
let deck = [];
let deckIdx = 0;
$('#reviewDeck').addEventListener('click', async (/** @type {MouseEvent} */ e) => {
  const card = $('#reviewFlash');
  const target = /** @type {Element | null} */ (e.target);
  if (target?.closest('#reviewFlash')) { card.classList.toggle('flipped'); return; }
  const btn = /** @type {HTMLElement | null} */ (target?.closest('.fc-rate')); if (!btn || !card) return;
  const remembered = btn.dataset.rate === '1', c = deck[deckIdx];
  $$('.fc-rate').forEach(b => { b.disabled = true; });
  await rateCard(/** @type {{front: string, back: string}} */ (c), remembered, c.lecture_no ?? null);
  announce(remembered ? '記得，下次間隔拉長' : '已標為忘記，10 分鐘後再出現');
  /**
   * Show the next due card, rising in.
   */
  const next = () => { deckIdx += 1; renderReviewDeck(); const n = $('#reviewFlash'); if (n && !lowMotion()) { n.classList.add('card-in'); setTimeout(() => n.classList.remove('card-in'), 520); } };
  if (lowMotion()) next(); else { card.classList.add(remembered ? 'out-right' : 'out-left'); setTimeout(next, 420); }
});
