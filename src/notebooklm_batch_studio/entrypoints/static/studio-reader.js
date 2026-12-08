// @ts-check
/* Gemini Notebook 學習工作室 — course material reader (ES module).
   Shows the lecture's own PDF with pdf.js (pages render when scrolled into view) and highlights the
   key points Gemini Notebook picked: each point carries a verbatim quote and page, found in the page's
   text layer and marked in one of three colours by importance. Uses globals from studio-app.js / studio.js:
   currentStudyCourse, activeStudyLectureNo, escHtml, showToast, askConfirm. Quote matching and marking are
   in studio-reader-marks.js; the shared reader state is in studio-reader-state.js. */

import { reader } from '/static/studio-reader-state.js';
import { findQuotePdfPage, highlightPage, norm } from '/static/studio-reader-marks.js';

/** @type {any} pdf.js, imported the first time a PDF opens (SPEC-036 R8: not on every page load). */
let pdfjsLib = null;

/**
 * Import pdf.js once.
 * @returns {Promise<any>} The pdf.js module
 */
async function loadPdfjs() {
  if (!pdfjsLib) {
    const pdfjsUrl = '/static/vendor/pdfjs/pdf.min.mjs';
    pdfjsLib = await import(pdfjsUrl);
    pdfjsLib.GlobalWorkerOptions.workerSrc = '/static/vendor/pdfjs/pdf.worker.min.mjs';
  }
  return pdfjsLib;
}

/**
 * Stop observing pages of the previous document (called when leaving the tab).
 */
function stopReader() {
  if (reader.observer) reader.observer.disconnect();
  if (reader.pageObserver) reader.pageObserver.disconnect();
  reader.token += 1;
}

/**
 * Render the reader toolbar, bookmarks bar, and split layout inside #readerContainer.
 * @param {HTMLElement} box Container element
 * @param {string} code Course code
 * @param {number} no Lecture number
 * @param {string} pdfUrl Source PDF URL
 */
function renderReaderShell(box, code, no, pdfUrl) {
  const st = typeof loadReaderLocal === 'function' ? loadReaderLocal(code, no) : { lastPage: 1 };
  box.innerHTML = `
    <div class="reader-bar">
      <div class="reader-tools">
        <button class="icon-btn" data-on-click="readerZoom(-0.15)" aria-label="縮小"><i class="icon-zoom-out"></i></button>
        <button type="button" class="reader-zoom-pill" id="readerZoomLabel" data-on-click="cycleReaderZoom()" title="點擊切換 小(125%) / 中 / 大(200%)">${Math.round(reader.scale * 100)}%</button>
        <button class="icon-btn" data-on-click="readerZoom(0.15)" aria-label="放大"><i class="icon-zoom-in"></i></button>
        <a class="reader-pill-btn" href="${pdfUrl}" target="_blank" rel="noopener">新分頁開啟</a>
        <button type="button" class="reader-pill-btn" id="readerResumeBtn" data-on-click="jumpToLastReadPage(${jsAttr(code)},${no})">續讀 p.${st.lastPage || 1}</button>
        <div class="bm-pick" id="bmPick">
          <button type="button" class="reader-pill-btn" data-on-click="toggleReaderBookmark(${jsAttr(code)},${no})" title="將目前頁面加入或移除書籤">加書籤</button>
          <button type="button" class="reader-pill-btn" id="bmMenuBtn" data-on-click="toggleBmMenu(event)" aria-haspopup="listbox" aria-expanded="false">書籤 (<span id="bmCount">0</span>) ▾</button>
          <div class="bm-pop" id="bmPop" role="listbox" aria-label="書籤列表"></div>
        </div>
        <button type="button" class="reader-pill-btn" id="readerToggleCommentsBtn" data-on-click="toggleReaderComments(${jsAttr(code)},${no})">收合重點</button>
        <button type="button" class="reader-pill-btn${localStorage.getItem('v05.readerNight') === '1' ? ' on' : ''}" id="readerNightBtn" data-on-click="toggleReaderNightMode()" title="反色護眼閱讀模式">護眼</button>
        <button type="button" class="reader-pill-btn" id="readerFilterBtn" data-on-click="toggleReaderFilterImportant()" title="只顯示有重點、書籤或標記的頁面">只看重點頁</button>
        <button type="button" class="reader-pill-btn" id="readerPencilBtn" data-on-click="toggleReaderPencilMode()" title="切換手寫畫筆（iPad 使用 Apple Pencil 可直接落筆）">手寫畫筆</button>
        <button type="button" class="reader-pill-btn" data-on-click="clearVisiblePagePencil()" title="清除目前頁面的手寫筆跡">清除筆跡</button>
      </div>
      <div class="reader-legend">
        <span class="kp-dot kp-i3"></span>必考核心 <span class="kp-dot kp-i2"></span>重要概念 <span class="kp-dot kp-i1"></span>補充 <span class="kp-dot kp-i4"></span>個人標記 <span class="kp-dot kp-i5"></span>提問引用
      </div>
    </div>
    <div class="reader-layout">
      <aside id="keyPointList" class="kp-list">讀取重點中…</aside>
      <div id="readerSplitter" class="reader-splitter" role="separator" aria-orientation="vertical" title="拖曳調整重點欄與 PDF 寬度"></div>
      <div id="readerPages" class="reader-pages">讀取課件中…</div>
    </div>`;
  if (typeof initReaderSplitter === 'function') initReaderSplitter(code, no);
  if (typeof renderReaderBookmarks === 'function') renderReaderBookmarks(code, no);
  if (typeof hookPdfSelectionHighlight === 'function') hookPdfSelectionHighlight(() => ({ code, no }));
  const pagesEl = document.getElementById('readerPages');
  if (pagesEl && localStorage.getItem('v05.readerNight') === '1') pagesEl.classList.add('night-mode');
  if (typeof hookReaderPinchZoom === 'function') hookReaderPinchZoom(pagesEl, () => reader.scale, readerZoom);
}

