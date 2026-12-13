// @ts-check
/* Gemini Notebook 學習工作室 — v05 shell, part 1 (SPEC-009, ADR-008): workbench item data, segmented
   controls and the Dock indicator, the floating expand button, choices, motion helpers, page navigation
   with the flying record, and progress rings. Preferences live in studio-prefs.js (loaded just before).
   The shell continues in studio-player.js, studio-bench.js and studio-start.js (which starts the page);
   feature functions come from the scripts loaded before. */

addEventListener('pagehide', () => flushPrefs(true));
/**
 * Read a preference (name used by the feature scripts).
 * @param {string} key Preference name without the "v05." prefix
 * @param {string} fallback Value when nothing is stored
 * @returns {string} Stored value or the fallback
 */
function prefLoad(key, fallback) { return load(key, fallback); }
/**
 * Store a preference (name used by the feature scripts).
 * @param {string} key Preference name without the "v05." prefix
 * @param {*} value Value to store (kept as text)
 */
function prefSave(key, value) { save(key, value); }

/**
 * First element matching a selector.
 * @param {string} s CSS selector
 * @param {ParentNode} [r] Where to search (the document by default)
 * @returns {any} Element
 */
const $ = (s, r = document) => r.querySelector(s);
/**
 * Every element matching a selector, as an array.
 * @param {string} s CSS selector
 * @param {ParentNode} [r] Where to search (the document by default)
 * @returns {Array<any>} Elements
 */
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement;
const darkMQ = matchMedia('(prefers-color-scheme: dark)');
let modePref = 'auto';
darkMQ.addEventListener('change', () => { if (modePref === 'auto') handlers.mode('auto'); });

/* ---------- Workbench items: 講義 + the outputs + the tutor (audio is the player itself) ---------- */
const TOOLS = [
  { id: 'notes', name: '講義', group: 0, hue: '--accent' },
  { id: 'video', name: '影片摘要', group: 0, hue: '--h-video' },
  { id: 'site', name: '學習網頁', group: 0, hue: '--h-infographic' },
  { id: 'report', name: '報告', group: 0, hue: '--h-report' },
  { id: 'notestudio', name: 'NoteStudio 筆記', group: 0, hue: '--h-report' },
  { id: 'mindmap', name: '心智圖', group: 1, hue: '--h-mindmap' },
  { id: 'infographic', name: '資訊圖表', group: 1, hue: '--h-infographic' },
  { id: 'slides', name: '簡報', group: 1, hue: '--h-slides' },
  { id: 'table', name: '資料表', group: 1, hue: '--h-table' },
  { id: 'quiz', name: '測驗', group: 2, hue: '--h-quiz' },
  { id: 'flash', name: '學習卡', group: 2, hue: '--h-flash' },
  { id: 'tutor', name: 'AI 家教', group: 2, hue: '--primary' },
  { id: 'qa_notes', name: '問答筆記', group: 2, hue: '--accent' },
];
/** Artifact types behind each workbench item (lecture names; course_ is added for the whole course). */
const TOOL_TYPES = {
  video: ['video'], site: ['learning_site'], report: ['study_guide', 'reports_study_guide', 'reports_concept_explanation', 'reports_briefing', 'reports_blog_post'],
  mindmap: ['mind_map'], infographic: ['infographic'], slides: ['slide_deck'], table: ['data_table'],
  quiz: ['quiz_1', 'quiz_2', 'quiz_3', 'quiz_academic', 'quiz_concept', 'mock_exam'], flash: ['flashcards'],
};
/** Report viewer kinds (REPORT_KINDS in studio-app.js) offered by each item. */
const REPORT_GROUPS = { report: ['guide', 'concept', 'briefing', 'blog'], video: ['video'], site: ['site'], mindmap: ['mindmap'], infographic: ['infographic'], slides: ['slides'], table: ['table'] };
/** Feature panel node for each item (notes uses the reader). */
const PANEL_FOR = { quiz: 'panelQuiz', flash: 'panelFlash', tutor: 'panelTutor', qa_notes: 'panelQaNotes', notestudio: 'panelNoteStudio', video: 'panelReports', site: 'panelReports', report: 'panelReports', mindmap: 'panelReports', infographic: 'panelReports', slides: 'panelReports', table: 'panelReports' };
/** Older tab names (used by rememberPlace / resumePlace) for each item. */
const TAB_FOR = { notes: 'reader', quiz: 'quiz', flash: 'flashcards', tutor: 'tutor', qa_notes: 'qa_notes', notestudio: 'notestudio', video: 'reports', site: 'reports', report: 'reports', mindmap: 'reports', infographic: 'reports', slides: 'reports', table: 'reports' };

