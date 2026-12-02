/* mindmap_layout.js — layout half of the offline mind map viewer: text measuring, the saved style
   (layout, theme, density, font size), node positions for the three layouts and edge paths.
   Concatenated before mindmap_viewer.js into one inline script by mindmap_template (SPEC-030 R8);
   functions read ROOT, stage and the fonts that mindmap_viewer.js declares, only when called. */

/**
 * Width of a node box for this label (clamped between 68 and 260 px).
 * @param {string} str Label text
 * @param {number} fontSize Font size in px
 * @param {boolean} isHead True for the root node (heading font)
 * @returns {number} Box width in px
 */
function measureText(str, fontSize, isHead) {
  const c = measureText.ctx || (measureText.ctx = document.createElement('canvas').getContext('2d'));
  c.font = `600 ${fontSize}px ${isHead ? mmFontHead : mmFontBody}`;
  return Math.min(260, Math.max(68, Math.ceil(c.measureText(str).width) + 28));
}

/**
 * Break a label into at most three lines that fit the box width.
 * @param {string} str Label text
 * @param {number} maxW Box width in px
 * @param {number} fontSize Font size in px
 * @param {boolean} isHead True for the root node
 * @returns {string[]} Lines
 */
function wrapLabel(str, maxW, fontSize, isHead) {
  const c = measureText.ctx || (measureText.ctx = document.createElement('canvas').getContext('2d'));
  c.font = `600 ${fontSize}px ${isHead ? mmFontHead : mmFontBody}`;
  const lines = []; let cur = '';
  for (const ch of str) {
    if (c.measureText(cur + ch).width > maxW - 24 && cur) { lines.push(cur); cur = ch; }
    else cur += ch;
  }
  if (cur) lines.push(cur);
  return lines.slice(0, 3);
}

/**
 * Vertical positions for a left-to-right subtree: leaves stack, parents centre on their children.
 * @param {object} node Laid-out node (subH already computed)
 * @param {number} topY Top of this subtree
 * @param {number} gy Vertical gap between sibling subtrees (the bilateral layout keeps 14)
 */
function assignY(node, topY = 0, gy = 14) {
  const kids = node.collapsed ? [] : node.children;
  if (!kids.length) { node.y = topY + (node.subH - node.h) / 2; return; }
  let cy = topY;
  kids.forEach(k => { assignY(k, cy, gy); cy += k.subH + gy; });
  const first = kids[0], last = kids[kids.length - 1];
  node.y = ((first.y + first.h / 2) + (last.y + last.h / 2)) / 2 - node.h / 2;
}

/**
 * Visible nodes and parent→child edges (collapsed branches are skipped).
 * @param {object} node Subtree root
 * @param {object[]} nodes Accumulator
 * @param {Array} edges Accumulator of [parent, child]
 * @returns {{nodes: object[], edges: Array}} Visible nodes and edges
 */
function collect(node, nodes = [], edges = []) {
  nodes.push(node);
  if (!node.collapsed) {
    node.children.forEach(k => { edges.push([node, k]); collect(k, nodes, edges); });
  }
  return { nodes, edges };
}

const THEMES = {
  forest: {
    bg: '#faf8f4', dot: '#e4dfd5', nodeFill: '#ffffff', text: '#1f2421',
    pal: ['#1b4d3e', '#2e6f5b', '#b45309', '#2563eb', '#7c3aed', '#0f766e', '#be185d'],
  },
  dark: {
    bg: '#0f172a', dot: '#334155', nodeFill: '#1e293b', text: '#e2e8f0',
    pal: ['#0284c7', '#38bdf8', '#fbbf24', '#60a5fa', '#a78bfa', '#2dd4bf', '#f472b6'],
  },
  ocean: {
    bg: '#f0f7ff', dot: '#d4e4f7', nodeFill: '#ffffff', text: '#0f172a',
    pal: ['#0369a1', '#0284c7', '#0d9488', '#2563eb', '#4f46e5', '#0891b2', '#6366f1'],
  },
  warm: {
    bg: '#fdf8f3', dot: '#ecdcc9', nodeFill: '#fffcf8', text: '#292018',
    pal: ['#9a3412', '#c2410c', '#b45309', '#be123c', '#a16207', '#0f766e', '#7c2d12'],
  },
  mono: {
    bg: '#fafafa', dot: '#e5e5e5', nodeFill: '#ffffff', text: '#171717',
    pal: ['#171717', '#404040', '#525252', '#737373', '#262626', '#404040', '#525252'],
  },
};
const DENSITY = { compact: { gx: 38, gy: 8 }, normal: { gx: 56, gy: 14 }, relaxed: { gx: 78, gy: 22 } };
const FONTS = { sm: { root: 13.5, leaf: 11.5 }, md: { root: 15, leaf: 13 }, lg: { root: 17, leaf: 14.5 } };
const DEFAULT_CFG = {
  layout: 'tree-right', theme: 'forest', nodeShape: 'rounded',
  connector: 'curve', bg: 'dots', fontSize: 'md', density: 'normal',
};
let styleCfg = { ...DEFAULT_CFG };
try {
  const saved = JSON.parse(localStorage.getItem('nb_mindmap_style') || 'null');
  if (saved && typeof saved === 'object') styleCfg = { ...DEFAULT_CFG, ...saved };
} catch (e) {}

