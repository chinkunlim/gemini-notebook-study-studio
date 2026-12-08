// @ts-check
/* Gemini Notebook 學習工作室 — Cramming Mode ("臨時抱佛腳"):
   1. Weak-first / red-yellow-green lecture switcher filter
   2. Multi-lecture scoped cram report & sprint quiz generation
   3. Cross-lecture unresolved mistakes + high-priority QA notes rapid review
   4. Time-budget pacing & 1.5x continuous audio playlist across selected lectures
   Moved out to keep files small (SPEC-030 R8): studio-layout-guides.js (the layout guide overlay). */

let cramModeActive = false;
/** @type {Record<string, any> | null} */
let cramPackCache = null;
/** @type {Array<Record<string, any>>} */
let cramAudioQueue = [];
let cramAudioHooked = false;

/**
 * Toggle Cramming Mode on/off, updating the lecture dropdown and cram panel.
 * @returns {Promise<void>} Resolves when cram pack is loaded if active
 */
async function toggleCramMode() {
  cramModeActive = !cramModeActive;
  const btn = document.getElementById('cramModeBtn');
  const state = document.getElementById('cramModeState');
  const panel = document.getElementById('cramPanel');
  if (btn) {
    btn.classList.toggle('is-active', cramModeActive);
    btn.setAttribute('aria-pressed', String(cramModeActive));
  }
  if (state) state.textContent = cramModeActive ? 'ON' : 'OFF';
  if (panel) panel.hidden = !cramModeActive;
  if (cramModeActive) await refreshCramPack();
  else if (typeof syncStudyLectureSwitcher === 'function') syncStudyLectureSwitcher();
}

/**
 * Read checked lecture numbers from the cram lecture picker (empty = all).
 * @returns {Array<number>} Sorted selected lecture numbers
 */
function selectedCramLectures() {
  return [...document.querySelectorAll('.cram-lec-pick:checked')].map(el => Number((/** @type {HTMLInputElement} */ (el)).value)).sort((a, b) => a - b);
}

/**
 * Fetch GET /api/courses/{code}/study/cram-pack and render panel + ranked dropdown.
 * @returns {Promise<void>} Resolves when rendered
 */
async function refreshCramPack() {
  const course = typeof currentStudyCourse !== 'undefined' ? currentStudyCourse : null;
  if (!course) return;
  const lecs = selectedCramLectures();
  const hours = Number((/** @type {HTMLInputElement | null} */ (document.getElementById('cramHoursInput')))?.value) || 2;
  const qs = `hours=${encodeURIComponent(hours)}${lecs.length ? `&lectures=${lecs.join(',')}` : ''}`;
  try {
    const res = await fetch(`/api/courses/${course.code}/study/cram-pack?${qs}`);
    if (!res.ok) throw new Error(res.statusText || `HTTP ${res.status}`);
    cramPackCache = await res.json();
    if (cramPackCache) {
      renderCramPanel(cramPackCache, lecs);
      applyCramLectureFilter(cramPackCache);
    }
  } catch (err) {
    const body = document.getElementById('cramPanelBody');
    const msg = (/** @type {Error} */ (err)).message;
    if (body) {
      body.innerHTML = `<div class="empty-state">無法載入考前急救包（${escHtml(msg)}）` +
        `<br><button type="button" class="btn btn-soft btn-sm" data-on-click="refreshCramPack()">重新載入</button></div>`;
    }
    showToast(`載入考前急救包失敗：${msg}`, 'error');
  }
}

/**
 * Re-populate #studyLectureSelect ordered by cram urgency with red/yellow/green badges.
 * @param {Record<string, any>} pack Cram pack payload
 * @returns {void}
 */
function applyCramLectureFilter(pack) {
  const select = /** @type {HTMLSelectElement | null} */ (document.getElementById('studyLectureSelect'));
  if (!select || !cramModeActive) return;
  const onlyWeak = (/** @type {HTMLInputElement | null} */ (document.getElementById('cramOnlyWeakToggle')))?.checked;
  const rows = (pack.lectures || []).filter((/** @type {Record<string, any>} */ l) => !onlyWeak || l.level !== 'strong');
  const opts = ['<option value="all">急救總覽</option>'];
  rows.forEach((/** @type {Record<string, any>} */ l) => {
    const icon = l.level === 'strong' ? '' : (l.mistake_count > 0 || (l.percent !== null && l.percent < 50) ? '' : '');
    const mem = l.percent === null ? '未練' : `${l.percent}%`;
    const err = l.mistake_count ? `・${l.mistake_count}錯` : '';
    opts.push(`<option value="${l.no}">${icon} L${pad2(l.no)} ${escHtml(l.topic)} (${mem}${err})</option>`);
  });
  select.innerHTML = opts.join('');
  renderLecturePopover();
}