/**
 * One-line status of an item for the current lecture, e.g. "已生成 v2" or "尚未生成".
 * @param {string} id Workbench item id
 * @returns {string} Status text
 */
function toolMeta(id) {
  if (!currentStudyCourse) return '';
  const lec = activeStudyLectureNo;
  if (id === 'notes') return lec === null ? '請先選一講' : '講義 PDF 與重點';
  if (id === 'tutor') return '用問題引導你想通';
  if (id === 'qa_notes') return '提問與階層標籤筆記庫';
  if (id === 'notestudio') return '模組化學習筆記與 PDF';
  const wanted = (/** @type {Record<string, Array<string>>} */ (TOOL_TYPES))[id].map(t => (lec === null ? `course_${t}` : t));
  const jobs = (currentStudyCourse.jobs || []).filter((/** @type {Record<string, any>} */ j) => wanted.includes(j.artifact_type) && (lec === null ? j.lecture_no === null : j.lecture_no === lec));
  const done = jobs.filter((/** @type {Record<string, any>} */ j) => ['done', 'needs_review'].includes(j.status));
  if (done.length) {
    if (id === 'quiz') return `${new Set(done.map((/** @type {Record<string, any>} */ j) => j.artifact_type)).size} 份可作答`;
    const v = Math.max(...done.map((/** @type {Record<string, any>} */ j) => j.version || 1));
    return `已生成${v > 1 ? `　·　第 ${v} 版` : ''}`;
  }
  if (jobs.some((/** @type {Record<string, any>} */ j) => j.status === 'running')) return '生成中';
  if (jobs.some((/** @type {Record<string, any>} */ j) => ['pending', 'quota_wait'].includes(j.status))) return '排隊中';
  return '尚未生成';
}
/* ---------- Sliding thumbs (segmented controls + Dock pill) ---------- */
/**
 * Move a sliding thumb onto the active button of its segmented control.
 * @param {HTMLElement} thumb Thumb element
 * @param {HTMLElement} active Active button
 */
function placeThumb(thumb, active) {
  if (!thumb || !active || !active.offsetWidth) return;
  thumb.style.width = active.offsetWidth + 'px';
  thumb.style.height = active.offsetHeight + 'px';
  thumb.style.transform = `translate(${active.offsetLeft}px, ${active.offsetTop}px)`;
}
/** Place the selection tab on the active Dock item (page or 設計與自訂), reaching the Dock edge. */
/* Indicator: one piece made of the notch (a rounded tab in the page colour reaching from the Dock edge to the
   active icon, blended into the edge with fillets) and the green circle behind that icon. The icons never move;
   the whole piece slides to the active item. Local coordinates: u runs along the Dock edge, v points out of the
   Dock (v < 0 is inside). */
const IND = { f: 16, band: 56, N: 10, M: 24 };
/**
 * Points on a circle from angle a0 to a1 (degrees) in n segments.
 * @param {Array<number>} center Circle centre [cu, cv] in Dock-local coordinates
 * @param {number} r Radius
 * @param {Array<number>} arc Arc range [a0, a1, n] (degrees and segment count)
 * @returns {Array<Array<number>>} Points
 */
