/* studio-reader-state.js — shared state of the course material reader (ES module, SPEC-030 R8):
   the open pdf.js document, zoom, key points and observers. Imported by studio-reader.js and
   studio-reader-marks.js so both work on the same object. */

/** State of the open document; its fields are reset each time a lecture is opened. */
const savedScale = Number(localStorage.getItem('v05.readerScale') || 1.25);
export const reader = { doc: null, scale: savedScale >= 1.25 && savedScale <= 2.0 ? savedScale : 1.25, points: [], observer: null, pageObserver: null, token: 0, autoTried: new Set() };
