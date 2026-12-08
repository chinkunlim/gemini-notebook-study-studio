// @ts-check
/* studio-reader-marks.js — finds each key point's quote in a page's text layer and marks it
   (ES module, split from studio-reader.js, SPEC-030 R8). Text is normalised so a quote matches regardless
   of line breaks, punctuation or curly quotes; points not found are flagged in the key point list. */

import { reader } from '/static/studio-reader-state.js';

/**
 * Lower-case, drop punctuation and collapse whitespace, so a quote is found regardless of line breaks,
 * a missing full stop or curly quotes. Hyphens stay (a line-end hyphen is handled when joining lines).
 * @param {string} text Text to normalise
 * @returns {string} Normalised text
 */
export function norm(text) {
  return String(text).toLowerCase().replace(/[.,;:!?"'“”‘’()（）「」『』，。；：！？、]/g, ' ').replace(/\s+/g, ' ').trim();
}

/**
 * Join a page's text divs into searchable normalised text with span offsets.
 * @param {Array<HTMLElement>} divs TextLayer span elements
 * @returns {{text: string, starts: Array<number>, ends: Array<number>}} Joined text and span ranges
 */
export function collectPageText(divs) {
  let text = '';
  /** @type {Array<number>} */
  const starts = [];
  /** @type {Array<number>} */
  const ends = [];
  divs.forEach(d => {
    let piece = norm(d.textContent);
    const hyphenated = /[a-z]-$/.test(piece);
    if (hyphenated) piece = piece.slice(0, -1);
    starts.push(text.length);
    text += piece;
    ends.push(text.length);
    if (!hyphenated && piece) text += ' ';
  });
  return { text, starts, ends };
}

/**
 * Mark the key points whose quote appears on this page (also tries points with a wrong or missing page,
 * because Gemini Notebook's page numbers can be off by one).
 * @param {number} n Page number
 */
export function highlightPage(n) {
  const holder = /** @type {(HTMLElement & { _textDivs?: Array<HTMLElement> }) | null} */ (document.getElementById(`readerPage-${n}`));
  const divs = holder && holder._textDivs;
  if (!divs || !divs.length) return;
  divs.forEach(d => d.classList.remove('kp-hl', 'kp-i1', 'kp-i2', 'kp-i3', 'kp-i4', 'kp-i5'));
  // Concatenate the page text and remember where each text piece starts and ends. A word hyphenated
  // at a line end ("mar-" + "riage") is joined, so quotes match the way Gemini Notebook writes them.
  const { text, starts, ends } = collectPageText(divs);
  const userPts = (typeof loadReaderLocal === 'function' && currentStudyCourse && activeStudyLectureNo !== null)
    ? loadReaderLocal(currentStudyCourse.code, activeStudyLectureNo).userHighlights : [];
  const qaPts = Array.isArray(window._qaCitationHighlights) ? window._qaCitationHighlights : [];
  [...reader.points, ...userPts, ...qaPts].forEach((p, i) => {
    if (p.foundOn && p.foundOn !== n) return;
    if (i >= reader.points.length && p.page && p.page !== n) return;
    const quote = norm(p.quote);
    if (!quote) return;
    let at = text.indexOf(quote);
    let len = quote.length;
    if (at < 0 && quote.length > 30) { at = text.indexOf(quote.slice(0, 30)); len = 30; }
    if (at < 0) return;
    let firstHit = true;
    const anchorId = i < reader.points.length ? String(i) : (p.id ? `u_${p.id}` : `qa_${i}`);
    divs.forEach((d, k) => {
      if (ends[k] > at && starts[k] < at + len) {
        d.classList.add('kp-hl', `kp-i${p.importance || 2}`);
        d.dataset.kp = String(i);
        if (firstHit) { d.dataset.kpAnchor = anchorId; firstHit = false; }
      }
    });
    if (i < reader.points.length) {
      p.foundOn = n;
      const item = document.getElementById(`kpItem-${i}`);
      if (item) { item.classList.add('found'); item.dataset.pdfPage = String(n); }
    } else if (p.importance === 5 && !p.foundOn) {
      p.foundOn = n;
    }
  });
  if (typeof syncActivePageComments === 'function') syncActivePageComments(typeof readerCurrentPage === 'number' ? readerCurrentPage : 1);
  markMissingPoints();
}

/**
 * Fade the key points whose quote was not found, but only once every page it could be on is drawn.
 */
export function markMissingPoints() {
  const total = reader.doc ? reader.doc.numPages : 0;
  /**
   * Check whether page n has already rendered its text-layer spans.
   * @param {number} n 1-based page number
   * @returns {boolean} True when text spans exist
   */
  const drawn = n => !!(/** @type {(HTMLElement & { _textDivs?: Array<HTMLElement> }) | null} */ (document.getElementById(`readerPage-${n}`)))?._textDivs;
  reader.points.forEach((p, i) => {
    if (p.foundOn) return;
    const pages = p.page ? [p.page - 1, p.page, p.page + 1].filter(n => n >= 1 && n <= total)
      : Array.from({ length: total }, (_, k) => k + 1);
    if (pages.length && pages.every(drawn)) document.getElementById(`kpItem-${i}`)?.classList.add('missing');
  });
}

/**
 * Find the real 1-based PDF page containing a key point's quote near an estimated page.
 * @param {Record<string, any>} p Key point object with quote
 * @param {number} guess Initial estimated PDF page number
 * @returns {Promise<number>} Matching PDF page number or guess
 */
export async function findQuotePdfPage(p, guess) {
  if (!reader.doc || !p.quote) return guess;
  const total = reader.doc.numPages;
  const needle = norm(p.quote).slice(0, 30);
  const cand = [guess, guess - 1, guess + 1, guess - 2, guess + 2, guess - 3, guess + 3]
    .filter((n, idx, arr) => n >= 1 && n <= total && arr.indexOf(n) === idx);
  for (const n of cand) {
    const pg = await reader.doc.getPage(n);
    const tc = await pg.getTextContent();
    const txt = norm(tc.items.map((/** @type {Record<string, any>} */ it) => it.str).join(' ')).replace(/-\s+/g, '');
    if (txt.includes(needle)) { p.foundOn = n; return n; }
  }
  return guess;
}