/**
 * Open the reader for the selected lecture: PDF pages plus the key-point list.
 * @returns {Promise<void>}
 */
async function loadReader() {
  const box = document.getElementById('readerContainer');
  if (!box || !currentStudyCourse) return;
  if (activeStudyLectureNo === null) {
    box.innerHTML = '<div class="empty-state">講義是一講一份：請先在「課程目錄」選一講。</div>';
    return;
  }
  stopReader();
  const token = reader.token;
  const code = currentStudyCourse.code;
  const no = activeStudyLectureNo;
  const pdfUrl = `/api/courses/${encodeURIComponent(code)}/lectures/${no}/source.pdf`;
  renderReaderShell(box, code, no, pdfUrl);
  loadKeyPoints(code, no);
  try {
    const doc = await (await loadPdfjs()).getDocument(pdfUrl).promise;
    if (token !== reader.token) return;
    reader.doc = doc;
    await layoutPages(token);
  } catch (e) {
    const pagesEl = document.getElementById('readerPages');
    if (pagesEl) {
      pagesEl.innerHTML =
        `<div class="empty-state">讀不到這一講的 PDF：${escHtml((/** @type {Error} */ (e)).message)}<br>（課程資料夾裡的檔案可能被移動或改名了）</div>`;
    }
  }
}

/**
 * Load the saved key points and draw the side list (auto-generates in background when missing).
 * @param {string} code Course code
 * @param {number} no Lecture number
 * @returns {Promise<void>}
 */
