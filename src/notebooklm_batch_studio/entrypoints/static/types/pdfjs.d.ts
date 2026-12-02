// Minimal declaration for the bundled pdf.js module used by studio-reader.js (SPEC-032 R13).
export const GlobalWorkerOptions: { workerSrc: string };
/**
 * Start loading a PDF (pdf.js API).
 * @param src URL or loading parameters of the document
 * @returns Loading task whose promise resolves to the document
 */
export function getDocument(src: unknown): { promise: Promise<any> };
