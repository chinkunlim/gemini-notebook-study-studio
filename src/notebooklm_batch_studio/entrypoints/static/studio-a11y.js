// @ts-check
/* studio-a11y.js — keyboard access for clickable elements that are not buttons (SPEC-031 R15).
   Any element with data-on-click that is not natively focusable (a <div> choice, an <li> step…) gets
   tabindex="0" and role="button", and Enter or Space activates it like a click. The focus ring comes
   from studio-states.css (:focus-visible). */

const NATIVE_INTERACTIVE = new Set(['BUTTON', 'A', 'INPUT', 'SELECT', 'TEXTAREA', 'SUMMARY', 'LABEL', 'OPTION']);

/**
 * Make one clickable element reachable and usable with the keyboard.
 * @param {Element} el Element with data-on-click
 */
function makeKeyboardClickable(el) {
  if (NATIVE_INTERACTIVE.has(el.tagName) || el.hasAttribute('tabindex')) return;
  el.setAttribute('tabindex', '0');
  if (!el.hasAttribute('role')) el.setAttribute('role', 'button');
}

/**
 * Apply makeKeyboardClickable to a node and everything inside it.
 * @param {Node} node Added node
 */
function keyboardClickableTree(node) {
  if (!(node instanceof Element)) return;
  if (node.hasAttribute('data-on-click')) makeKeyboardClickable(node);
  node.querySelectorAll('[data-on-click]').forEach(makeKeyboardClickable);
}

/**
 * Enter / Space on a role="button" element made here acts as a click.
 * @param {KeyboardEvent} ev Key event
 */
function keyboardActivate(ev) {
  const el = ev.target instanceof Element ? ev.target : null;
  if (!el || NATIVE_INTERACTIVE.has(el.tagName) || el.getAttribute('role') !== 'button') return;
  if (!el.hasAttribute('data-on-click') || (ev.key !== 'Enter' && ev.key !== ' ')) return;
  ev.preventDefault();
  /** @type {HTMLElement} */ (el).click();
}

new MutationObserver(records => records.forEach(r => r.addedNodes.forEach(keyboardClickableTree)))
  .observe(document.documentElement, { childList: true, subtree: true });
document.addEventListener('DOMContentLoaded', () => keyboardClickableTree(document.documentElement));
document.addEventListener('keydown', keyboardActivate);
