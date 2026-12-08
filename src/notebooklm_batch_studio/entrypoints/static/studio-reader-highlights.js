// @ts-check
/* studio-reader-highlights.js — highlights in the course material reader: your own PDF highlights, the selection action menu, and jumping to Q&A citations (split from studio-reader-notes.js, SPEC-030 R8). */

/**
 * Add a user highlight + comment from selected PDF text and refresh highlights + list.
 * @param {string} code Course code
 * @param {number} no Lecture number
 * @param {number} page Page number
 * @param {string} quote Selected text
 * @returns {Promise<void>}
 */
async function saveUserPdfHighlight(code, no, page, quote) {
  const note = await askText('為這段文字加上備註（可留空）：', { okLabel: '加入標記' });
  if (note === null) return;
  const st = loadReaderLocal(code, no);
  const item = { id: `u_${Date.now()}`, page, quote: quote.slice(0, 220), note: note.trim(), importance: 4 };
  saveReaderLocal(code, no, { userHighlights: [...st.userHighlights, item] });
  if (typeof renderKeyPointList === 'function') renderKeyPointList();
  if (typeof highlightPage === 'function') highlightPage(page);
  if (typeof showToast === 'function') showToast('已加入個人標記與備註', 'success', 1800);
}

/**
 * Delete a saved user highlight by id and refresh the reader.
 * @param {string} code Course code
 * @param {number} no Lecture number
 * @param {string} id User highlight id
 * @returns {void}
 */
function deleteUserPdfHighlight(code, no, id) {
  const st = loadReaderLocal(code, no);
  saveReaderLocal(code, no, { userHighlights: st.userHighlights.filter((/** @type {Record<string, any>} */ h) => h.id !== id) });
  if (typeof renderKeyPointList === 'function') renderKeyPointList();
  document.querySelectorAll('.reader-page[data-rendered="1"]').forEach(el => {
    if (typeof highlightPage === 'function') highlightPage(Number((/** @type {HTMLElement} */ (el)).dataset.page));
  });
}

/**
 * Execute one quick action from the PDF text-selection popover.
 * @param {string} act Action name ('hl' | 'ask' | 'note')
 * @param {{code: string, no: number}} ctx Active course and lecture context
 * @param {number} pageNo 1-based page number
 * @param {string} text Selected PDF text
 * @returns {Promise<void>}
 */
async function runPdfSelectionAction(act, ctx, pageNo, text) {
  if (act === 'hl') {
    saveUserPdfHighlight(ctx.code, ctx.no, pageNo, text);
  } else if (act === 'ask') {
    if (typeof toggleQaDrawer === 'function') toggleQaDrawer(true);
    const inp = /** @type {HTMLInputElement | HTMLTextAreaElement | null} */ (document.getElementById('qaQuestionInput'));
    if (inp) { inp.value = `請用白話與重點解釋講義這段：\n「${text.slice(0, 400)}」`; inp.focus(); }
  } else if (act === 'note' && typeof persistQaNote === 'function') {
    await persistQaNote({
      title: `講義摘錄 p.${pageNo}`,
      content_markdown: `> ${text}`,
      lecture_no: ctx.no,
      tags: ['講義摘錄'],
      source_scene: 'pdf_selection',
    });
  }
}

/**
 * Register Q&A citation snippets so rendered lecture PDF pages highlight them in the citation color.
 * @param {Array<{cited_text?: string}>} refs Reference items from Q&A response
 * @returns {void}
 */
function registerQaCitations(refs) {
  if (!Array.isArray(refs) || !refs.length) return;
  const list = Array.isArray(window._qaCitationHighlights) ? window._qaCitationHighlights : [];
  refs.forEach((r, idx) => {
    const raw = String(r?.cited_text || '').replace(/^\[\d+\]\s*/, '').trim();
    if (raw.length < 6) return;
    if (list.some((/** @type {Record<string, any>} */ x) => x.quote === raw)) return;
    const pgMatch = raw.match(/(?:p\.?|page|第)\s*(\d+)/i);
    list.push({ id: `qa-${Date.now()}-${idx}`, quote: raw, page: pgMatch ? Number(pgMatch[1]) : 0, importance: 5 });
  });
  window._qaCitationHighlights = list;
  document.querySelectorAll('.reader-page[data-rendered="1"]').forEach(el => {
    if (typeof highlightPage === 'function') highlightPage(Number((/** @type {HTMLElement} */ (el)).dataset.page));
  });
}

/**
 * Find a Q&A citation snippet inside the open lecture PDF, jump to its page, and highlight it.
 * @param {string} citedText Cited passage from Q&A reference
 * @returns {Promise<void>}
 */
async function highlightQaCitationInPdf(citedText) {
  const raw = String(citedText || '').replace(/^\[\d+\]\s*/, '').trim();
  if (!raw) return;
  if (typeof selectTool === 'function') selectTool('notes'); // open 講義 (selectBenchItem never existed; SPEC-032 R13)
  registerQaCitations([{ cited_text: raw }]);
  const doc = typeof window.getReaderDoc === 'function' ? window.getReaderDoc() : null;
  const normFn = typeof window.normPdfText === 'function' ? window.normPdfText : (/** @type {string} */ s) => String(s).toLowerCase().trim();
  const needle = normFn(raw).slice(0, 26);
  const pgHint = raw.match(/(?:p\.?|page|第)\s*(\d+)/i);
  let targetPage = pgHint ? Number(pgHint[1]) : 0;
  if (doc && needle.length >= 6) {
    const total = doc.numPages || 0;
    const order = [];
    if (targetPage >= 1 && targetPage <= total) order.push(targetPage);
    for (let p = 1; p <= total; p += 1) if (p !== targetPage) order.push(p);
    for (const n of order) {
      const pg = await doc.getPage(n);
      const tc = await pg.getTextContent();
      const txt = normFn(tc.items.map((/** @type {Record<string, any>} */ it) => it.str).join(' ')).replace(/-\s+/g, '');
      if (txt.includes(needle)) { targetPage = n; break; }
    }
  }
  const entry = (window._qaCitationHighlights || []).find((/** @type {Record<string, any>} */ x) => x.quote === raw);
  if (entry && targetPage) { entry.page = targetPage; entry.foundOn = targetPage; }
  if (targetPage && typeof jumpToReaderPage === 'function') {
    jumpToReaderPage(targetPage);
    setTimeout(() => {
      if (typeof highlightPage === 'function') highlightPage(targetPage);
      const pageEl = document.getElementById(`readerPage-${targetPage}`);
      const hits = pageEl ? pageEl.querySelectorAll('.kp-hl.kp-i5') : [];
      if (hits.length) {
        hits[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
        hits.forEach(el => { el.classList.remove('kp-flash'); void (/** @type {HTMLElement} */ (el)).offsetWidth; el.classList.add('kp-flash'); });
      }
    }, 260);
    return;
  }
  if (typeof showToast === 'function') showToast(`引用內容：${raw.slice(0, 140)}`, 'info', 4000);
}
