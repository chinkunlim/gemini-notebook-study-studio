/* mindmap_viewer.js — interactive SVG mind map inside a generated offline HTML page (or the viewer iframe):
   data setup, fonts, drawing, fit / zoom / pan / pinch, outline view, style commands from the parent page.
   __PAYLOAD__ is replaced with the mind map JSON by mindmap_converter.mindmap_to_html; mindmap_layout.js
   is concatenated before this file (SPEC-030 R8). */

/**
 * Normalise a raw mind map node into the shape the viewer draws.
 * @param {object} n Raw node ({title|name, children})
 * @param {number} depth Depth from the root
 * @param {number} branch Index of the top-level branch it belongs to (colour)
 * @returns {object} Node with label, depth, branch, collapsed and children
 */
function norm(n, depth = 0, branch = 0) {
  return {
    label: String(n.title || n.name || '節點').trim(),
    depth, branch, collapsed: depth >= 2 && (n.children || []).length > 0,
    children: (n.children || []).map((c, i) => norm(c, depth + 1, depth === 0 ? i : branch)),
  };
}

const RAW = __PAYLOAD__;
const ROOT = norm(RAW);
document.getElementById('mmTitle').textContent = ROOT.label;
const svg = document.getElementById('svg');
const stage = document.getElementById('stage');
const outlineEl = document.getElementById('outline');
const SVG_NS = 'http://www.w3.org/2000/svg';
let pan = { x: 40, y: 40, scale: 1 };
const DEFAULT_FONT = '-apple-system, BlinkMacSystemFont, "PingFang TC", "Noto Sans TC", sans-serif';
let mmFontBody = DEFAULT_FONT;
let mmFontHead = DEFAULT_FONT;

/**
 * Use the fonts the dashboard uses (stylesheets plus body / heading families) and redraw.
 * @param {{hrefs?: string[], body?: string, head?: string}} cfg Font settings
 */
function applyUserFonts(cfg) {
  if (!cfg) return;
  if (Array.isArray(cfg.hrefs)) {
    cfg.hrefs.forEach(href => {
      if (!href || document.querySelector(`link[href="${href}"]`)) return;
      const ln = document.createElement('link');
      ln.rel = 'stylesheet'; ln.href = href;
      document.head.appendChild(ln);
    });
  }
  if (cfg.body) mmFontBody = cfg.body;
  mmFontHead = cfg.head || mmFontBody;
  document.body.style.fontFamily = mmFontBody;
  const h1 = outlineEl.querySelector('h1');
  if (h1) h1.style.fontFamily = mmFontHead;
  render();
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => { render(); fitView(); });
  }
}

/** When shown inside the dashboard iframe, copy its font settings (ignored when opened as a file). */
function syncParentFonts() {
  try {
    if (!window.parent || window.parent === window) return;
    const pdoc = window.parent.document;
    const ps = window.parent.getComputedStyle(pdoc.documentElement);
    const body = ps.getPropertyValue('--font-sans').trim();
    const head = ps.getPropertyValue('--font-head').trim();
    const hrefs = [...pdoc.querySelectorAll('link[id^="font-css-"], link[href*="noto-"]')]
      .map(l => l.href);
    if (body || head || hrefs.length) applyUserFonts({ body, head, hrefs });
  } catch (e) {}
}

/**
 * Create an SVG element with attributes.
 * @param {string} tag Element name
 * @param {object} attrs Attribute values
 * @returns {SVGElement} The element
 */
function svgEl(tag, attrs) {
  const el = document.createElementNS(SVG_NS, tag);
  Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
  return el;
}

/**
 * Branch colour of a node (the root uses the first palette colour).
 * @param {object} n Node
 * @param {string[]} pal Theme palette
 * @returns {string} Colour
 */
function nodeColor(n, pal) {
  return n.depth === 0 ? pal[0] : pal[(n.branch % (pal.length - 1)) + 1];
}

/**
 * Draw the box of a node: an underline for the "underline" shape, otherwise a rounded rectangle.
 * @param {SVGGElement} grp Node group
 * @param {object} n Node
 * @param {string} col Branch colour
 * @param {object} th Theme
 */