/**
 * Render the cramming control panel: pacing, lecture checkboxes, mistakes, and priority notes.
 * @param {Record<string, any>} pack Cram pack payload from backend
 * @param {Array<number>} checkedNos Previously checked lecture numbers
 * @returns {void}
 */
function renderCramPanel(pack, checkedNos) {
  const body = document.getElementById('cramPanelBody');
  if (!body) return;
  const exam = pack.days_until_exam !== null && pack.days_until_exam !== undefined
    ? `距離考試還有 <b>${pack.days_until_exam}</b> 天` : '未設考試日期';
  const checks = (pack.lectures || []).map((/** @type {Record<string, any>} */ l) => {
    const on = !checkedNos.length || checkedNos.includes(l.no) ? 'checked' : '';
    const icon = l.level === 'strong' ? '' : '️';
    return `<label class="cbox"><input type="checkbox" class="cram-lec-pick" value="${l.no}" ${on} data-on-change="refreshCramPack()">${icon} L${pad2(l.no)} (${l.recommended_minutes}分)</label>`;
  }).join('');
  body.innerHTML = `<div class="small" data-style="margin-bottom:8px">${exam}・已按「低記憶＋多錯題」排好優先順序：</div>
    <div class="checks" data-style="margin-bottom:10px">${checks || '<span class="muted">尚無講次</span>'}</div>
    <div class="grid-2" data-style="gap:12px"><div>${renderCramMistakes(pack.mistakes || [])}</div>
    <div>${renderCramNotes(pack.high_priority_notes || [])}</div></div>`;
}

/**
 * Render cross-lecture unresolved mistakes list for rapid cram review.
 * @param {Array<Record<string, any>>} mistakes Unresolved mistakes across selected lectures
 * @returns {string} HTML string
 */
function renderCramMistakes(mistakes) {
  if (!mistakes.length) return '<p class="small muted">勾選章節目前沒有未解決錯題 </p>';
  const items = mistakes.slice(0, 12).map(m => {
    const ans = m.choices && m.choices[m.correct_index] ? m.choices[m.correct_index] : `#${m.correct_index}`;
    return `<li data-style="margin-bottom:6px"><span class="badge">L${pad2(m.lecture_no || 0)}</span> ${escHtml(m.question_text)}
      <details class="small muted"><summary data-style="cursor:pointer">看正解</summary>${escHtml(ans)}</details></li>`;
  }).join('');
  return `<div class="field-label">未掌握錯題 (${mistakes.length})</div><ul class="small" data-style="padding-left:18px;margin:0">${items}</ul>`;
}

/**
 * Render high-priority QA notes across selected lectures.
 * @param {Array<Record<string, any>>} notes Saved QA notes sorted by importance
 * @returns {string} HTML string
 */
function renderCramNotes(notes) {
  if (!notes.length) return '<p class="small muted">勾選章節尚無高優先問答筆記。</p>';
  const items = notes.slice(0, 10).map(n => {
    const scope = n.lecture_no ? `L${pad2(n.lecture_no)}` : '全課';
    return `<li data-style="margin-bottom:6px"><span class="badge">${scope} ★${n.importance || 1}</span> <b>${escHtml(n.question || n.title || '')}</b>
      <div class="muted">${escHtml((n.answer_markdown || '').slice(0, 110))}…</div></li>`;
  }).join('');
  return `<div class="field-label">重點問答筆記 (${notes.length})</div><ul class="small" data-style="padding-left:18px;margin:0">${items}</ul>`;
}

/**
 * Generate a scoped cram report or sprint quiz for the checked cram lectures.
 * @param {string} kind 'custom_report' or 'quiz'
 * @returns {Promise<void>} Resolves when generation request completes
 */
