// @ts-check
/* studio-layout-guides.js — layout guide overlay for checking the page layout: draw labelled boxes, highlight and copy an element's path (split from studio-cram.js, SPEC-030 R8). */

/**
 * Build a concise selector label for a DOM element (tag#id.firstClass).
 * @param {Element} el Target DOM element
 * @returns {string} Readable element label
 */
function guideLabelFor(el) {
  const tag = el.tagName.toLowerCase();
  const id = el.id ? `#${el.id}` : '';
  const cls = typeof el.className === 'string'
    ? el.className.trim().split(/\s+/).filter(Boolean).slice(0, 2).map(c => `.${c}`).join('')
    : '';
  return `${tag}${id}${cls}`;
}

/**
 * Check whether an element belongs to the active page and is visibly rendered in the viewport.
 * @param {Element} el Candidate DOM element
 * @returns {boolean} True when visible on the active view
 */
function isGuideElementVisible(el) {
  if (el.closest('#layoutGuideHud,#layoutGuideLayer,.view:not(.on),[hidden],dialog:not([open]),.qa-drawer:not(.open),.focus-pop:not(.open),.speed-menu:not(.open)')) return false;
  if (el.closest('.cp-pop') && !el.closest('.course-pick.open')) return false;
  if (el.closest('.lec-pop') && !el.closest('.lec-pick.open')) return false;
  const st = getComputedStyle(el);
  if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) < 0.05) return false;
  const r = el.getBoundingClientRect();
  return r.width > 6 && r.height > 6 && r.bottom > 0 && r.top < window.innerHeight && r.right > 0 && r.left < window.innerWidth;
}

/**
 * Render detailed bounding boxes and top-left element labels when Layout Guides are active.
 * @returns {void}
 */
function renderLayoutGuides() {
  const app = document.getElementById('app');
  if (!app || !app.classList.contains('layout-guides')) return;
  let layer = document.getElementById('layoutGuideLayer');
  if (!layer) {
    layer = document.createElement('div');
    layer.id = 'layoutGuideLayer';
    layer.className = 'layout-guide-layer';
    app.appendChild(layer);
  }
  const sel = '.dock,.topbar,.subbar,.resizable,.col,.gutter,.card,#cramPanel,.seg,.study-lec-switch,.reader-bar,.split-stage-head,.panel-head,.reader-layout,#keyPointList,#readerPages,#splitStage,#reportContentContainer,.report-frame,#quizContainer,#quizPager,#quizActionBar,#flashcardsViewerContainer,#tutorContainer,#qaNotesContainer,.empty-state,button,select,input,.tile,.dock-btn';
  const els = [...document.querySelectorAll(sel)].filter(isGuideElementVisible);
  /** @type {Record<string, string>} */
  const colors = { button: '#db2777', select: '#9333ea', input: '#9333ea', aside: '#2563eb', header: '#e11d48', article: '#0284c7' };
  /** @type {Array<{x: number, y: number}>} */
  const placed = [];
  layer.innerHTML = els.map(el => {
    const r = el.getBoundingClientRect();
    const c = colors[el.tagName.toLowerCase()] || (el.classList.contains('gutter') ? '#e11d48' : '#0f766e');
    let ty = 0;
    while (placed.some(p => Math.abs(p.x - r.left) < 110 && Math.abs(p.y - (r.top + ty)) < 14)) ty += 14;
    placed.push({ x: r.left, y: r.top + ty });
    const label = guideLabelFor(el);
    const fullPath = guideFullPathFor(el);
    return `<div class="lg-box" data-label="${escHtml(label)}" data-full-path="${escHtml(fullPath)}" data-style="left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;border-color:${c}">
      <span class="lg-tag" data-style="background:${c};top:${ty}px">${escHtml(label)}</span></div>`;
  }).join('');
}

/**
 * Toggle visual layout guide outlines and element labels across the app (Cmd/Ctrl+Shift+G).
 * @returns {void}
 */
function toggleLayoutGuides() {
  const app = document.getElementById('app');
  if (!app) return;
  const on = app.classList.toggle('layout-guides');
  document.getElementById('btnLayoutGuides')?.classList.toggle('on', on);
  let hud = document.getElementById('layoutGuideHud');
  if (!hud) {
    hud = document.createElement('div');
    hud.id = 'layoutGuideHud';
    hud.className = 'layout-guide-hud';
    app.appendChild(hud);
  }
  const vp = guideViewportBucket();
  hud.innerHTML = `<span>參考線｜點擊框線複製完整路徑（${escHtml(vp)} ${window.innerWidth}×${window.innerHeight}）</span>
    <button type="button" class="btn btn-ghost btn-sm" id="btnTuneMode" data-style="color:#fff;padding:1px 8px" data-on-click="toggleLayoutTuneMode()">拖曳微調</button>
    <button type="button" class="btn btn-ghost btn-sm" data-style="color:#fff;padding:1px 8px" data-on-click="toggleLayoutGuides()">關閉</button>`;
  if (!layoutGuidesHooked) {
    layoutGuidesHooked = true;
    window.addEventListener('resize', () => requestAnimationFrame(renderLayoutGuides));
    document.addEventListener('scroll', () => requestAnimationFrame(renderLayoutGuides), true);
    document.addEventListener('click', copyGuideLabelAt, true);
    document.addEventListener('click', () => setTimeout(renderLayoutGuides, 80), true);
    document.addEventListener('mousemove', e => highlightGuideAt(e.clientX, e.clientY));
  }
  if (on) renderLayoutGuides();
}

/**
 * Highlight layout guide boxes whose bounds contain the pointer coordinates.
 * @param {number} x Viewport X coordinate
 * @param {number} y Viewport Y coordinate
 * @returns {void}
 */
function highlightGuideAt(x, y) {
  const layer = document.getElementById('layoutGuideLayer');
  if (!layer || !document.getElementById('app')?.classList.contains('layout-guides')) return;
  layer.querySelectorAll('.lg-box').forEach(box => {
    const r = box.getBoundingClientRect();
    box.classList.toggle('is-hover', x >= r.left && x <= r.right && y >= r.top && y <= r.bottom);
  });
}

/**
 * Copy the innermost layout guide box label at the clicked coordinates to clipboard.
 * @param {MouseEvent} e Click event
 * @returns {void}
 */
function copyGuideLabelAt(e) {
  const app = document.getElementById('app');
  const layer = document.getElementById('layoutGuideLayer');
  if (!app?.classList.contains('layout-guides') || !layer) return;
  const target = /** @type {Element | null} */ (e.target);
  if (target?.closest('#layoutGuideHud, #btnLayoutGuides')) return;
  const hits = [...layer.querySelectorAll('.lg-box')].map(b => /** @type {HTMLElement} */ (b)).filter(box => {
    const r = box.getBoundingClientRect();
    return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
  });
  if (!hits.length) return;
  hits.sort((a, b) => (a.offsetWidth * a.offsetHeight) - (b.offsetWidth * b.offsetHeight));
  const fullPath = hits[0].dataset.fullPath || hits[0].dataset.label || '';
  if (!fullPath) return;
  e.preventDefault();
  e.stopPropagation();
  if (navigator.clipboard?.writeText) navigator.clipboard.writeText(fullPath).catch(() => {});
  showToast(`已複製完整路徑：${fullPath}`, 'info', 2600);
}