function drawNodeShape(grp, n, col, th) {
  const width = n.depth === 1 ? '2.4' : '1.6';
  if (styleCfg.nodeShape === 'underline' && n.depth > 0) {
    grp.appendChild(svgEl('rect', { x: n.x, y: n.y, width: n.w, height: n.h, fill: 'transparent' }));
    grp.appendChild(svgEl('line', {
      x1: n.x + 4, y1: n.y + n.h - 2, x2: n.x + n.w - 4, y2: n.y + n.h - 2, stroke: col, 'stroke-width': width,
    }));
    return;
  }
  const rx = styleCfg.nodeShape === 'pill'
    ? Math.round(n.h / 2)
    : (styleCfg.nodeShape === 'sharp' ? 2 : (n.depth === 0 ? 12 : 9));
  grp.appendChild(svgEl('rect', {
    x: n.x, y: n.y, width: n.w, height: n.h, rx,
    fill: n.depth === 0 ? col : th.nodeFill, stroke: col,
    'stroke-width': n.depth === 0 ? '0' : (n.depth === 1 ? '1.8' : '1.2'),
  }));
}

/**
 * Draw the wrapped label lines of a node.
 * @param {SVGGElement} grp Node group
 * @param {object} n Node
 * @param {object} th Theme
 */
function drawNodeLabel(grp, n, th) {
  n.lines.forEach((ln, idx) => {
    const txt = svgEl('text', {
      x: n.x + 12, y: n.y + 18 + idx * (n.fs + 5), 'font-size': n.fs,
      'font-family': n.depth === 0 ? mmFontHead : mmFontBody,
      'font-weight': n.depth <= 1 ? '600' : '500', fill: n.depth === 0 ? '#ffffff' : th.text,
    });
    txt.textContent = ln;
    grp.appendChild(txt);
  });
}

/**
 * Draw the +N / − badge of a node with children and make the node toggle its branch on click.
 * @param {SVGGElement} grp Node group
 * @param {object} n Node
 * @param {string} col Branch colour
 */
function drawNodeBadge(grp, n, col) {
  const pos = styleCfg.layout === 'org-down'
    ? { x: n.x + n.w / 2 - 6, y: n.y + n.h + 13 }
    : { x: n.dir < 0 ? n.x - 18 : n.x + n.w + 8, y: n.y + n.h / 2 + 4 };
  const badge = svgEl('text', { ...pos, 'font-size': '11', fill: col, 'font-weight': '600' });
  badge.textContent = n.collapsed ? `+${n.children.length}` : '−';
  grp.appendChild(badge);
  grp.addEventListener('click', e => {
    e.stopPropagation(); n.collapsed = !n.collapsed; render();
  });
}

/** Lay out and draw the whole map with the current pan / zoom and style. */
function render() {
  applyCanvasStyle();
  computeLayout();
  const { nodes, edges } = collect(ROOT);
  const th = THEMES[styleCfg.theme] || THEMES.forest;
  const pal = th.pal;
  svg.innerHTML = '';
  const g = svgEl('g', { transform: `translate(${pan.x},${pan.y}) scale(${pan.scale})` });
  edges.forEach(([p, c]) => {
    g.appendChild(svgEl('path', {
      d: edgePath(p, c), fill: 'none', stroke: pal[(c.branch % (pal.length - 1)) + 1],
      'stroke-opacity': styleCfg.theme === 'dark' ? '0.68' : '0.48', 'stroke-width': c.depth === 1 ? '2.4' : '1.6',
    }));
  });
  nodes.forEach(n => {
    const grp = svgEl('g', { class: 'node' });
    const col = nodeColor(n, pal);
    drawNodeShape(grp, n, col, th);
    drawNodeLabel(grp, n, th);
    if (n.children.length) drawNodeBadge(grp, n, col);
    g.appendChild(grp);
  });
  svg.appendChild(g);
}