async function loadKeyPoints(code, no) {
  const list = document.getElementById('keyPointList');
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(code)}/lectures/${no}/key-points`);
    reader.points = res.ok ? (await res.json()).points || [] : [];
  } catch (e) {
    reader.points = [];
  }
  renderKeyPointList();
  const key = `${code}:${no}`;
  const lec = (currentStudyCourse?.lectures || []).find((/** @type {Record<string, any>} */ item) => item.no === no);
  if (!reader.points.length && !reader.autoTried.has(key) && lec && lec.source_id) {
    reader.autoTried.add(key);
    generateKeyPoints(false, true);
  }
  if (!list) return;
}

/**
 * Draw the key-point list; each item jumps to its page.
 */
function renderKeyPointList() {
  const list = document.getElementById('keyPointList');
  if (!list || !currentStudyCourse || activeStudyLectureNo === null) return;
  const code = currentStudyCourse.code;
  const no = activeStudyLectureNo;
  const userPts = typeof loadReaderLocal === 'function' ? loadReaderLocal(code, no).userHighlights : [];
  /** @type {Array<Record<string, any>>} */
  const allPts = [
    ...reader.points.map((p, i) => ({ ...p, _idx: i, _user: false })),
    ...userPts.map((/** @type {Record<string, any>} */ u) => ({ ...u, _user: true })),
  ].sort((/** @type {Record<string, any>} */ a, /** @type {Record<string, any>} */ b) => (a.page || 999) - (b.page || 999));
  if (!allPts.length) {
    list.innerHTML = `<div class="kp-empty">
        <p>正在自動整理講義重點，或可手動點擊下方按鈕：</p>
        <button class="btn btn-primary" data-on-click="generateKeyPoints(false)">產生重點</button></div>`;
    return;
  }
  list.innerHTML = `<div class="kp-head"><strong class="kp-title"><span class="kp-nowrap">重點與備註</span><span class="kp-nowrap">${allPts.length} 則</span></strong>
      <span class="row kp-head-acts"><button type="button" class="link-btn" id="kpModeBtn" data-on-click="toggleKpViewMode()"><span>顯示</span><span>全部</span></button>
      <button class="link-btn" data-on-click="generateKeyPoints(true)"><span>重新</span><span>產生</span></button></span></div>` +
    allPts.map(p => {
      const click = p._user ? `jumpToReaderPage(${p.page || 1})` : `jumpToPoint(${p._idx})`;
      const idAttr = p._user ? '' : ` id="kpItem-${p._idx}"`;
      const pdfPage = p.foundOn || (p.page && (!reader.doc || p.page <= reader.doc.numPages) ? p.page : 0);
      const del = p._user
        ? `<button type="button" class="kp-del" title="刪除個人標記" data-on-click="event.stopPropagation();deleteUserPdfHighlight(${jsAttr(code)},${no},${jsAttr(p.id)})">✕</button>`
        : '';
      const kpIdx = p._user ? `u_${p.id}` : String(p._idx);
      return `<div class="kp-item kp-i${p.importance || 2}"${idAttr} data-kp-idx="${escHtml(kpIdx)}" data-page="${p.page || 0}" data-pdf-page="${pdfPage}" data-on-click="${click}">
        <span class="kp-page">${p.page ? `p.${p.page}` : '—'}</span>
        <span class="kp-text"><span class="kp-quote">${escHtml(p.quote)}</span>
        ${p.note ? `<span class="kp-note">${escHtml(p.note)}</span>` : ''}</span>${del}</div>`;
    }).join('') +
    '<div class="kp-empty-page" id="kpEmptyPage" hidden>本頁無重點批註（往下捲動或點「顯示全部」）</div>';
  if (typeof syncActivePageComments === 'function') syncActivePageComments(typeof readerCurrentPage === 'number' ? readerCurrentPage : 1);
}

/**
 * Ask Gemini Notebook for the key points (asks the student first unless auto-triggered).
 * @param {boolean} force Ask again even when key points are saved
 * @param {boolean} [auto=false] True when auto-triggered on lecture open
 * @returns {Promise<void>}
 */
async function generateKeyPoints(force, auto = false) {
  if (!auto) {
    const ok = await askConfirm(force
      ? '重新請 Gemini Notebook 挑重點？舊的會被取代，並會用到一次對話額度。'
      : '請 Gemini Notebook 從這份講義挑出重點？會用到一次對話額度，結果會存起來重複使用。', { okLabel: '開始' });
    if (!ok) return;
  }
  const list = document.getElementById('keyPointList');
  if (list) list.innerHTML = '<div class="kp-empty">Gemini Notebook 正在閱讀講義、挑選重點（約 20–60 秒）…</div>';
  const code = currentStudyCourse.code;
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(code)}/lectures/${activeStudyLectureNo}/key-points`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ force }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    reader.points = data.points || [];
    renderKeyPointList();
    document.querySelectorAll('.reader-page[data-rendered="1"]').forEach(page => highlightPage(Number((/** @type {HTMLElement} */ (page)).dataset.page)));
    showToast(`找到 ${reader.points.length} 個重點`, 'success');
    if (typeof loadSideKeypoints === 'function') loadSideKeypoints();
  } catch (e) {
    showToast(`產生重點失敗：${(/** @type {Error} */ (e)).message}`, 'error');
    renderKeyPointList();
  }
}

/**
 * Create one placeholder per page at the right size, then render pages as they scroll into view.
 * @param {number} token Document generation token (stale renders are dropped)
 * @returns {Promise<void>}
 */
