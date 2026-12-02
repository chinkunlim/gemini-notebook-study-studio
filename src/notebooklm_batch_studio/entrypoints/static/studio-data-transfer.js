// @ts-check
/* studio-data-transfer.js — 學習紀錄 → 搬移資料 (SPEC-036 R4): export all study data to one file, and
   import such a file into a new installation. Files are picked from a list (DATA_DIR/exports, 下載項目,
   桌面); nothing has to be typed. */

/**
 * Draw the export / import card.
 * @returns {Promise<void>}
 */
async function loadDataTransferCard() {
  const box = document.getElementById('dataTransferCard');
  if (!box) return;
  try {
    const data = await fetchJson('/api/data/exports');
    /** @type {Array<{name: string, path: string, folder: string, bytes: number, modified: string}>} */
    const rows = data.exports || [];
    const list = rows.length ? rows.map(r => `<li class="row">
        <span class="num">${escHtml(r.name)}</span><span class="small muted">${fmtMb(r.bytes)}・${escHtml(r.folder)}</span>
        ${r.folder === data.folder ? `<a class="btn btn-ghost btn-sm" href="/api/data/exports/${encodeURIComponent(r.name)}/download" download>下載</a>` : ''}
        <button type="button" class="btn btn-soft btn-sm" data-on-click="importDataFile(${jsAttr(r.path)})">匯入這個檔案</button></li>`).join('')
      : '<li class="small muted">還沒有匯出檔。把舊電腦的匯出檔放到「下載項目」或「桌面」，這裡就會出現。</li>';
    box.innerHTML = `<div class="card"><h2 class="h3">搬移資料（匯出／匯入）</h2>
      <p class="small muted">把課程、講義、產出、測驗、複習、筆記、文獻與設定打包成一個檔案，搬到新電腦或新版本。只能匯入到還沒有課程的新安裝。</p>
      <div class="row">
        <label class="small"><input type="checkbox" id="exportWithDeleted"> 包含 deleted/</label>
        <label class="small"><input type="checkbox" id="exportWithLogs"> 包含紀錄檔</label>
        <label class="small"><input type="checkbox" id="exportWithSignIn"> 包含登入資料（含 Google 工作階段）</label>
        <button type="button" class="btn btn-primary btn-sm" data-on-click="exportAllData()">匯出全部資料</button>
      </div>
      <ul class="stack section-gap" id="dataExportList">${list}</ul></div>`;
  } catch (e) {
    showLoadError(box, e, 'loadDataTransferCard()');
  }
}

/**
 * Whether a checkbox in the card is ticked.
 * @param {string} id Checkbox id
 * @returns {boolean} Ticked
 */
function transferOption(id) {
  const el = /** @type {HTMLInputElement | null} */ (document.getElementById(id));
  return !!el && el.checked;
}

/**
 * Export everything into DATA_DIR/exports.
 * @returns {Promise<void>}
 */
async function exportAllData() {
  const body = {
    include_deleted: transferOption('exportWithDeleted'),
    include_logs: transferOption('exportWithLogs'),
    include_sign_in: transferOption('exportWithSignIn'),
  };
  if (body.include_sign_in && !(await askConfirm('匯出檔會包含 Google 登入資料。請只自己保管，不要分享或放到雲端。繼續嗎？', { okLabel: '繼續匯出' }))) return;
  showToast('匯出中，資料多時需要幾分鐘…', 'info', 6000);
  try {
    const r = await fetchJson('/api/data/export', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }, 900000);
    showToast(`已匯出 ${r.files} 個檔案（${fmtMb(r.bytes)}）`, 'success', 8000);
    await loadDataTransferCard();
  } catch (e) {
    showToast(`匯出失敗：${e instanceof Error ? e.message : e}`, 'error');
  }
}

/**
 * Preview, confirm and import one export file.
 * @param {string} path Export file from the list
 * @returns {Promise<void>}
 */
async function importDataFile(path) {
  try {
    const p = await fetchJson(`/api/data/import/preview?path=${encodeURIComponent(path)}`);
    if (!p.can_import) { showToast(p.reasons.join('；'), 'warning', 10000); return; }
    const msg = `匯入 ${p.courses} 門課、${p.files} 個檔案（${fmtMb(p.bytes)}），來源版本 ${p.program_version}。\n資料會放到：${p.target_data_dir}\n佇列會先暫停。`;
    if (!(await askConfirm(msg, { okLabel: '開始匯入' }))) return;
    showToast('匯入中，請不要關閉網頁…', 'info', 8000);
    const r = await fetchJson('/api/data/import', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ path, confirm: true }),
    }, 900000);
    const c = r.check;
    showToast(`已匯入 ${c.courses} 門課、${c.lectures} 講、${c.outputs} 個產出${c.outputs_missing ? `（缺 ${c.outputs_missing} 個檔案）` : ''}。重新整理中…`, 'success', 8000);
    setTimeout(() => location.reload(), 1500);
  } catch (e) {
    showToast(`匯入失敗：${e instanceof Error ? e.message : e}`, 'error', 10000);
  }
}

window.loadDataTransferCard = loadDataTransferCard;
