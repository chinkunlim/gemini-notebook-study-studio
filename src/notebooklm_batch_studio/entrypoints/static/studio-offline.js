// @ts-check
/* studio-offline.js — registers the offline service worker (SPEC-031 R19) and tells the user when the
   page runs from the offline copy. Writes made while offline fail with the usual message. */

/** Register /sw.js when the browser supports it (needs 127.0.0.1 or https). */
function registerOfflineWorker() {
  if (!('serviceWorker' in navigator) || !window.isSecureContext) return;
  navigator.serviceWorker.register('/sw.js').catch(err => console.warn('offline worker not registered', err));
}

/**
 * Remove everything kept for offline use (設計與自訂 → 清除離線資料, SPEC-032 R18).
 * @returns {Promise<void>}
 */
async function clearOfflineData() {
  const keys = await caches.keys();
  await Promise.all(keys.filter(k => k.startsWith('studio-')).map(k => caches.delete(k)));
  showToast('已清除這台裝置上的離線資料', 'success');
}

/** Toast when the connection drops or comes back. */
function watchConnection() {
  window.addEventListener('offline', () => showToast('目前離線：可以繼續看已開啟過的講義、測驗與學習卡；新增或修改要等連線恢復。', 'warning', 8000));
  window.addEventListener('online', () => showToast('已恢復連線', 'success', 2500));
}

document.addEventListener('DOMContentLoaded', () => { registerOfflineWorker(); watchConnection(); });