async function layoutPages(token) {
  const pages = /** @type {(HTMLElement & { _scrollHooked?: boolean, _resizeObs?: ResizeObserver, _lastWidth?: number }) | null} */ (document.getElementById('readerPages'));
  if (!pages) return;
  pages.innerHTML = '';
  const first = await reader.doc.getPage(1);
  const base = first.getViewport({ scale: 1 });
  const pct = Math.round((reader.scale / 1.25) * 100);
  for (let n = 1; n <= reader.doc.numPages; n++) {
    const page = document.createElement('div');
    page.className = 'reader-page';
    page.id = `readerPage-${n}`;
    page.dataset.page = String(n);
    page.style.aspectRatio = `${base.width} / ${base.height}`;
    page.style.width = reader.scale <= 1.26 ? '100%' : `${pct}%`;
    page.innerHTML = `<span class="reader-page-no">${n} / ${reader.doc.numPages}</span>`;
    pages.appendChild(page);
  }
  _attachReaderObservers(pages, token);
}

/**
 * Attach intersection, scroll, resize, and pencil observers to #readerPages.
 * @param {HTMLElement & { _scrollHooked?: boolean, _resizeObs?: ResizeObserver, _lastWidth?: number }} pages Scroll container
 * @param {number} token Document generation token
 */
function _attachReaderObservers(pages, token) {
  const obs = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      const target = /** @type {HTMLElement} */ (entry.target);
      if (entry.isIntersecting && target.dataset.rendered !== '1') renderPage(Number(target.dataset.page), token);
    });
  }, { root: pages, rootMargin: '600px 0px' });
  reader.observer = obs;
  pages.querySelectorAll('.reader-page').forEach(el => obs.observe(el));
  if (typeof initReaderPencilLayers === 'function' && currentStudyCourse) {
    initReaderPencilLayers(currentStudyCourse.code, activeStudyLectureNo || 1);
  }
  if (typeof syncActivePageComments === 'function' && !pages._scrollHooked) {
    pages._scrollHooked = true;
    pages.addEventListener('scroll', () => requestAnimationFrame(() => syncActivePageComments()), { passive: true });
  }
  watchReaderResize(pages);
  if (typeof updateReaderPageTracking === 'function' && currentStudyCourse && activeStudyLectureNo !== null) {
    const code = currentStudyCourse.code;
    const no = activeStudyLectureNo;
    const pgObs = new IntersectionObserver(entries => {
      const vis = entries.filter(e => e.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio);
      if (vis.length) updateReaderPageTracking(code, no, Number((/** @type {HTMLElement} */ (vis[0].target)).dataset.page));
    }, { root: pages, threshold: [0.35, 0.65] });
    reader.pageObserver = pgObs;
    pages.querySelectorAll('.reader-page').forEach(el => pgObs.observe(el));
  }
}

/**
 * Re-layout PDF pages and textLayer highlights whenever #readerPages width changes (e.g. fullscreen or column resize).
 * @param {HTMLElement & { _resizeObs?: ResizeObserver, _lastWidth?: number }} pages Scroll container element (#readerPages)
 */
function watchReaderResize(pages) {
  if (pages._resizeObs || typeof ResizeObserver !== 'function') return;
  pages._lastWidth = pages.clientWidth;
  /** @type {ReturnType<typeof setTimeout> | number} */
  let timer = 0;
  pages._resizeObs = new ResizeObserver(() => {
    const w = pages.clientWidth;
    if (!w || !reader.doc || Math.abs(w - (pages._lastWidth || 0)) < 6) return;
    pages._lastWidth = w;
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (!reader.doc || !pages.clientWidth) return;
      const frac = pages.scrollHeight > 0 ? pages.scrollTop / pages.scrollHeight : 0;
      layoutPages(++reader.token).then(() => { pages.scrollTop = frac * pages.scrollHeight; });
    }, 120);
  });
  pages._resizeObs.observe(pages);
}

/**
 * Draw one page: canvas plus a selectable text layer, then highlight its key points.
 * @param {number} n Page number
 * @param {number} token Document generation token
 * @returns {Promise<void>}
 */