async function generateCramBundle(kind) {
  const course = typeof currentStudyCourse !== 'undefined' ? currentStudyCourse : null;
  if (!course || !cramPackCache) return;
  const picked = new Set(selectedCramLectures());
  const sids = (cramPackCache.lectures || [])
    .filter((/** @type {Record<string, any>} */ l) => (!picked.size || picked.has(l.no)) && l.source_id).map((/** @type {Record<string, any>} */ l) => l.source_id);
  if (!sids.length) { showToast('勾選的章節尚未上傳至 Gemini Notebook', 'error'); return; }
  const label = kind === 'quiz' ? '考前衝刺測驗' : '考前高頻重點濃縮報告';
  const prompt = kind === 'quiz'
    ? '針對以上章節出考前衝刺高頻考題，聚焦易混淆觀念與計算陷阱。'
    : '請彙整以上指定章節的考前必背定義、公式比較、常見陷阱與高頻考點速覽表。';
  if (typeof triggerScopedGenerate === 'function') {
    showToast(`正在生成「${label}」…`, 'info', 2000);
    await triggerScopedGenerate(course.code, kind, sids, prompt);
  }
}

/**
 * Queue and play audio overviews at 1.5x speed across selected cram lectures.
 * @returns {void}
 */
function playCramAudioQueue() {
  const course = typeof currentStudyCourse !== 'undefined' ? currentStudyCourse : null;
  const audioEl = /** @type {HTMLAudioElement | null} */ (document.getElementById('portalAudio'));
  if (!course || !audioEl || !cramPackCache) return;
  const picked = new Set(selectedCramLectures());
  const targets = (cramPackCache.lectures || []).filter((/** @type {Record<string, any>} */ l) => !picked.size || picked.has(l.no)).map((/** @type {Record<string, any>} */ l) => l.no);
  const jobs = (course.jobs || []).filter((/** @type {Record<string, any>} */ j) => j.artifact_type === 'audio' && j.status === 'done' && j.output_path);
  cramAudioQueue = targets.map((/** @type {number} */ no) => jobs.find((/** @type {Record<string, any>} */ j) => j.lecture_no === no)).filter(Boolean);
  if (!cramAudioQueue.length) { showToast('勾選的章節目前沒有已完成的語音摘要', 'info'); return; }
  if (!cramAudioHooked) {
    cramAudioHooked = true;
    audioEl.addEventListener('ended', () => { if (cramAudioQueue.length) playNextCramAudio(course.code, audioEl); });
  }
  playNextCramAudio(course.code, audioEl);
}

/**
 * Pop and play the next audio job in cramAudioQueue at 1.5x playback speed.
 * @param {string} code Course code
 * @param {HTMLAudioElement} audioEl Portal audio element
 * @returns {void}
 */
function playNextCramAudio(code, audioEl) {
  const job = cramAudioQueue.shift();
  if (!job) return;
  audioEl.src = `/api/artifacts/${code}/download/${encodeURIComponent(job.output_path)}`;
  audioEl.playbackRate = 1.5;
  audioEl.play().catch(() => {});
  showToast(`1.5× 急救連播：L${pad2(job.lecture_no || 0)}（剩餘 ${cramAudioQueue.length} 講）`, 'info', 2400);
}

let layoutGuidesHooked = false;

document.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === 'g') {
    e.preventDefault();
    toggleLayoutGuides();
  }
});

/**
 * Sync the warm-paper custom lecture popover UI from #studyLectureSelect options.
 * @returns {void}
 */
function renderLecturePopover() {
  const select = /** @type {HTMLSelectElement | null} */ (document.getElementById('studyLectureSelect'));
  const pop = document.getElementById('lecPop');
  const label = document.getElementById('lecPickLabel');
  if (!select || !pop || !label) return;
  const opts = [...select.options];
  const active = opts.find(o => o.value === select.value) || opts[0];
  label.textContent = active ? active.textContent : '選擇講次…';
  pop.innerHTML = opts.map(o => {
    const on = o.value === select.value ? ' on' : '';
    return `<button type="button" class="lec-pop-item${on}" role="option" aria-selected="${o.value === select.value}" data-val="${escHtml(o.value)}">${escHtml(o.textContent)}</button>`;
  }).join('');
  pop.querySelectorAll('.lec-pop-item').forEach(btn => {
    btn.addEventListener('click', () => {
      select.value = (/** @type {HTMLElement} */ (btn)).dataset.val || '';
      document.getElementById('lecPick')?.classList.remove('open');
      document.getElementById('lecPickBtn')?.setAttribute('aria-expanded', 'false');
      renderLecturePopover();
      if (typeof jumpToStudyLecture === 'function') jumpToStudyLecture(select.value);
    });
  });
}

