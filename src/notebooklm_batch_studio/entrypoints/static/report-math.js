// @ts-check
/* Render LaTeX math in report/note HTML views using bundled offline KaTeX. */
document.addEventListener('DOMContentLoaded', () => {
  const render = /** @type {any} */ (window).renderMathInElement;
  if (typeof render !== 'function') return;
  render(document.body, {
    delimiters: [
      { left: '$$', right: '$$', display: true },
      { left: '\\[', right: '\\]', display: true },
      { left: '$', right: '$', display: false },
      { left: '\\(', right: '\\)', display: false },
    ],
    throwOnError: false,
  });
});