/** Scale and centre the map so it fits the stage, then redraw. */
function fitView() {
  computeLayout();
  const { nodes } = collect(ROOT);
  const minX = Math.min(...nodes.map(n => n.x)), maxX = Math.max(...nodes.map(n => n.x + n.w));
  const minY = Math.min(...nodes.map(n => n.y)), maxY = Math.max(...nodes.map(n => n.y + n.h));
  const bw = Math.max(1, maxX - minX), bh = Math.max(1, maxY - minY);
  const sw = stage.clientWidth || 800, sh = stage.clientHeight || 500;
  const s = Math.min(1.05, Math.max(0.28, Math.min((sw - 64) / (bw + 40), (sh - 48) / (bh + 24))));
  pan = { scale: s, x: (sw - bw * s) / 2 - minX * s, y: Math.max(20, (sh - bh * s) / 2 - minY * s) };
  render();
}

/**
 * Escape '<' so a label cannot add markup to the outline.
 * @param {string} s Label
 * @returns {string} Escaped text
 */
function esc(s) {
  return s.replace(/</g, '&lt;');
}

/**
 * Outline list item for a node and its children.
 * @param {object} n Node
 * @returns {string} HTML
 */
function buildOutline(n) {
  if (!n.children.length) return `<li>${esc(n.label)}</li>`;
  return `<li><b>${esc(n.label)}</b><ul>${n.children.map(buildOutline).join('')}</ul></li>`;
}
outlineEl.innerHTML = `<h1>${esc(ROOT.label)}</h1><ul>${ROOT.children.map(buildOutline).join('')}</ul>`;

/**
 * Zoom by a factor (kept between 0.25× and 2.2×).
 * @param {number} k Factor
 */
function zoomBy(k) {
  pan.scale = Math.min(2.2, Math.max(0.25, pan.scale * k));
  render();
}
// A mind map inside a note page has no outer controls, so it keeps its own toolbar (ISSUE-122).
if (window.self !== window.top && !document.documentElement.classList.contains('standalone')) document.documentElement.classList.add('embedded');

/**
 * Switch between the map and the plain outline.
 * @returns {boolean} True when the outline is now shown
 */
function toggleOutline() {
  const on = outlineEl.classList.toggle('on');
  stage.classList.toggle('off', on);
  document.getElementById('btnOutline').classList.toggle('on', on);
  return on;
}

let allExpanded = false;

/**
 * Collapse or expand a subtree: expanded when `open`, otherwise the default (depth ≥ 2 collapsed).
 * @param {object} n Subtree root
 * @param {boolean} open Expand everything
 */
function setExpanded(n, open) {
  n.collapsed = open ? false : (n.depth >= 2 && n.children.length > 0);
  n.children.forEach(k => setExpanded(k, open));
}

/** Expand every branch, or go back to the default collapsed view, then refit. */
function toggleExpandAll() {
  allExpanded = !allExpanded;
  setExpanded(ROOT, allExpanded);
  const b = document.getElementById('btnExpandAll');
  if (b) {
    b.textContent = allExpanded ? '收合節點' : '全部展開';
    b.classList.toggle('on', allExpanded);
  }
  syncParentFonts();
  fitView();
}

/**
 * Apply and remember a style (layout, theme, shape, connector, background, font size, density).
 * @param {object} partial Style values on top of the defaults
 * @param {boolean} refit Refit the view afterwards (always when the layout changed)
 */
function applyStyle(partial, refit = true) {
  const prevLayout = styleCfg.layout;
  styleCfg = { ...DEFAULT_CFG, ...(partial || {}) };
  try { localStorage.setItem('nb_mindmap_style', JSON.stringify(styleCfg)); } catch (e) {}
  const sel = document.getElementById('selTemplate');
  if (sel) sel.value = styleCfg.layout;
  if (refit || prevLayout !== styleCfg.layout) fitView();
  else render();
}

/**
 * Pick a template from the toolbar: a layout name, or "dark" for the dark theme.
 * @param {string} tpl Template value
 */
function setTemplate(tpl) {
  if (tpl === 'dark') applyStyle({ ...styleCfg, theme: 'dark' }, false);
  else applyStyle({ ...styleCfg, layout: tpl || 'tree-right' }, true);
}

