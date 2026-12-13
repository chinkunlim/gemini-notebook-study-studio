// @ts-check
/* sw.js — offline study (SPEC-031 R19, limits added by SPEC-032 R18). Network first for every
   same-origin GET; answers are kept so that, with no connection, the page and what was already opened
   (lecture PDFs, quizzes, flashcards, key points, the study plan) still work.
   - Two caches with limits, oldest dropped first: pages / data (300 entries) and files such as PDFs and
     images (40 entries).
   - Writes (POST/PUT/DELETE), partial audio responses (206) and sign-in / quota calls are never cached.
   - A 401 from the server (remote token no longer valid) clears both caches, so private study data
     does not stay on a device that lost access; the page can also clear them (設計與自訂).
   Served at /sw.js so it covers the whole page. */
const PAGE_CACHE = 'studio-pages-v2';
const FILE_CACHE = 'studio-files-v2';
/** @type {Record<string, number>} */
const LIMITS = { [PAGE_CACHE]: 300, [FILE_CACHE]: 40 };
const SKIP = [/^\/api\/notebooklm\//, /^\/api\/notes\/gemini\//, /^\/api\/usage$/, /^\/mcp/];
const FILE_RE = /\.(pdf|png|jpe?g|webp|svg|woff2)(\?|$)|\/source\.pdf|\/download\//;

/**
 * Which cache a URL belongs to.
 * @param {string} url Request URL
 * @returns {string} Cache name
 */
function cacheFor(url) {
  return FILE_RE.test(new URL(url).pathname) ? FILE_CACHE : PAGE_CACHE;
}

/**
 * Drop the oldest entries beyond the cache's limit (entries are kept in insertion order).
 * @param {Cache} cache Open cache
 * @param {number} max Most entries to keep
 * @returns {Promise<number>} Number of entries removed
 */
async function trimCache(cache, max) {
  const keys = await cache.keys();
  const extra = keys.slice(0, Math.max(0, keys.length - max));
  await Promise.all(extra.map(k => cache.delete(k)));
  return extra.length;
}

/**
 * Remove every offline cache of this app.
 * @returns {Promise<void>}
 */
async function clearOffline() {
  const keys = await caches.keys();
  await Promise.all(keys.filter(k => k.startsWith('studio-')).map(k => caches.delete(k)));
}

/**
 * Cache the page and every script / stylesheet it links, so the very first visit already works offline.
 * @returns {Promise<void>}
 */
async function precacheShell() {
  const cache = await caches.open(PAGE_CACHE);
  const page = await fetch('/', { cache: 'no-cache' });
  if (!page.ok) return;
  const html = await page.clone().text();
  await cache.put('/', page);
  const assets = [...html.matchAll(/(?:src|href)="(\/static\/[^"]+)"/g)].map(m => m[1]);
  await Promise.all([...new Set(assets)].map(url => cache.add(url).catch(() => undefined)));
}

/** @type {any} */
const _swSelf = self;

_swSelf.addEventListener('install', (/** @type {any} */ event) => event.waitUntil(precacheShell().then(() => _swSelf.skipWaiting())));
_swSelf.addEventListener('activate', (/** @type {any} */ event) => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => !(k in LIMITS)).map(k => caches.delete(k))))
    .then(() => _swSelf.clients.claim()));
});
_swSelf.addEventListener('message', (/** @type {any} */ event) => {
  if (event.data && event.data.type === 'clear-offline') event.waitUntil(clearOffline());
});

/**
 * Whether a request may be answered from (and stored in) the offline cache.
 * @param {Request} req Request
 * @returns {boolean} True for same-origin GETs that are not excluded
 */
function cacheable(req) {
  const url = new URL(req.url);
  return req.method === 'GET' && url.origin === self.location.origin && !req.headers.has('range')
    && !SKIP.some(re => re.test(url.pathname));
}

/**
 * Fetch with an optional timeout so an offline/stalled Tailscale socket falls back to cache quickly.
 * @param {Request} req Request
 * @param {number} timeoutMs Timeout in milliseconds (0 = no timeout)
 * @returns {Promise<Response>} Network response
 */
async function fetchWithTimeout(req, timeoutMs) {
  if (!timeoutMs || typeof AbortController === 'undefined') return fetch(req);
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    return await fetch(req, { signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Network first; store good answers within the limits; fall back to the cache when offline.
 * When a cached copy already exists and the device is offline (or network stalls > 2s),
 * return the cached copy immediately instead of hanging on TCP/DNS timeouts.
 * @param {Request} req Request
 * @returns {Promise<Response>} Response
 */
async function networkFirst(req) {
  const name = cacheFor(req.url);
  const cache = await caches.open(name);
  const hit = await cache.match(req)
    || (req.mode === 'navigate' ? await (await caches.open(PAGE_CACHE)).match('/') : undefined);
  if (hit && typeof navigator !== 'undefined' && navigator.onLine === false) {
    return hit;
  }
  try {
    const res = await fetchWithTimeout(req, hit ? 2000 : 0);
    if (res.status === 401) {
      await clearOffline();
    } else if (res.status === 200) {
      await cache.put(req, res.clone());
      await trimCache(cache, LIMITS[name]);
    }
    return res;
  } catch (err) {
    if (hit) return hit;
    throw err;
  }
}

_swSelf.addEventListener('fetch', (/** @type {any} */ event) => {
  if (cacheable(event.request)) event.respondWith(networkFirst(event.request));
});