async function renderPage(n, token) {
  const holder = /** @type {(HTMLElement & { _textDivs?: Array<HTMLElement> }) | null} */ (document.getElementById(`readerPage-${n}`));
  if (!holder || token !== reader.token) return;
  holder.dataset.rendered = '1';
  const page = await reader.doc.getPage(n);
  const cssWidth = holder.clientWidth || 800;
  const unscaled = page.getViewport({ scale: 1 });
  const viewport = page.getViewport({ scale: cssWidth / unscaled.width });
  const ratio = window.devicePixelRatio || 1;
  const canvas = document.createElement('canvas');
  canvas.width = Math.floor(viewport.width * ratio);
  canvas.height = Math.floor(viewport.height * ratio);
  canvas.style.width = '100%';
  const layer = document.createElement('div');
  layer.className = 'textLayer';
  layer.style.setProperty('--scale-factor', String(viewport.scale));
  layer.style.setProperty('--total-scale-factor', String(viewport.scale));
  holder.append(canvas, layer);
  await page.render({
    canvasContext: canvas.getContext('2d'), viewport,
    transform: ratio !== 1 ? [ratio, 0, 0, ratio, 0, 0] : null,
  }).promise;
  const textLayer = new pdfjsLib.TextLayer({ textContentSource: page.streamTextContent(), container: layer, viewport });
  await textLayer.render();
  holder._textDivs = textLayer.textDivs;
  highlightPage(n);
}

/**
 * Scroll to a key point's page and flash its highlight.
 * @param {number} i Key point index
 * @returns {Promise<void>}
 */
async function jumpToPoint(i) {
  const p = reader.points[i];
  const total = reader.doc ? reader.doc.numPages : 1;
  const ref = reader.points.find(pt => pt.foundOn && pt.page);
  const offset = ref ? ref.page - ref.foundOn : 0;
  const guess = p.page ? Math.max(1, Math.min(total, p.page - offset)) : 1;
  const targetPage = p.foundOn || await findQuotePdfPage(p, guess);
  const page = document.getElementById(`readerPage-${targetPage}`);
  const pages = document.getElementById('readerPages');
  if (!page || !pages) return;
  /**
   * Smoothly scroll #readerPages to bring an element into view without shifting the outer page.
   * @param {HTMLElement} el Target page or highlight span
   * @param {boolean} center Whether to vertically center inside #readerPages
   */
  const scrollToEl = (el, center) => {
    const pr = pages.getBoundingClientRect();
    const er = el.getBoundingClientRect();
    const dy = center ? (er.top - pr.top - (pr.height - er.height) / 2) : (er.top - pr.top);
    pages.scrollBy({ top: dy, behavior: 'smooth' });
  };
  let target = /** @type {HTMLElement | null} */ (page.querySelector(`[data-kp="${i}"]`));
  scrollToEl(target || page, !!target);
  for (let tries = 0; tries < 10 && !target; tries++) {
    await new Promise(r => setTimeout(r, 140));
    target = /** @type {HTMLElement | null} */ (page.querySelector(`[data-kp="${i}"]`));
  }
  const els = page.querySelectorAll(`[data-kp="${i}"]`);
  if (els.length) scrollToEl(/** @type {HTMLElement} */ (els[0]), true);
  els.forEach(node => {
    const el = /** @type {HTMLElement} */ (node);
    el.classList.remove('kp-flash');
    void el.offsetWidth;  // restart the animation
    el.classList.add('kp-flash');
  });
}

/**
 * Apply a new PDF zoom scale, persist it, and re-layout pages.
 * @param {number} next Target scale (clamped to 1.25..2.0)
 */
function applyReaderScale(next) {
  reader.scale = Math.min(2.0, Math.max(1.25, Number(next.toFixed(2))));
  try { localStorage.setItem('v05.readerScale', String(reader.scale)); } catch (e) { /* ignore */ }
  const lbl = document.getElementById('readerZoomLabel');
  if (lbl) lbl.textContent = `${Math.round(reader.scale * 100)}%`;
  if (!reader.doc) return;
  stopReader();
  layoutPages(reader.token);
}

/**
 * Change the zoom level and lay the pages out again.
 * @param {number} delta Change in scale (e.g. 0.15)
 */
function readerZoom(delta) { applyReaderScale(reader.scale + delta); }

/**
 * Cycle PDF zoom between Small (125%), Medium (163%), and Large (200%).
 * @returns {void}
 */
function cycleReaderZoom() {
  const minS = 1.25, maxS = 2.0, midS = 1.63, cur = reader.scale;
  applyReaderScale(cur < midS - 0.05 ? midS : (cur < maxS - 0.05 ? maxS : minS));
}

Object.assign(window, { loadReader, stopReader, generateKeyPoints, jumpToPoint, readerZoom, cycleReaderZoom, renderKeyPointList, highlightPage, getReaderDoc: () => reader.doc, normPdfText: norm });
