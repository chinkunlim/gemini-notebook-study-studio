// @ts-check
/* studio-boot.js — runs in <head> before the first paint: applies the remembered palette, light/dark
   mode, style and glass setting from localStorage so the page never flashes the wrong theme.
   Moved out of an inline <script> so the CSP can forbid inline scripts (SPEC-030 R4). */
(function () {
  var root = document.documentElement;
  /**
   * Remembered dashboard preference, or the fallback when unset or storage is blocked.
   * @param {string} key Preference name (stored as v05.<key>)
   * @param {string} fallback Default value
   * @returns {string} Value
   */
  function pref(key, fallback) { try { return localStorage.getItem('v05.' + key) || fallback; } catch (e) { return fallback; } }
  var mode = pref('mode', 'auto');
  root.dataset.mode = mode === 'auto' ? (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light') : mode;
  root.dataset.palette = pref('palette', 'forest');
  root.dataset.style = pref('style', 'flow');
  root.dataset.glass = pref('glass', 'false') === 'true' ? 'on' : 'off';
})();
