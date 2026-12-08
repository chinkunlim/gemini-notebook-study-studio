// @ts-check
/* studio-styles.js — applies data-style="prop:value; …" as the element's inline style (SPEC-031 R18).
   The CSP forbids style="" attributes in markup (style-src 'self'), but styles set from script (CSSOM)
   are allowed, so markup carries data-style and this loader copies it into el.style as soon as the
   element appears. Only the properties the page uses are accepted and values with url() or @import
   are refused, so injected markup cannot load anything through CSS. Runs in <head>. */
(function () {
  var ALLOWED = /^(--[a-z0-9-]+|gap|flex(-wrap|-direction)?|margin(-top|-bottom|-left|-right)?|padding(-top|-bottom|-left|-right)?|display|align-items|justify-content|(min-|max-)?width|(min-|max-)?height|color|cursor|grid-column|grid-template-columns|background(-color)?|font(-size|-family|-weight)?|white-space|line-height|word-break|top|left|right|bottom|overflow|opacity|border(-radius|-bottom|-top|-color)?|text-(overflow|decoration|align)|resize)$/;

  /**
   * Copy one element's data-style into its inline style.
   * @param {Element} el Element with data-style
   */
  function applyDataStyle(el) {
    var styledEl = /** @type {HTMLElement & { __appliedStyle?: string }} */ (el);
    var src = el.getAttribute('data-style') || '';
    if (styledEl.__appliedStyle === src) return;
    styledEl.__appliedStyle = src;
    src.split(';').forEach(function (decl) {
      var i = decl.indexOf(':');
      if (i < 1) return;
      var prop = decl.slice(0, i).trim().toLowerCase();
      var value = decl.slice(i + 1).trim();
      var important = /!important$/i.test(value);
      if (important) value = value.replace(/!important$/i, '').trim();
      if (!ALLOWED.test(prop) || /url\(|@import|expression\(/i.test(value)) return;
      styledEl.style.setProperty(prop, value, important ? 'important' : '');
    });
    el.setAttribute('data-styled', '');
  }

  /**
   * Apply data-style to a node and everything inside it.
   * @param {Node} node Added node
   */
  function applyTree(node) {
    if (!(node instanceof Element)) return;
    if (node.hasAttribute('data-style')) applyDataStyle(node);
    node.querySelectorAll('[data-style]').forEach(applyDataStyle);
  }

  new MutationObserver(function (records) {
    records.forEach(function (r) {
      if (r.type === 'attributes') applyTree(r.target);
      else r.addedNodes.forEach(applyTree);
    });
  }).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-style'] });
  document.addEventListener('DOMContentLoaded', function () { applyTree(document.documentElement); });
})();
