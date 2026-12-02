// SPEC-032 R15: every visible element with its own text must reach 4.5:1 (3:1 for large text) against
// the nearest opaque background. Returns one line per failing colour combination.
() => {
  // rgb()/rgba() use 0–255; color(srgb r g b / a) (from color-mix) uses 0–1
  const rgba = s => {
    const m = (s.match(/[\d.]+/g) || []).map(Number);
    const scale = s.startsWith('color(') ? 255 : 1;
    return { c: m.slice(0, 3).map(v => v * scale), a: m.length > 3 ? m[3] : 1 };
  };
  const chan = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
  const lum = c => 0.2126 * chan(c[0]) + 0.7152 * chan(c[1]) + 0.0722 * chan(c[2]);
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const b = rgba(getComputedStyle(e).backgroundColor); if (b.a > 0.9) return b.c; } return [255, 255, 255]; };
  const out = [];
  const seen = new Set();
  document.querySelectorAll('body *').forEach(el => {
    if (!el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return;
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own) return;
    const cs = getComputedStyle(el);
    const fg = rgba(cs.color); if (fg.a < 0.5) return;
    const bg = bgOf(el);
    const a = lum(fg.c), b = lum(bg);
    const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight) >= 700;
    const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5;
    if (ratio < need) {
      const key = (el.className || el.tagName) + '|' + cs.color + '|' + bg.join(',');
      if (seen.has(key)) return; seen.add(key);
      out.push(`${String(el.className || el.tagName).slice(0, 28)} "${el.textContent.trim().slice(0, 10)}" ${ratio.toFixed(2)} fg=${cs.color} bg=rgb(${bg.join(',')})`);
    }
  });
  return out;
}