document.getElementById('lecPickBtn')?.addEventListener('click', e => {
  e.stopPropagation();
  const wrap = document.getElementById('lecPick');
  if (!wrap) return;
  const open = wrap.classList.toggle('open');
  (/** @type {HTMLElement} */ (e.currentTarget)).setAttribute('aria-expanded', String(open));
});

document.addEventListener('click', e => {
  const wrap = document.getElementById('lecPick');
  if (wrap && !wrap.contains(/** @type {Node | null} */ (e.target))) {
    wrap.classList.remove('open');
    document.getElementById('lecPickBtn')?.setAttribute('aria-expanded', 'false');
  }
});

// Prevent background page scrolling while lecture or course dropdown menu is open. (Handled by CSS overscroll-behavior: contain)

/**
 * Toggle collapse/expand of the study right column via the existing col-toggle button.
 * @returns {void}
 */
function toggleStudySideCollapse() {
  const tg = /** @type {HTMLElement | null} */ (document.querySelector('#paneStudy > .col-resizer .col-toggle'));
  if (tg) tg.click();
}

/**
 * Attach vertical collapse/expand chevron buttons to right-column study cards.
 * @returns {void}
 */
function initSideCardCollapses() {
  ['playerCard', 'sideInfo', 'bench', 'myCoursesCard', 'courseLecturesCard'].forEach(id => {
    const card = document.getElementById(id);
    const head = card && !card.dataset.collapseHooked && card.querySelector(':scope > .card-head, :scope > .player-controls, :scope > .bench-head');
    if (!head) return;
    card.dataset.collapseHooked = '1';
    const btn = Object.assign(document.createElement('button'), { type: 'button', className: 'card-collapse-btn', title: '收合 / 展開此區塊', innerHTML: '<i class="icon-chevron-up"></i>' });
    btn.setAttribute('aria-expanded', 'true');
    btn.addEventListener('click', () => {
      const collapsed = card.classList.toggle('is-collapsed');
      btn.setAttribute('aria-expanded', String(!collapsed));
      btn.innerHTML = collapsed ? '<i class="icon-chevron-down"></i>' : '<i class="icon-chevron-up"></i>';
    });
    const existingRow = head.querySelector(':scope > .card-title-row');
    const title = head.querySelector(':scope > h2, :scope > .h2');
    if (existingRow) existingRow.appendChild(btn);
    else if (id === 'bench' && title) {
      const row = Object.assign(document.createElement('div'), { className: 'card-title-row' });
      head.insertBefore(row, title); row.append(title, btn);
    } else head.appendChild(btn);
  });
}

/**
 * Dynamically size #paneStudy to fit available browser viewport height (adapts to Safari/Chrome bars and fullscreen).
 * @returns {void}
 */
function updateStudyViewportHeight() {
  const pane = document.getElementById('paneStudy');
  if (!pane || pane.hidden || (pane.dataset.layout !== 'split' && pane.dataset.layout !== 'stack')) return;
  const h = (window.visualViewport && window.visualViewport.height) || window.innerHeight;
  pane.style.setProperty('--study-h', `${Math.max(460, Math.floor(h - 24))}px`);
}

/**
 * Return true if an inner scroller under target can scroll further in direction dir (1=down, -1=up).
 * @param {EventTarget|null} target Wheel event target
 * @param {number} dir Scroll direction (1 or -1)
 * @returns {boolean}
 */
function canInnerScroll(target, dir) {
  const sel = '.kp-list.kp-all-mode, #readerPages, .bench-body, .bench-stage > .panel, .side-catalog-host, .study-side';
  for (let el = target instanceof Element ? target.closest(sel) : null; el; el = el.parentElement?.closest(sel) || null) {
    if (el.scrollHeight > el.clientHeight + 1 && (dir > 0 ? el.scrollTop + el.clientHeight < el.scrollHeight - 1 : el.scrollTop > 1)) return true;
  }
  return false;
}

