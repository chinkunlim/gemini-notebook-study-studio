// Load a classic dashboard script into a sandbox with the globals it expects (SPEC-031 R17).
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const ROOT = new URL('../../src/notebooklm_batch_studio/', import.meta.url);

/**
 * Run a script file in a new context and return that context.
 * @param {string} rel Path under src/notebooklm_batch_studio/
 * @param {object} globals Extra globals (stubs)
 * @returns {object} The context with the script's top-level functions
 */
export function loadScript(rel, globals = {}) {
  const ctx = vm.createContext({ console, setTimeout, clearTimeout, AbortController, URL, Error, Math, JSON, ...globals });
  vm.runInContext(readFileSync(new URL(rel, ROOT), 'utf8'), ctx, { filename: rel });
  // top-level let/const are not context properties: run code inside the script's scope instead
  ctx.run = code => vm.runInContext(code, ctx);
  return ctx;
}

export const escHtml = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
