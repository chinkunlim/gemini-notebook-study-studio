// SPEC-030 R8 / SPEC-031 R17: mind map layout keeps children right of / below their parent.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript } from './load.mjs';

const document = { createElement: () => ({ getContext: () => ({ font: '', measureText: s => ({ width: s.length * 10 }) }) }) };
const localStorage = { getItem: () => null };

/**
 * A three-node tree in the viewer's shape.
 * @returns {object} Root node
 */
function tree() {
  const leaf = (label, depth) => ({ label, depth, branch: 0, collapsed: false, children: [] });
  return { label: 'root', depth: 0, branch: 0, collapsed: false, children: [leaf('a', 1), leaf('bb', 1)] };
}

for (const layout of ['tree-right', 'tree-bilateral', 'org-down']) {
  test(`${layout}: every node gets a position and edges have paths`, () => {
    const ctx = loadScript('services/converters/mindmap_layout.js', { document, localStorage, mmFontHead: 'x', mmFontBody: 'x' });
    ctx.ROOT = tree();
    ctx.run(`styleCfg = { ...DEFAULT_CFG, layout: '${layout}' }`);
    ctx.computeLayout();
    const { nodes, edges } = ctx.collect(ctx.ROOT);
    for (const n of nodes) assert.ok(Number.isFinite(n.x) && Number.isFinite(n.y), `${n.label} positioned`);
    for (const [p, c] of edges) assert.match(ctx.edgePath(p, c), /^M-?[\d.]+,-?[\d.]+ /);
    if (layout === 'tree-right') assert.ok(nodes[1].x > nodes[0].x + nodes[0].w - 1);
    if (layout === 'org-down') assert.ok(nodes[1].y > nodes[0].y);
  });
}
