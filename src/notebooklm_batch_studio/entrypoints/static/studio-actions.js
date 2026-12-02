/* studio-actions.js — CSP-safe event wiring for the dashboard (SPEC-030 R1–R3, ADR-013).
   Markup says what to call with data-on-click / data-on-change / data-on-input / data-on-keydown /
   data-on-submit, for example data-on-click="go('queue')". One delegated listener per event reads the
   attribute and runs it through a small parser that only understands calls with literal arguments, so
   the page never evaluates code and the Content-Security-Policy can forbid inline scripts.
   Grammar: statement (';' statement)*; statement = name '(' args ')' | 'event.stopPropagation()' |
   'event.preventDefault()'; arg = string | number | true | false | null | array | object | 'this' |
   'this.value' | 'this.checked' | 'this.dataset.<key>' | 'event'.
   Only global, non-native functions are called (no eval, fetch, setTimeout, alert, open …).
   data-on-key="Enter" / "Mod+Enter" / "Escape" limits a keydown action to that key. */

const ACTION_EVENTS = ['click', 'change', 'input', 'keydown', 'submit'];
const EVENT_STATEMENTS = new Set(['event.stopPropagation', 'event.preventDefault']);

/**
 * Small cursor over an action string.
 * @param {string} src Action text
 * @returns {object} Reader with peek / eat / expect / skipSpace / fail
 */
function actionReader(src) {
  const r = { src, i: 0 };
  r.skipSpace = () => { while (r.i < src.length && /\s/.test(src[r.i])) r.i += 1; };
  r.peek = () => { r.skipSpace(); return src[r.i]; };
  r.eat = ch => { if (r.peek() === ch) { r.i += 1; return true; } return false; };
  r.fail = msg => { throw new Error(`${msg} at ${r.i} in ${JSON.stringify(src)}`); };
  r.expect = ch => { if (!r.eat(ch)) r.fail(`expected "${ch}"`); };
  return r;
}

/**
 * Read a dotted identifier such as `go`, `event.preventDefault` or `this.dataset.code`.
 * @param {object} r Reader
 * @returns {string} The identifier ('' when none)
 */