/**
 * Scroll outer page down until #paneStudy sticks at 12px top margin before scrolling inner PDF/bench.
 * Clamps #paneStudy top at 12px across reader, side-column, and scrollbar scrolling while #view-studio.on.
 * @returns {void}
 */
function initStudyStickyWheel() {
  const pane = document.getElementById('paneStudy'), host = document.getElementById('app') || pane;
  if (!pane || !host || pane.dataset.stickyWheelHooked) return;
  pane.dataset.stickyWheelHooked = '1';
  host.addEventListener('wheel', (/** @type {WheelEvent} */ e) => {
    const target = pane.dataset.layout === 'split' ? pane : (pane.dataset.layout === 'stack' ? document.querySelector('#bench .bench-stage') : null);
    if (!target || !document.getElementById('view-studio')?.classList.contains('on') || pane.hidden || e.ctrlKey) return;
    if (document.querySelector('.lec-pop.open, .bm-pick.open')) return;
    if (e.target instanceof Element && e.target.closest('dialog[open], .qa-drawer.open, .focus-pop.open, .speed-menu.open, .disc-pop.open')) return;
    const top = target.getBoundingClientRect().top;
    if (e.deltaY > 0) {
      if (top > 13) { e.preventDefault(); window.scrollBy(0, Math.min(e.deltaY, top - 12)); }
      else if (!canInnerScroll(e.target, 1)) e.preventDefault();
      return;
    }
    if (e.deltaY < 0 && !canInnerScroll(e.target, -1) && window.scrollY > 0) { e.preventDefault(); window.scrollBy(0, e.deltaY); }
  }, { passive: false });
}

/**
 * Switch the right column of #paneStudy between study tools and course catalog without hiding #readerCard.
 * @param {string} [v] Target pane ('study' or 'courses'); defaults to the chosen segment
 * @returns {void}
 */
function switchStudySidePane(v) {
  const mode = v || (/** @type {HTMLElement | null} */ (document.querySelector('[data-seg="studioPane"] .on')))?.dataset.value || 'study';
  const study = document.getElementById('paneStudy'), courses = document.getElementById('paneCourses'), side = document.getElementById('studySide');
  let host = document.getElementById('sideCatalogHost');
  if (study && side && study.dataset.layout === 'split') {
    if (!host) { host = Object.assign(document.createElement('div'), { id: 'sideCatalogHost', className: 'side-catalog-host' }); side.appendChild(host); }
    if (courses && !host.children.length) Array.from(courses.children).forEach(ch => host?.appendChild(ch));
    if (courses) courses.hidden = true;
    study.hidden = false;
    study.dataset.sideMode = mode;
    if (mode === 'courses' && study.classList.contains('side-collapsed')) (/** @type {HTMLElement | null} */ (study.querySelector(':scope > .col-resizer .col-toggle')))?.click();
  } else {
    if (courses && host && host.children.length) Array.from(host.children).forEach(ch => courses.appendChild(ch));
    if (study) { delete study.dataset.sideMode; study.hidden = mode !== 'study'; }
    if (courses) courses.hidden = mode !== 'courses';
  }
  if (typeof updateMini === 'function') updateMini();
  if (typeof sizeCanvases === 'function') requestAnimationFrame(sizeCanvases);
}

initSideCardCollapses(); initStudyStickyWheel(); updateStudyViewportHeight();
['load', 'resize'].forEach(ev => window.addEventListener(ev, updateStudyViewportHeight));
window.visualViewport?.addEventListener('resize', updateStudyViewportHeight);
['fullscreenchange', 'webkitfullscreenchange'].forEach(ev => document.addEventListener(ev, () => { setTimeout(updateStudyViewportHeight, 60); setTimeout(updateStudyViewportHeight, 360); }));
document.addEventListener('click', () => setTimeout(updateStudyViewportHeight, 60));
const _studyPaneObs = document.getElementById('paneStudy');
if (_studyPaneObs && typeof MutationObserver === 'function') new MutationObserver(updateStudyViewportHeight).observe(_studyPaneObs, { attributes: true, attributeFilter: ['hidden', 'data-layout'] });
