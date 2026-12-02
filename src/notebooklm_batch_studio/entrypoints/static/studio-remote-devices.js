// @ts-check
/* studio-remote-devices.js — 設計與自訂 → 遠端裝置 (SPEC-033 R9): phones and tablets that signed in with
   ?token= each have their own session; list them and revoke one at a time. */

/**
 * Short local date-time for a device row.
 * @param {string} iso ISO time
 * @returns {string} e.g. 12/02 09:40
 */
function remoteDeviceTime(iso) {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleString('zh-TW', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
}

/**
 * Render the device list.
 * @returns {Promise<void>}
 */
async function loadRemoteDevices() {
  const host = document.getElementById('remoteDevicesList');
  if (!host) return;
  try {
    const res = await fetch('/api/remote-devices');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    /** @type {Array<{id: string, label: string, last_seen_at: string, revoked: boolean, expired?: boolean}>} */
    const rows = data.devices || [];
    host.innerHTML = rows.length ? rows.map(d => `
      <div class="device-row${d.revoked ? ' is-revoked' : ''}">
        <span class="device-name">${escHtml(d.label)}</span>
        <span class="small muted num">最近使用 ${escHtml(remoteDeviceTime(d.last_seen_at))}</span>
        ${d.revoked ? '<span class="badge">已撤銷</span>' : d.expired ? '<span class="badge">已過期（30 天沒用）</span>' : `<button type="button" class="btn btn-ghost btn-sm" data-on-click="revokeRemoteDevice(${jsAttr(d.id)}, ${jsAttr(d.label)})">撤銷</button>`}
      </div>`).join('') : '<div class="small muted">還沒有裝置用 token 登入。</div>';
  } catch (e) {
    host.innerHTML = `<div class="small muted">${escHtml(e instanceof Error ? e.message : '載入失敗')}</div>`;
  }
}

/**
 * Revoke one device after confirmation.
 * @param {string} id Device id
 * @param {string} label Device name shown in the question
 * @returns {Promise<void>}
 */
async function revokeRemoteDevice(id, label) {
  if (!(await askConfirm(`撤銷「${label}」？這台裝置要再用 ?token= 開一次才能使用。`, { okLabel: '撤銷', danger: true }))) return;
  const res = await fetch(`/api/remote-devices/${encodeURIComponent(id)}`, { method: 'DELETE' });
  showToast(res.ok ? `已撤銷「${label}」` : '撤銷失敗，請重新整理再試', res.ok ? 'success' : 'error');
  await loadRemoteDevices();
}

window.loadRemoteDevices = loadRemoteDevices;