function arcPts(center, r, arc) {
  const [cu, cv] = center, [a0, a1, n] = arc;
  /** @type {Array<Array<number>>} */
  const out = [];
  for (let i = 0; i <= n; i++) { const a = (a0 + (a1 - a0) * i / n) * Math.PI / 180; out.push([cu + r * Math.cos(a), cv + r * Math.sin(a)]); }
  return out;
}
/**
 * Expanded indicator shape: a band reaching into the Dock (rounded far end), blended into the edge.
 * @param {number} L Band length
 * @returns {Array<Array<number>>} Points
 */
function bandShape(L) {
  const { band, f, N, M } = IND, r = band / 2;
  return [...arcPts([-(r + f), -f], f, [90, 0, N]), [-r, -f], ...arcPts([0, -(L - r)], r, [180, 360, M - 3]), [r, -f], ...arcPts([r + f, -f], f, [180, 90, N])];
}
/** Place the selection indicator (notch + circle, one piece) on the active Dock item; the icons stay still. */
function placeDockPill() {
  const ind = $('#dockPill'), dock = $('.dock'), active = $('.dock .dock-btn.on');
  $$('.dock .dock-btn').forEach(b => { b.style.transform = ''; });
  if (!active || !active.offsetWidth || !dock.offsetWidth) { ind.style.opacity = '0'; return; }
  ind.style.opacity = '1';
  const horizontal = getComputedStyle(dock).flexDirection === 'row';
  let x = 0, y = 0, el = active;
  while (el && el !== dock) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; }
  const iconCx = x + 24, iconCy = y + active.offsetHeight / 2, W = dock.offsetWidth, r = IND.band / 2;
  // the tab's rounded end is centred on the icon, so the circle and the notch always line up
  const pts = bandShape(horizontal ? iconCy + r : W - iconCx + r);
  pts.push([pts[pts.length - 1][0], 4], [pts[0][0], 4]);
  const mapFn = horizontal ? (/** @type {Array<number>} */ p) => [p[0], -p[1]] : (/** @type {Array<number>} */ p) => [W + p[1], p[0]];
  const dStr = 'M' + pts.map(p => mapFn(p).map(n => n.toFixed(1)).join(' ')).join(' L') + ' Z';
  const path = $('.ind-path', ind);
  path.style.d = `path("${dStr}")`; path.setAttribute('d', dStr);
  $('.ind-dot', ind).style.transform = horizontal ? `translate(-24px, ${iconCy - 24}px)` : `translate(${iconCx - 24}px, -24px)`;
  ind.style.transform = horizontal ? `translateX(${x + active.offsetWidth / 2}px)` : `translateY(${iconCy}px)`;
}
/**
 * Expand or collapse the Dock (labels shown when expanded); the indicator follows every frame.
 * @param {boolean} on True to expand
 * @param {boolean} persist Remember the choice
 */
function setDockX(on, persist = true) {
  $('#app').classList.toggle('dock-x', on);
  const b = $('#btnDockX'); b.setAttribute('aria-label', on ? '收合側欄' : '展開側欄');
  $('i', b).className = on ? 'icon-panel-left-close' : 'icon-panel-left-open';
  $('.tip', b).textContent = on ? '收合側欄' : '展開側欄';
  if (persist) save('dockX', on);
  const ind = $('#dockPill'), dock = $('.dock'), t0 = performance.now();
  ind.classList.add('live'); dock.classList.add('live');
  /**
   * Step Dock pill animation until the 700ms transition finishes.
   * @param {number} now Timestamp in ms
   */
  const loop = (/** @type {number} */ now) => {
    placeDockPill();
    if (now - t0 < 700) requestAnimationFrame(loop);
    else { ind.classList.remove('live'); dock.classList.remove('live'); refreshThumbs(); sizeCanvases(); }
  };
  requestAnimationFrame(loop);
}
$('#btnDockX').addEventListener('click', () => setDockX(!$('#app').classList.contains('dock-x')));
document.addEventListener('fullscreenchange', () => requestAnimationFrame(refreshThumbs));
/* Floating expand button */
/** @type {HTMLElement | null} */
let fabTarget = null;
/** Show the floating button when the visible page has a collapsed right column (wide screens only). */
function updateFab() {
  const fab = $('#sideFab'), view = $('.view.on');
  const wide = $('#app').offsetWidth > 1000 && !$('#app').classList.contains('focus');
  fabTarget = wide && view ? $$('.resizable.side-collapsed', view).find(e => !e.hidden && e.offsetParent) || null : null;
  fab.classList.toggle('show', !!fabTarget);
  if (fabTarget) placeFab();
}
/**
 * Corner position of the floating expand button inside the visible app area (24px from the edges, clear of the Dock).
 * @param {{h: string, v: string}} c Corner: h left/right, v top/bottom
 * @returns {{x: number, y: number}} Position
 */