/**
 * Horizontal and vertical gaps for the chosen density.
 * @returns {{gx: number, gy: number}} Gaps in px
 */
function gaps() {
  return DENSITY[styleCfg.density] || DENSITY.normal;
}

/**
 * Lay out a subtree growing to the right; sets x and returns its total height.
 * @param {object} node Subtree root
 * @param {number} x Left edge
 * @returns {number} Subtree height
 */
function layoutRight(node, x = 0) {
  const kids = node.collapsed ? [] : node.children;
  node.x = x; node.dir = 1;
  if (!kids.length) { node.subH = node.h; return node.h; }
  const { gx, gy } = gaps();
  let totalH = 0;
  kids.forEach((k, i) => { totalH += layoutRight(k, x + node.w + gx) + (i ? gy : 0); });
  node.subH = Math.max(node.h, totalH);
  return node.subH;
}

/**
 * Lay out a subtree growing to the left (bilateral layout); returns its total height.
 * @param {object} node Subtree root
 * @param {number} rightEdge Right edge of the node box
 * @returns {number} Subtree height
 */
function layoutLeft(node, rightEdge) {
  const kids = node.collapsed ? [] : node.children;
  node.x = rightEdge - node.w; node.dir = -1;
  if (!kids.length) { node.subH = node.h; return node.h; }
  const { gx, gy } = gaps();
  let totalH = 0;
  kids.forEach((k, i) => { totalH += layoutLeft(k, node.x - gx) + (i ? gy : 0); });
  node.subH = Math.max(node.h, totalH);
  return node.subH;
}

/**
 * Width of a top-down (org chart) subtree.
 * @param {object} node Subtree root
 * @returns {number} Subtree width
 */
function layoutOrgW(node) {
  const kids = node.collapsed ? [] : node.children;
  if (!kids.length) { node.subW = node.w; return node.w; }
  const gx = Math.max(16, Math.round(gaps().gx * 0.45));
  let totalW = 0;
  kids.forEach((k, i) => { totalW += layoutOrgW(k) + (i ? gx : 0); });
  node.subW = Math.max(node.w, totalW);
  return node.subW;
}

/**
 * Positions for a top-down subtree: parent centred above its children.
 * @param {object} node Subtree root (subW computed)
 * @param {number} leftX Left edge of the subtree
 * @param {number} topY Top of the node
 */
function assignOrgPos(node, leftX, topY) {
  node.x = leftX + (node.subW - node.w) / 2;
  node.y = topY;
  const kids = node.collapsed ? [] : node.children;
  if (!kids.length) return;
  const gx = Math.max(16, Math.round(gaps().gx * 0.45)), gy = gaps().gy * 3 + 6;
  const totalKidsW = kids.reduce((s, k, i) => s + k.subW + (i ? gx : 0), 0);
  let cx = leftX + Math.max(0, (node.subW - totalKidsW) / 2);
  kids.forEach(k => { assignOrgPos(k, cx, topY + node.h + gy); cx += k.subW + gx; });
}

