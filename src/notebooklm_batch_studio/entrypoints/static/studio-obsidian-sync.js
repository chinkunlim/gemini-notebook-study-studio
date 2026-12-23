// @ts-check
/**
 * Manual selective sync of final 03 Notes Markdown files to Obsidian / iCloud (SPEC-041).
 * Uses globals: escHtml, showToast.
 */

/** @type {Array<{rel_path: string, course: string, category: string, filename: string, size_bytes: number}>} */
let obsidianCandidates = [];

/**
 * Load all sync-eligible final `.md` notes from `03 Notes/` and render a checkable list.
 * @returns {Promise<void>} Resolves when checklist is rendered
 */
async function loadObsidianCandidates() {
  const listEl = document.getElementById('obsidianSyncList');
  const statusEl = document.getElementById('obsidianSyncStatus');
  if (listEl) listEl.innerHTML = '<p class="small muted">掃描筆記中…</p>';
  try {
    const res = await fetch('/api/obsidian/candidates');
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    obsidianCandidates = data.items || [];
    const targetInput = /** @type {HTMLInputElement | null} */ (document.getElementById('obsidianTargetDir'));
    if (targetInput && !targetInput.value && data.target_dir) targetInput.value = data.target_dir;
    if (statusEl) {
      statusEl.textContent = obsidianCandidates.length
        ? `找到 ${obsidianCandidates.length} 份最終 .md 筆記，請勾選要同步的項目：`
        : '目前沒有可同步的最終 .md 筆記。';
    }
    renderObsidianChecklist();
  } catch (e) {
    if (listEl) listEl.innerHTML = '';
    showToast('掃描 Obsidian 筆記失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Render the checkable Obsidian sync list into `#obsidianSyncList`.
 * @returns {void}
 */
function renderObsidianChecklist() {
  const listEl = document.getElementById('obsidianSyncList');
  if (!listEl) return;
  if (!obsidianCandidates.length) {
    listEl.innerHTML = '';
    return;
  }
  listEl.innerHTML = obsidianCandidates.map((item, idx) => `
    <label class="cbox" data-style="display:flex;align-items:flex-start;gap:8px;padding:6px 0;border-bottom:1px solid var(--border)">
      <input type="checkbox" name="obs_sync_item" value="${escHtml(item.rel_path)}" data-idx="${idx}" checked>
      <span>
        <strong>${escHtml(item.filename)}</strong>
        <span class="small muted" data-style="display:block">${escHtml(item.course)} · ${escHtml(item.category)} (${Math.max(1, Math.round(item.size_bytes / 1024))} KB)</span>
      </span>
    </label>
  `).join('');
}

/**
 * Select or deselect all Obsidian sync checkboxes.
 * @param {boolean} checked Whether to check or uncheck all items
 * @returns {void}
 */
function toggleObsidianAll(checked) {
  document.querySelectorAll('input[name="obs_sync_item"]').forEach(node => {
    (/** @type {HTMLInputElement} */ (node)).checked = checked;
  });
}

/**
 * Sync only the checked `.md` notes to the configured Obsidian / iCloud folder.
 * @returns {Promise<void>} Resolves when sync finishes or permission guidance is shown
 */
async function syncSelectedObsidianNotes() {
  const checked = [...document.querySelectorAll('input[name="obs_sync_item"]:checked')]
    .map(node => (/** @type {HTMLInputElement} */ (node)).value)
    .filter(Boolean);
  if (!checked.length) {
    showToast('請先勾選至少一份要同步的筆記', 'warning');
    return;
  }
  const targetInput = /** @type {HTMLInputElement | null} */ (document.getElementById('obsidianTargetDir'));
  const targetDir = (targetInput?.value || '').trim();
  const statusEl = document.getElementById('obsidianSyncStatus');
  try {
    const res = await fetch('/api/obsidian/sync', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rel_paths: checked, target_dir: targetDir || null }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    if (data.permission_denied) {
      const cmds = (data.fallback_commands || []).join('\n');
      if (statusEl) {
        statusEl.innerHTML = `<span class="badge badge-warning">macOS 權限受限（Operation not permitted）</span> ` +
          `請在「系統設定 → 隱私權與安全性」允許權限，或在終端機執行：<pre class="small" data-style="white-space:pre-wrap;margin-top:8px">${escHtml(cmds)}</pre>`;
      }
      showToast('macOS 擋住寫入 iCloud Drive，已顯示終端機手動同步指令。', 'warning', 7000);
      return;
    }
    const conflicts = /** @type {string[]} */ (data.conflicts || []);
    let msg = `已同步 ${data.copied_count} 份筆記到 Obsidian（${data.skipped_count} 份未變更略過）`;
    if (conflicts.length) {
      // Notes edited in Obsidian are kept, never overwritten (Refs: ISSUE-118).
      msg += `；${conflicts.length} 份在 Obsidian 裡改過，已保留不覆蓋：${conflicts.join('、')}`;
    }
    if (statusEl) statusEl.textContent = msg;
    showToast(msg, conflicts.length ? 'warning' : 'success', conflicts.length ? 9000 : undefined);
  } catch (e) {
    showToast('同步失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}
