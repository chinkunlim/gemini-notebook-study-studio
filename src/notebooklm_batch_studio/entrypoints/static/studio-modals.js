// @ts-check
/* studio-modals.js — small dialogs on 批次排程: naming guide, usage guide, prompt editor, copy options between courses (split from studio-settings.js, SPEC-030 R8). */

/** Show the naming rules. */
async function openNamingModal() {
  /** @type {HTMLElement} */ (document.getElementById('namingModal')).style.display = 'flex';
  const box = /** @type {HTMLElement} */ (document.getElementById('namingContent'));
  try {
    const data = await (await fetch('/api/naming-guide')).json();
    box.innerHTML = `<ul data-style="margin:0 0 12px 20px;line-height:1.8">${data.rules.map((/** @type {string} */ r) => `<li>${escHtml(r)}</li>`).join('')}</ul>
      <table><thead><tr><th>代碼</th><th>名稱</th><th>意思</th><th>Gemini Notebook 標題</th><th>本機檔名</th></tr></thead><tbody>
      ${data.artifacts.map((/** @type {any} */ a) => `<tr><td><code>${a.artifact_type}</code></td><td>${escHtml(a.label)}</td><td>${escHtml(a.meaning)}</td><td><code>${escHtml(a.notebooklm_title)}</code></td><td><code>${escHtml(a.local_files)}</code></td></tr>`).join('')}
      </tbody></table>`;
  } catch (e) {
    box.innerHTML = `<p data-style="color:var(--danger)">載入失敗：${escHtml(e instanceof Error ? e.message : String(e))}</p>`;
  }
}

/** Show the usage guide. */
async function openUsageModal() {
  /** @type {HTMLElement} */ (document.getElementById('usageModal')).style.display = 'flex';
  const box = /** @type {HTMLElement} */ (document.getElementById('usageContent'));
  try {
    const data = await (await fetch('/api/usage-guide')).json();
    const note = data.note ? `<p class="plan-card small" data-style="margin-bottom:8px">${escHtml(data.note)}</p>` : '';
    box.innerHTML = note + data.sections.map((/** @type {any} */ sec) => `
      <h4 class="h2" data-style="margin:16px 0 6px">${escHtml(sec.heading)}</h4>
      <ol>${sec.steps.map((/** @type {string} */ st) => `<li>${escHtml(st)}</li>`).join('')}</ol>`).join('');
  } catch (e) {
    box.innerHTML = `<p data-style="color:var(--danger)">載入失敗：${escHtml(e instanceof Error ? e.message : String(e))}</p>`;
  }
}

/** Close the usage guide. */
function closeUsageModal() {
  /** @type {HTMLElement} */ (document.getElementById('usageModal')).style.display = 'none';
}

/** Close the naming rules. */
function closeNamingModal() {
  /** @type {HTMLElement} */ (document.getElementById('namingModal')).style.display = 'none';
}

/** Hide the course detail on the batch page. */
function closeDetail() {
  /** @type {HTMLElement} */ (document.getElementById('courseDetailSection')).style.display = 'none';
  if (typeof syncBatchDetailPlacement === 'function') syncBatchDetailPlacement();
}

/**
 * Open the prompt editor for one job.
 * @param {string} jobId Job id
 * @param {string} desc Short description for the title
 * @returns {Promise<void>}
 */
async function openPromptEditor(jobId, desc) {
  activeJobId = jobId;
  /** @type {HTMLElement} */ (document.getElementById('promptModalTitle')).textContent = `編輯 Prompt：${desc}`;
  /** @type {HTMLElement} */ (document.getElementById('promptModalDesc')).textContent = '這段指令會在向 Gemini Notebook 生成這份產出時送出。留空就用內建的指令；補充指示不受影響，仍會加在最後。';
  /** @type {HTMLElement} */ (document.getElementById('promptModal')).style.display = 'flex';
  const input = /** @type {HTMLTextAreaElement} */ (document.getElementById('promptInput'));
  try {
    const res = await fetch(`/api/jobs/${jobId}/prompt`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    input.value = data.custom_prompt || '';
  } catch (e) {
    input.value = '';
  }
}

/** Close the prompt editor. */
function closePromptModal() {
  /** @type {HTMLElement} */ (document.getElementById('promptModal')).style.display = 'none';
  activeJobId = null;
}

/** Save the prompt in the editor. */
async function savePrompt() {
  if (!activeJobId) return;
  const prompt = /** @type {HTMLTextAreaElement} */ (document.getElementById('promptInput')).value;
  try {
    const res = await fetch(`/api/jobs/${activeJobId}/prompt`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
    });
    if (!res.ok) throw new Error('儲存失敗');
    showToast('Prompt 已儲存', 'success', 2400);
    closePromptModal();
  } catch (e) {
    showToast('儲存失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Open the modal to copy a course's options to other courses (TASK-013).
 * @param {string} code Source course code
 */
function openCopyOptionsModal(code) {
  const others = (currentCoursesList || []).filter(c => c.code !== code);
  if (others.length === 0) {
    showToast('目前沒有其他課程可以套用。', 'info');
    return;
  }
  copyOptionsSourceCode = code;
  /** @type {HTMLElement} */ (document.getElementById('copyOptionsDesc')).textContent = `將 ${code} 的生成設定、語言與模擬考題數套用到勾選的課程（目標課程的考試日期會保留）。`;
  /** @type {HTMLElement} */ (document.getElementById('copyOptionsTargets')).innerHTML = `<div class="checks">
    ${others.map(c => `<label class="cbox"><input type="checkbox" value="${escHtml(c.code)}"><span>${escHtml(c.code)}　${escHtml(c.name)}</span></label>`).join('')}
  </div>`;
  /** @type {HTMLElement} */ (document.getElementById('copyOptionsModal')).style.display = 'flex';
}

/** Hide the copy-course-options modal. */
function closeCopyOptionsModal() {
  copyOptionsSourceCode = null;
  /** @type {HTMLElement} */ (document.getElementById('copyOptionsModal')).style.display = 'none';
}

/**
 * Submit selected target courses to POST /api/courses/{code}/options/copy.
 * @returns {Promise<void>}
 */
async function submitCopyOptions() {
  if (!copyOptionsSourceCode) return;
  const targets = [...document.querySelectorAll('#copyOptionsTargets input:checked')].map(el => /** @type {HTMLInputElement} */ (el).value);
  if (targets.length === 0) {
    showToast('請至少勾選一門目標課程。', 'warning');
    return;
  }
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(copyOptionsSourceCode)}/options/copy`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ targets }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    showToast(`已將設定套用到 ${(data.copied_to || targets).join('、')}`, 'success');
    closeCopyOptionsModal();
  } catch (e) {
    showToast('套用設定失敗：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}