function fabCorner(c) {
  const r = $('#app').getBoundingClientRect(), m = 24, size = 52, dockW = $('.dock').offsetWidth;
  const top = Math.max(r.top, 0) + m, bottom = Math.min(r.bottom, innerHeight) - m - size;
  return { x: c.h === 'left' ? r.left + dockW + m : r.right - m - size, y: c.v === 'top' ? top : bottom };
}
/** Put the floating button in its remembered corner (bottom right by default). */
function placeFab() {
  let c; try { c = JSON.parse(load('fabCorner', 'null')); } catch (e) { c = null; }
  const p = fabCorner(c || { h: 'right', v: 'bottom' }), fab = $('#sideFab');
  fab.style.left = p.x + 'px'; fab.style.top = p.y + 'px';
}
(() => {
  const fab = $('#sideFab');
  /** @type {{x: number, y: number, l: number, t: number} | null} */
  let start = null;
  let moved = false;
  fab.addEventListener('pointerdown', (/** @type {PointerEvent} */ e) => { start = { x: e.clientX, y: e.clientY, l: fab.offsetLeft, t: fab.offsetTop }; moved = false; fab.setPointerCapture(e.pointerId); });
  fab.addEventListener('pointermove', (/** @type {PointerEvent} */ e) => {
    if (!start) return;
    const dx = e.clientX - start.x, dy = e.clientY - start.y;
    if (!moved && Math.hypot(dx, dy) < 5) return;
    moved = true; fab.classList.add('dragging');
    fab.style.left = (start.l + dx) + 'px'; fab.style.top = (start.t + dy) + 'px';
  });
  fab.addEventListener('pointerup', () => {
    if (!start) return;
    if (moved) {
      // let go: glide into the nearest corner and remember it
      const r = $('#app').getBoundingClientRect(), cx = fab.offsetLeft + 26, cy = fab.offsetTop + 26;
      const midY = (Math.max(r.top, 0) + Math.min(r.bottom, innerHeight)) / 2;
      save('fabCorner', JSON.stringify({ h: cx < (r.left + r.right) / 2 ? 'left' : 'right', v: cy < midY ? 'top' : 'bottom' }));
      fab.classList.add('snapping'); placeFab(); setTimeout(() => fab.classList.remove('snapping'), 480);
    } else if (fabTarget) {
      $(':scope > .col-resizer .col-toggle', fabTarget).click();
    }
    start = null; fab.classList.remove('dragging');
  });
  addEventListener('scroll', () => fabTarget && placeFab(), { passive: true });
  addEventListener('resize', () => fabTarget && placeFab());
})();
/** Segmented controls behave as radio groups for assistive technology. */
function ariaSegs() {
  $$('.seg').forEach(seg => {
    seg.setAttribute('role', 'radiogroup');
    $$('button', seg).forEach(b => { b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', b.classList.contains('on')); b.tabIndex = b.classList.contains('on') ? 0 : -1; });
  });
}
/**
 * Re-place every sliding thumb, the Dock indicator and the floating button (after layout changes).
 */
function refreshThumbs() {
  ariaSegs();
  updateFab();
  $$('.seg').forEach(seg => placeThumb($('.seg-thumb', seg), $('button.on', seg)));
  placeDockPill();
}
$$('.seg').forEach(seg => {
  const t = document.createElement('span'); t.className = 'seg-thumb'; seg.prepend(t);
  seg.addEventListener('click', (/** @type {MouseEvent} */ e) => {
    const b = (/** @type {Element | null} */ (e.target))?.closest('button'); if (!b) return;
    setChoice(seg.dataset.seg, b.dataset.value || '');
  });
});
new ResizeObserver(() => refreshThumbs()).observe(document.body);


/* ---------- One place that applies every choice (keeps segs, cards and state in sync) ---------- */
/** @type {Record<string, Function>} */
const handlers = {
  pace: (/** @type {string} */ v) => { $('#view-overview').dataset.pace = v; },
  mode: (/** @type {string} */ v) => { modePref = v; root.dataset.mode = v === 'auto' ? (darkMQ.matches ? 'dark' : 'light') : v; vizColors(); },
  palette: (/** @type {string} */ v) => { root.dataset.palette = PALETTES.some((/** @type {Record<string, any>} */ p) => p.id === v) || customPalettes.some((/** @type {Record<string, any>} */ p) => p.id === v) ? v : 'forest'; vizColors(); },
  style: (/** @type {string} */ v) => {
    root.dataset.style = v;
    if (v === 'practice' && load('arr', null) === null) setChoice('arr', 'pinned', false);
    if (typeof renderFontControls === 'function') renderFontControls();  // 預設 pairing follows the style
  },
  arr: (/** @type {string} */ v) => { $('#bench').dataset.arr = v; },
  skin: (/** @type {string} */ v) => setSkin(v),
  speed: (/** @type {string} */ v) => {
    player.speed = parseFloat(v); audio.playbackRate = player.speed;
    $('#speedBtn').textContent = v + '×'; $('#dpSpeed').textContent = v + '×';
    $$('#speedMenu button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  },
  layout: (/** @type {string} */ v) => applyLayout(v),
  studioPane: (/** @type {string} */ v) => switchStudySidePane(v),
  reviewTab: (/** @type {string} */ v) => { $('#reviewMistakes').hidden = v !== 'mistakes'; $('#reviewCards').hidden = v !== 'cards'; },
  courseFilter: (/** @type {string} */ v) => {
    if (window.StudioStore) window.StudioStore.patch({ courseFilter: v });
    if (typeof renderCourseDirectory === 'function') renderCourseDirectory();
  },
};
const persisted = ['pace', 'mode', 'palette', 'style', 'arr', 'skin', 'speed', 'layout', 'courseFilter'];
/* The current design is the default; everything the user changes is remembered and can be restored in one click */
/** @type {Record<string, string>} */
const DEFAULTS = { palette: 'forest', mode: 'auto', style: 'flow', arr: 'matrix', pace: 'relax', speed: '1', skin: 'vinyl', layout: 'split', courseFilter: 'all' };
/** @type {Record<string, number>} */
const COL_DEFAULTS = { stage: 28, split: 50, queue: 36, courses: 46, review: 50, reviewCards: 50 };
/** @type {Record<string, string>} */
const COL_LABELS = { queue: '進行中', courses: '課程內容', review: '題目詳解', reviewCards: '複習盒' };
/**
 * Apply a choice everywhere: segmented controls, option cards and state.
 * @param {string} name Choice name, e.g. layout, palette, speed
 * @param {string} value Chosen value
 * @param {boolean} persist Remember it (only for the persisted choices)
 */
function setChoice(name, value, persist = true) {
  $$(`.seg[data-seg="${name}"] button`).forEach(b => b.classList.toggle('on', b.dataset.value === value));
  $$(`.opt-cards[data-opt="${name}"] .opt-card`).forEach(b => b.classList.toggle('on', b.dataset.value === value));
  if (persist && persisted.includes(name)) save(name, value);
  (handlers[name] || (() => {}))(value);
  requestAnimationFrame(refreshThumbs);
}
$$('.opt-cards[data-opt]').forEach(g => g.addEventListener('click', (/** @type {MouseEvent} */ e) => {
  const c = (/** @type {Element | null} */ (e.target))?.closest('.opt-card'); if (c) setChoice(g.dataset.opt, (/** @type {HTMLElement} */ (c)).dataset.value || '');
}));

/* ---------- Motion helpers ---------- */
/** True when the user asked for less motion (system setting or 頁面動態 off). */
const lowMotion = () => root.dataset.motion === 'reduced' || matchMedia('(prefers-reduced-motion: reduce)').matches;
/**
 * Announce a short message to screen readers without showing anything.
 * @param {string} msg Message
 */
function announce(msg) { const el = $('#srLive'); el.textContent = ''; setTimeout(() => { el.textContent = msg; }, 30); }
/**
 * FLIP: let elements glide from their old place to the new one after `mutate` rearranges them.
 * @param {Array<HTMLElement>} els Elements that may move
 * @param {function(): void} mutate Change that moves them
 */
function flip(els, mutate) {
  if (lowMotion()) { mutate(); return; }
  const before = new Map(els.map(e => [e, e.getBoundingClientRect()]));
  mutate();
  els.forEach(e => {
    const a = before.get(e), b = e.getBoundingClientRect();
    if (!a || !b.width) return;
    const dx = a.left - b.left, dy = a.top - b.top;
    if (!dx && !dy) return;
    e.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], { duration: 450, easing: 'cubic-bezier(.22, 1, .36, 1)' });
  });
}
/** Count the overview numbers up from zero, once per visit. */

/**
 * Short confirmation message (same look as every other toast).
 * @param {string} msg Message
 */
function notify(msg) { showToast(msg, 'success', 2400); }

/* Navigation & flying-record helpers live in studio-nav.js (loaded right after this file). */
$$('.dock-btn[data-view]').forEach(b => b.addEventListener('click', () => go(b.dataset.view)));
$('#brandHome').addEventListener('click', () => go('overview'));
$('#btnCustom').addEventListener('click', () => go('custom'));
$('#dockAvatar').addEventListener('click', () => go('custom'));

/**
 * Open a study "tab" by its older name (used by the plan, resume card, memory card and quiz results).
 * @param {string} tab today | reader | audio | quiz | mistakes | flashcards | reports | tutor
 */
function switchStudyTab(tab) {
  if (tab === 'today') { go('overview'); return; }
  if (tab === 'mistakes') { go('review'); setChoice('reviewTab', 'mistakes', false); return; }
  if (currentView !== 'studio') go('studio');
  setChoice('studioPane', 'study', false);
  if (tab === 'audio') {
    const ps = $('#paneStudy');
    if (ps.classList.contains('side-collapsed') && $('#playerCard').parentElement === $('#studySide')) $(':scope > .col-resizer .col-toggle', ps).click();
    requestAnimationFrame(() => $('#playerCard').scrollIntoView({ behavior: lowMotion() ? 'auto' : 'smooth', block: 'center' }));
    return;
  }
  /** @type {Record<string, string>} */
  const map = { reader: 'notes', quiz: 'quiz', flashcards: 'flash', reports: 'report', tutor: 'tutor', qa_notes: 'qa_notes' };
  selectTool(map[tab] || 'notes');
}

/** Go back to the overview and close every dialog (the title link). */
function goHome() {
  visibleOverlays().forEach(el => { el.style.display = 'none'; });
  go('overview');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

/* ---------- Progress rings fill on entry, then stay still ---------- */
/**
 * Fill the progress rings in a page from zero to their value (then they stay still).
 * @param {ParentNode} scope Where the rings are
 */
function animateRings(scope) {
  $$('.ring, .big-ring', scope).forEach(r => {
    const c = $('.fg', r), rad = +c.getAttribute('r'), len = 2 * Math.PI * rad;
    c.style.strokeDasharray = len; c.style.strokeDashoffset = len;
    requestAnimationFrame(() => requestAnimationFrame(() => { c.style.strokeDashoffset = len * (1 - (+r.dataset.p) / 100); }));
  });
}