/** Size every visible node box (font, width, wrapped lines, height) for the current style. */
function sizeNodes() {
  const fCfg = FONTS[styleCfg.fontSize] || FONTS.md;
  collect(ROOT).nodes.forEach(n => {
    const isHead = n.depth === 0, fs = isHead ? fCfg.root : fCfg.leaf;
    n.fs = fs; n.w = measureText(n.label, fs, isHead); n.lines = wrapLabel(n.label, n.w, fs, isHead);
    n.h = Math.max(36, n.lines.length * (fs + 5) + 18); n.dir = 1;
  });
}

/** Bilateral layout: first half of the branches to the right of the root, the rest to the left. */
function layoutBilateral() {
  ROOT.x = 0;
  const kids = ROOT.collapsed ? [] : ROOT.children;
  const mid = Math.ceil(kids.length / 2);
  const rKids = kids.slice(0, mid), lKids = kids.slice(mid);
  const { gx, gy } = gaps();
  const rH = rKids.reduce((s, k, i) => s + layoutRight(k, ROOT.w + gx) + (i ? gy : 0), 0);
  const lH = lKids.reduce((s, k, i) => s + layoutLeft(k, -gx) + (i ? gy : 0), 0);
  const maxH = Math.max(ROOT.h, rH, lH);
  let ry = (maxH - rH) / 2;
  rKids.forEach(k => { assignY(k, ry); ry += k.subH + gy; });
  let ly = (maxH - lH) / 2;
  lKids.forEach(k => { assignY(k, ly); ly += k.subH + gy; });
  ROOT.y = (maxH - ROOT.h) / 2;
}

/** Position every visible node for the current layout (tree-right, tree-bilateral or org-down). */
function computeLayout() {
  sizeNodes();
  if (styleCfg.layout === 'org-down') { layoutOrgW(ROOT); assignOrgPos(ROOT, 0, 0); return; }
  if (styleCfg.layout === 'tree-bilateral') { layoutBilateral(); return; }
  layoutRight(ROOT, 0);
  assignY(ROOT, 0, gaps().gy);
}

/** Page and stage background for the current theme and background style (dots, grid, solid). */
function applyCanvasStyle() {
  const th = THEMES[styleCfg.theme] || THEMES.forest;
  document.documentElement.classList.toggle('theme-dark', styleCfg.theme === 'dark');
  document.documentElement.style.background = th.bg;
  document.body.style.background = th.bg;
  stage.style.backgroundColor = th.bg;
  if (styleCfg.bg === 'grid') {
    stage.style.backgroundImage =
      `linear-gradient(${th.dot} 1px, transparent 1px), ` +
      `linear-gradient(90deg, ${th.dot} 1px, transparent 1px)`;
    stage.style.backgroundSize = '24px 24px';
  } else if (styleCfg.bg === 'solid') {
    stage.style.backgroundImage = 'none';
  } else {
    stage.style.backgroundImage = `radial-gradient(${th.dot} 1px, transparent 1px)`;
    stage.style.backgroundSize = '20px 20px';
  }
}

/**
 * SVG path from a parent box to a child box for the chosen connector (curve, straight, elbow).
 * @param {object} p Parent node
 * @param {object} c Child node
 * @returns {string} SVG path data
 */
function edgePath(p, c) {
  const conn = styleCfg.connector || 'curve';
  if (styleCfg.layout === 'org-down') {
    const x1 = p.x + p.w / 2, y1 = p.y + p.h, x2 = c.x + c.w / 2, y2 = c.y, my = (y1 + y2) / 2;
    if (conn === 'straight') return `M${x1},${y1} L${x2},${y2}`;
    if (conn === 'elbow') return `M${x1},${y1} L${x1},${my} L${x2},${my} L${x2},${y2}`;
    return `M${x1},${y1} C${x1},${my} ${x2},${my} ${x2},${y2}`;
  }
  const goLeft = c.dir < 0;
  const x1 = goLeft ? p.x : p.x + p.w, y1 = p.y + p.h / 2;
  const x2 = goLeft ? c.x + c.w : c.x, y2 = c.y + c.h / 2, mx = (x1 + x2) / 2;
  if (conn === 'straight') return `M${x1},${y1} L${x2},${y2}`;
  if (conn === 'elbow') return `M${x1},${y1} L${mx},${y1} L${mx},${y2} L${x2},${y2}`;
  return `M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`;
}