function readActionName(r) {
  r.skipSpace();
  const m = /^[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*/.exec(r.src.slice(r.i));
  if (!m) return '';
  r.i += m[0].length;
  return m[0];
}

/**
 * Read a quoted string literal with backslash escapes.
 * @param {object} r Reader positioned on the opening quote
 * @returns {string} The string value
 */
function readActionString(r) {
  const quote = r.src[r.i];
  const escapes = { n: '\n', t: '\t', r: '\r' };
  let out = '';
  r.i += 1;
  while (r.i < r.src.length && r.src[r.i] !== quote) {
    let ch = r.src[r.i];
    if (ch === '\\') {
      r.i += 1;
      ch = escapes[r.src[r.i]] || r.src[r.i];
      if (r.src[r.i] === 'u' && /^[0-9a-fA-F]{4}$/.test(r.src.slice(r.i + 1, r.i + 5))) {
        ch = String.fromCharCode(parseInt(r.src.slice(r.i + 1, r.i + 5), 16));
        r.i += 4;
      }
    }
    out += ch;
    r.i += 1;
  }
  if (r.i >= r.src.length) r.fail('unterminated string');
  r.i += 1;
  return out;
}

/**
 * Read a comma separated list until `close`, each item read by `readItem`.
 * @param {object} r Reader after the opening bracket
 * @param {string} close Closing character
 * @param {Function} readItem Reads one item
 * @returns {Array} Items
 */
function readActionList(r, close, readItem) {
  const items = [];
  if (r.eat(close)) return items;
  do { items.push(readItem(r)); } while (r.eat(','));
  r.expect(close);
  return items;
}

/**
 * Read one `{ key: value }` pair of an object literal.
 * @param {object} r Reader
 * @returns {Array} [key, valueSpec]
 */
function readActionPair(r) {
  r.skipSpace();
  const key = (r.src[r.i] === "'" || r.src[r.i] === '"') ? readActionString(r) : readActionName(r);
  if (!key) r.fail('expected a key');
  r.expect(':');
  return [key, readActionArg(r)];
}

/** Identifiers an argument may be: element / event references and keyword literals. */
const ACTION_WORDS = { true: { lit: true }, false: { lit: false }, null: { lit: null }, this: { ref: [] }, event: { ev: true } };

/**
 * Read one argument and return a spec: {lit}, {arr}, {obj}, {ref: path on this} or {ev}.
 * @param {object} r Reader
 * @returns {object} Argument spec
 */
function readActionArg(r) {
  const ch = r.peek();
  if (ch === "'" || ch === '"') return { lit: readActionString(r) };
  if (ch === '[') { r.i += 1; return { arr: readActionList(r, ']', readActionArg) }; }
  if (ch === '{') { r.i += 1; return { obj: readActionList(r, '}', readActionPair) }; }
  const num = /^-?\d+(?:\.\d+)?/.exec(r.src.slice(r.i));
  if (num) { r.i += num[0].length; return { lit: Number(num[0]) }; }
  const name = readActionName(r);
  if (name in ACTION_WORDS) return ACTION_WORDS[name];
  const ref = /^this\.(value|checked|dataset\.[A-Za-z_$][\w$]*)$/.exec(name);
  if (ref) return { ref: ref[1].split('.') };
  return r.fail(`unsupported argument "${name}"`);
}

/**
 * Parse an action string into calls. Throws on anything outside the grammar.
 * @param {string} src Text of a data-on-* attribute
 * @returns {Array<{fn: string, args: Array<object>}>} Calls in order
 */
function parseActionScript(src) {
  const r = actionReader(src);
  const calls = [];
  while (r.peek() !== undefined) {
    if (r.eat(';')) continue;
    const fn = readActionName(r);
    if (!fn || (fn.includes('.') && !EVENT_STATEMENTS.has(fn))) r.fail(`unsupported call "${fn}"`);
    r.expect('(');
    const args = readActionList(r, ')', readActionArg);
    if (EVENT_STATEMENTS.has(fn) && args.length) r.fail(`${fn} takes no arguments`);
    calls.push({ fn, args });
  }
  return calls;
}

/**
 * Turn an argument spec into its value for this element and event.
 * @param {object} spec From readActionArg
 * @param {Element} el Element that carries the attribute
 * @param {Event} ev The DOM event
 * @returns {*} Value
 */
function resolveArg(spec, el, ev) {
  if ('lit' in spec) return spec.lit;
  if (spec.ev) return ev;
  if (spec.arr) return spec.arr.map(a => resolveArg(a, el, ev));
  if (spec.obj) return Object.fromEntries(spec.obj.map(([k, v]) => [k, resolveArg(v, el, ev)]));
  return spec.ref.reduce((v, key) => (v == null ? undefined : v[key]), el);
}

/** Parsed actions per attribute text, so each string is parsed once. */
const ACTION_CACHE = new Map();

/**
 * Global page function `name` when it is one of ours (not native, not missing).
 * @param {string} name Function name
 * @returns {Function|null} The function or null
 */
function actionTarget(name) {
  const fn = typeof window !== 'undefined' ? window[name] : undefined;
  if (typeof fn !== 'function') return null;
  return Function.prototype.toString.call(fn).includes('[native code]') ? null : fn;
}

/**
 * Whether a keydown matches data-on-key ("Enter", "Escape", "Mod+Enter" = ⌘/Ctrl + Enter).
 * @param {Element} el Element with the action
 * @param {Event} ev Keyboard event
 * @returns {boolean} True to run the action
 */
function actionKeyMatches(el, ev) {
  const want = el.dataset.onKey;
  if (!want) return true;
  const mod = want.startsWith('Mod+');
  return ev.key === (mod ? want.slice(4) : want) && (!mod || ev.metaKey || ev.ctrlKey);
}

/**
 * Run the calls of one data-on-* attribute; errors are logged, never thrown into the page.
 * @param {Element} el Element with the attribute
 * @param {string} src Attribute text
 * @param {Event} ev DOM event
 */
function runAction(el, src, ev) {
  let calls = ACTION_CACHE.get(src);
  if (!calls) {
    try { calls = parseActionScript(src); } catch (e) { console.warn('[actions] not run:', e.message); return; }
    ACTION_CACHE.set(src, calls);
  }
  for (const call of calls) {
    if (call.fn === 'event.stopPropagation') { ev.stopPropagation(); continue; }
    if (call.fn === 'event.preventDefault') { ev.preventDefault(); continue; }
    const fn = actionTarget(call.fn);
    if (!fn) { console.warn(`[actions] ${call.fn} is not a page function`); continue; }
    if (typeof window.recordUsage === 'function') window.recordUsage(call.fn); // SPEC-031 R22
    fn.apply(el, call.args.map(a => resolveArg(a, el, ev)));
  }
}

/**
 * Delegated listener: run the nearest data-on-<type> from the target upward, like inline handlers
 * bubbling; event.stopPropagation() in one action stops the outer ones.
 * @param {Event} ev DOM event
 */
function dispatchAction(ev) {
  const attr = `data-on-${ev.type}`;
  let el = ev.target instanceof Element ? ev.target : null;
  while (el) {
    const src = el.getAttribute(attr);
    if (src !== null && (ev.type !== 'keydown' || actionKeyMatches(el, ev))) {
      runAction(el, src, ev);
      if (ev.cancelBubble) return;
    }
    el = el.parentElement;
  }
}

/**
 * Remove the closest ancestor of `el` matching `selector` (e.g. a dismissed card).
 * @param {Element} el Element inside it
 * @param {string} selector CSS selector
 */
function removeClosest(el, selector) {
  const target = el.closest(selector);
  if (target) target.remove();
}

/**
 * Remove a class from the element with this id, when it exists.
 * @param {string} id Element id
 * @param {string} cls Class name
 */
function removeClassById(id, cls) {
  const el = document.getElementById(id);
  if (el) el.classList.remove(cls);
}

/** Reload the page (offered when the server comes back after a restart). */
function reloadPage() {
  window.location.reload();
}

if (typeof document !== 'undefined') {
  ACTION_EVENTS.forEach(type => document.addEventListener(type, dispatchAction));
}
if (typeof module !== 'undefined') module.exports = { parseActionScript, resolveArg };
