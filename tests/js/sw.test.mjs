// SPEC-031 R19 / S10: the offline worker caches same-origin GETs only, never writes, ranges or sign-in calls.
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadScript } from './load.mjs';

const self = { location: { origin: 'http://127.0.0.1:8768' }, addEventListener: () => {} };
const ctx = loadScript('entrypoints/static/sw.js', { self });
const req = (path, method = 'GET', headers = {}) => ({
  url: `http://127.0.0.1:8768${path}`, method, headers: { has: k => k in headers },
});

test('caches page and study GETs', () => {
  assert.equal(ctx.cacheable(req('/')), true);
  assert.equal(ctx.cacheable(req('/api/courses/C1/study/flashcards?lecture_no=1')), true);
});

test('never caches writes, ranges, sign-in, usage or other origins', () => {
  assert.equal(ctx.cacheable(req('/api/courses', 'POST')), false);
  assert.equal(ctx.cacheable(req('/api/artifacts/C1/download/a.m4a', 'GET', { range: 'bytes=0-' })), false);
  assert.equal(ctx.cacheable(req('/api/notebooklm/quota')), false);
  assert.equal(ctx.cacheable(req('/api/usage')), false);
  assert.equal(ctx.cacheable({ url: 'https://example.com/x', method: 'GET', headers: { has: () => false } }), false);
});

// SPEC-032 R18 / S12: limits, clearing on 401, and the file / page split.
function fakeCaches() {
  const stores = new Map();
  const open = async name => {
    if (!stores.has(name)) {
      const entries = new Map();
      stores.set(name, {
        entries,
        put: async (req, res) => { entries.set(typeof req === 'string' ? req : req.url, res); },
        match: async req => entries.get(typeof req === 'string' ? req : req.url),
        keys: async () => [...entries.keys()].map(url => ({ url })),
        delete: async k => entries.delete(k.url || k),
      });
    }
    return stores.get(name);
  };
  return { stores, api: { open, keys: async () => [...stores.keys()], delete: async n => stores.delete(n) } };
}

test('trimCache keeps only the newest entries', async () => {
  const { api } = fakeCaches();
  const sw = loadScript('entrypoints/static/sw.js', { self, caches: api });
  const cache = await api.open('studio-pages-v2');
  for (let i = 0; i < 5; i++) await cache.put(`http://x/${i}`, {});
  assert.equal(await sw.trimCache(cache, 3), 2);
  assert.deepEqual((await cache.keys()).map(k => k.url), ['http://x/2', 'http://x/3', 'http://x/4']);
});

test('PDFs go to the file cache, data to the page cache', () => {
  const sw = loadScript('entrypoints/static/sw.js', { self });
  assert.equal(sw.cacheFor('http://127.0.0.1:8768/api/courses/C1/lectures/1/source.pdf'), 'studio-files-v2');
  assert.equal(sw.cacheFor('http://127.0.0.1:8768/api/courses/C1/study/plan'), 'studio-pages-v2');
});

test('a 401 clears every offline cache', async () => {
  const { stores, api } = fakeCaches();
  (await api.open('studio-pages-v2')).put('http://127.0.0.1:8768/old', {});
  const fetch = async () => ({ status: 401, clone() { return this; } });
  const sw = loadScript('entrypoints/static/sw.js', { self, caches: api, fetch });
  const res = await sw.networkFirst({ url: 'http://127.0.0.1:8768/api/courses', method: 'GET', headers: { has: () => false } });
  assert.equal(res.status, 401);
  assert.equal(stores.size, 0);
});