/** Download the current map as an .svg file. */
function exportSvg() {
  const clone = svg.cloneNode(true);
  clone.setAttribute('xmlns', SVG_NS);
  const th = THEMES[styleCfg.theme] || THEMES.forest;
  clone.style.background = th.bg;
  const blob = new Blob([clone.outerHTML], { type: 'image/svg+xml;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `${(ROOT.label || 'mindmap').slice(0, 40)}.svg`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

const selTpl = document.getElementById('selTemplate');
if (selTpl) { selTpl.value = styleCfg.layout; selTpl.onchange = e => setTemplate(e.target.value); }
document.getElementById('btnZoomIn').onclick = () => zoomBy(1.18);
document.getElementById('btnZoomOut').onclick = () => zoomBy(1 / 1.18);
document.getElementById('btnFit').onclick = fitView;
document.getElementById('btnExpandAll').onclick = toggleExpandAll;
document.getElementById('btnOutline').onclick = () => toggleOutline();

const MINDMAP_COMMANDS = {
  zoomIn: () => zoomBy(1.18),
  zoomOut: () => zoomBy(1 / 1.18),
  fit: () => fitView(),
  expandAll: () => toggleExpandAll(),
  toggleOutline: () => toggleOutline(),
  setTemplate: value => setTemplate(value),
  applyStyle: value => applyStyle(value, true),
  applyFont: value => applyUserFonts(value),
  exportSvg: () => exportSvg(),
};
window.addEventListener('message', e => {
  if (!e.data || e.data.type !== 'mindmap-cmd') return;
  const run = MINDMAP_COMMANDS[e.data.cmd];
  if (run) run(e.data.value);
});

const pts = new Map();
let pinchDist = null;
stage.addEventListener('pointerdown', e => {
  if (e.target.closest('.node') && pts.size === 0) return;
  pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 2) {
    const [a, b] = [...pts.values()];
    pinchDist = Math.hypot(a.x - b.x, a.y - b.y);
  }
});

/**
 * Two-finger pinch: zoom around the midpoint of the fingers.
 * @param {{x: number, y: number}} a First pointer
 * @param {{x: number, y: number}} b Second pointer
 */
function pinchZoom(a, b) {
  const d = Math.hypot(a.x - b.x, a.y - b.y);
  if (pinchDist && d > 0) {
    const rect = stage.getBoundingClientRect();
    const mx = (a.x + b.x) / 2 - rect.left, my = (a.y + b.y) / 2 - rect.top;
    const nextScale = Math.min(2.2, Math.max(0.25, pan.scale * (d / pinchDist)));
    const k = nextScale / pan.scale;
    pan.x = mx - (mx - pan.x) * k; pan.y = my - (my - pan.y) * k; pan.scale = nextScale;
    render();
  }
  pinchDist = d;
}

window.addEventListener('pointermove', e => {
  if (!pts.has(e.pointerId)) return;
  const prev = pts.get(e.pointerId);
  pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pts.size === 1) {
    pan.x += e.clientX - prev.x; pan.y += e.clientY - prev.y; render();
  } else if (pts.size === 2) {
    const [a, b] = [...pts.values()];
    pinchZoom(a, b);
  }
});

/**
 * Forget a lifted pointer; ends a pinch when fewer than two remain.
 * @param {PointerEvent} e Pointer event
 */
function endPtr(e) {
  pts.delete(e.pointerId);
  if (pts.size < 2) pinchDist = null;
}
window.addEventListener('pointerup', endPtr);
window.addEventListener('pointercancel', endPtr);
['gesturestart', 'gesturechange', 'gestureend'].forEach(ev =>
  stage.addEventListener(ev, e => e.preventDefault(), { passive: false })
);
stage.addEventListener('wheel', e => {
  if (e.ctrlKey || e.metaKey) {
    e.preventDefault(); zoomBy(e.deltaY < 0 ? 1.08 : 0.92);
  }
}, { passive: false });
syncParentFonts();
fitView();
