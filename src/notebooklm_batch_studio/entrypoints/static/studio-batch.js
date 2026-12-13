// @ts-check
/* Gemini Notebook 學習工作室 — 批次排程 page: login / queue / quota status, the course list, one course's
   jobs grouped by lecture (prompt, settings, download, regenerate) and the 進行中 column.
   Uses globals from studio-app.js (escHtml, pad2, lectureName, currentCoursesList, renderCourseDirectory,
   initStudyPortal) and studio-settings.js (loadCourseOptions, loadArtifactSelection).
   Moved out to keep files small (SPEC-030 R8): studio-course-detail.js (one course's detail panel and actions). */

/** @typedef {import('./types/api').components['schemas']['StatusResponse']} StatusResponse */
/** @typedef {import('./types/api').components['schemas']['CourseSummaryResponse']} CourseSummaryResponse */

/* ================= 批次排程 (admin) ================= */

/** @type {string | null} */
let lastQueueDigest = null;
/** @type {ReturnType<typeof setInterval> | null} */
let _quotaCountdownTimer = null;

/**
 * Format a live countdown string for a future quota reset ISO timestamp (SPEC-037 S2).
 * @param {string} iso Target ISO timestamp
 * @param {number} [nowMs] Reference epoch milliseconds (defaults to Date.now())
 * @returns {string} Human-readable remaining countdown
 */
function formatQuotaCountdown(iso, nowMs = Date.now()) {
  const diffSec = Math.max(0, Math.floor((new Date(iso).getTime() - nowMs) / 1000));
  if (diffSec === 0) return '即將探測恢復';
  const hrs = Math.floor(diffSec / 3600);
  const mins = Math.floor((diffSec % 3600) / 60);
  const secs = diffSec % 60;
  const padS = String(secs).padStart(2, '0');
  return hrs > 0 ? `剩 ${hrs} 小時 ${mins} 分 ${padS} 秒` : `剩 ${mins} 分 ${padS} 秒`;
}

/**
 * Refresh course summaries and active views whenever queue progress changes (ISSUE-036).
 * @param {string} digest Compact queue state summary
 * @returns {Promise<void>}
 */
async function syncLiveCourseProgress(digest) {
  const changed = lastQueueDigest !== null && lastQueueDigest !== digest;
  lastQueueDigest = digest;
  if (window.StudioStore) window.StudioStore.patch({ queueDigest: digest });
  if (!changed) return;
  if (window.StudioBus) window.StudioBus.emit('queue:changed', digest);
  await fetchCourses();
  if (activeCourseCode && /** @type {HTMLElement} */ (document.getElementById('courseDetailSection')).style.display !== 'none') {
    await viewCourseDetail(activeCourseCode, true);
  }
  if (currentStudyCourse && typeof loadStudyCourseData === 'function') {
    await loadStudyCourseData(currentStudyCourse.code, true);
  }
}

/**
 * Start a 1-second live countdown inside the queue badge while waiting for quota reset.
 * @param {HTMLElement} queue Queue badge element
 * @param {string} baseText Base queue status text
 * @param {string} resumeAt ISO timestamp when quota resets
 * @returns {void}
 */
function _startQuotaCountdown(queue, baseText, resumeAt) {
  /**
   * Update the badge text with the latest remaining countdown.
   * @returns {void}
   */
  const updateCountdown = () => {
    queue.textContent = `${baseText}・額度已滿，預計 ${fmtResumeTime(resumeAt)} 繼續（${formatQuotaCountdown(resumeAt)}）`;
  };
  updateCountdown();
  _quotaCountdownTimer = setInterval(updateCountdown, 1000);
}

/**
 * Read login, queue and course counts; update the top bar and the queue buttons.
 * @returns {Promise<void>}
 */
async function fetchStatus() {
  try {
    const res = await fetch('/api/status');
    /** @type {StatusResponse} */
    const data = await res.json();
    const auth = /** @type {HTMLElement} */ (document.getElementById('authBadge'));
    const ok = Boolean(data.auth && data.auth.authenticated);
    auth.dataset.state = ok ? 'ok' : 'bad';
    auth.innerHTML = `<i class="dot"></i>${ok ? '已連線' : '未登入 Gemini Notebook'}`;
    const queue = /** @type {HTMLElement} */ (document.getElementById('queueBadge'));
    const counts = data.queue_counts || {};
    if (data.queue_running) {
      queue.textContent = `佇列 ${counts.running || 0} 項生成中、${counts.pending || 0} 項等待`;
      setQueueButtonsVisible(false, true, false);
    } else if (counts.pending > 0 || counts.quota_wait > 0 || counts.failed > 0) {
      const waitN = (counts.pending || 0) + (counts.quota_wait || 0) + (counts.failed || 0);
      queue.textContent = `佇列已暫停（${waitN} 項待處理${counts.failed ? `・含 ${counts.failed} 項失敗` : ''}）`;
      setQueueButtonsVisible(false, false, true);
    } else {
      queue.textContent = `佇列閒置（已完成 ${counts.done || 0} 項）`;
      setQueueButtonsVisible(true, false, false);
    }
    if (_quotaCountdownTimer) {
      clearInterval(_quotaCountdownTimer);
      _quotaCountdownTimer = null;
    }
    if (counts.quota_wait > 0 && data.quota_resume_at && typeof fmtResumeTime === 'function') {
      _startQuotaCountdown(queue, queue.textContent || '', data.quota_resume_at);
    }
    if (window.StudioBus) window.StudioBus.emit('status:updated', data);
    const digest = `${!!data.queue_running}:${counts.done || 0}:${counts.running || 0}:${counts.pending || 0}:${counts.quota_wait || 0}:${counts.failed || 0}`;
    await syncLiveCourseProgress(digest);
  } catch (e) {
    console.error('Status fetch failed:', e);
  }
}

/**
 * Read the Gemini Notebook generation quota; update the top bar and the ring on the batch page.
 * @returns {Promise<void>}
 */
async function fetchQuota() {
  const badge = /** @type {HTMLElement} */ (document.getElementById('quotaBadge'));
  const ring = /** @type {HTMLElement} */ (document.getElementById('quotaRing'));
  /**
   * Update the quota ring and its text on the batch page.
   * @param {number|null} pct Remaining percent (null = unknown)
   * @param {string} title Bold line
   * @param {string} text Explanation under it
   */
  const setRing = (pct, title, text) => {
    ring.dataset.p = String(pct === null ? 0 : Math.max(0, Math.min(100, Math.round(pct))));
    /** @type {HTMLElement} */ (document.getElementById('quotaPct')).textContent = String(pct === null ? '—' : Math.round(pct));
    /** @type {HTMLElement} */ (document.getElementById('quotaTitle')).textContent = title;
    /** @type {HTMLElement} */ (document.getElementById('quotaText')).textContent = text;
    if (typeof animateRings === 'function') animateRings(ring.parentElement);
  };
  try {
    const res = await fetch('/api/notebooklm/quota');
    const data = await res.json();
    if (res.ok && data.signed_in === false) { showQuotaSignedOut(badge, setRing, data.detail); return; }
    if (!res.ok) {
      badge.textContent = '額度無法讀取';
      badge.title = data.detail || '';
      setRing(null, '生成額度', '無法讀取額度');
      return;
    }
    showQuotaWindows(badge, setRing, data);
  } catch (e) {
    badge.textContent = '額度無法讀取';
  }
}

/**
 * Show the remaining 5-hour and weekly quota in the top bar and on the ring.
 * @param {HTMLElement} badge Quota badge in the top bar
 * @param {(pct: number | null, title: string, text: string) => void} setRing Draws the quota ring
 * @param {{windows?: Array<{kind: string, remaining_percent: number, resets_at: string}>, source_limit?: number}} data Quota answer
 * @returns {void}
 */
function showQuotaWindows(badge, setRing, data) {
    /** @type {Record<string, string>} */
    const names = { five_hour: '5 小時', weekly: '每週' };
    const windows = data.windows || [];
    const parts = windows.map(w => `${names[w.kind] || w.kind} ${Math.round(w.remaining_percent)}%`);
    const low = windows.some(w => w.remaining_percent <= 0);
    badge.dataset.state = low ? 'warn' : '';
    badge.textContent = parts.length ? `額度剩 ${parts.join('・')}` : '額度未提供';
    const resets = windows.map(w => `${names[w.kind] || w.kind}額度 ${new Date(w.resets_at).toLocaleString('zh-TW', { dateStyle: 'short', timeStyle: 'short' })} 重置`).join('；');
    badge.title = resets + (data.source_limit ? `\n每本筆記本來源上限：${data.source_limit}` : '');
    const five = windows.find(w => w.kind === 'five_hour') || windows[0];
    setRing(five ? five.remaining_percent : null, five ? `${names[five.kind] || five.kind}額度剩 ${Math.round(five.remaining_percent)}%` : '生成額度',
      (low ? '用完的工作會等額度重置後自動繼續。' : '額度足夠時會依序生成。') + (resets ? `${resets}。` : ''));
}

/**
 * New install or expired sign-in: say so and offer the sign-in button (SPEC-035 R4).
 * @param {HTMLElement} badge Quota badge in the top bar
 * @param {(pct: number | null, title: string, text: string) => void} setRing Draws the quota ring
 * @param {string} [detail] Server explanation (tooltip)
 * @returns {void}
 */
function showQuotaSignedOut(badge, setRing, detail) {
  badge.textContent = '尚未登入 Gemini Notebook';
  badge.title = detail || '';
  setRing(null, '尚未登入 Gemini Notebook', '登入後才會讀取額度並開始生成。');
  const login = '<button type="button" class="btn btn-soft btn-sm" data-on-click="startNotebookLogin(this)">登入</button>';
  document.getElementById('quotaText')?.insertAdjacentHTML('beforeend', ` ${login}`);
}

/* Queue control, upload retry, prompt refine, and remote sync live in studio-queue.js. */

/**
 * One course row on 批次排程: name, progress, status notes and the set-up button when needed.
 * Field names follow GET /api/courses (counts / total_jobs / lecture_count). Refs: ISSUE-020
 * @param {CourseSummaryResponse} c Course summary
 * @returns {string} HTML
 */
function courseRowHtml(c) {
  const stats = c.counts || {};
  const total = (c.total_jobs || 0) - (stats.skipped || 0);
  const done = stats.done || 0;
  const pct = total > 0 ? Math.round((done / total) * 100) : 0;
  const hasNb = !!c.notebook_id;
  const extra = [
    c.status === 'archived' ? '已封存' : '',
    c.paused ? '暫停中' : '',
    !hasNb ? '待建立筆記本' : '',
    stats.running ? `${stats.running} 項生成中` : '',
    stats.pending ? `${stats.pending} 項排隊` : '',
    stats.quota_wait ? `${stats.quota_wait} 項等額度` : '',
    stats.needs_review ? `${stats.needs_review} 項需審查` : '',
    stats.failed ? `${stats.failed} 項失敗` : '',
  ].filter(Boolean).join('・');
  return `<li><button class="${activeCourseCode === c.code ? 'on' : ''}" data-code="${escHtml(c.code)}" data-on-click="viewCourseDetail(${jsAttr(c.code)})">
      <span class="cr-name">${escHtml(c.name)}（${escHtml(c.code)}）</span><span class="cr-meta">${done} / ${total}　${pct}%</span>
      <span class="cr-meta" data-style="grid-column:1/-1">${c.lecture_count} 份 PDF${extra ? '・' + extra : ''}</span>
      <span class="meter"><span data-style="width:${pct}%"></span></span></button>
    ${!hasNb ? `<button class="btn btn-soft btn-sm" data-style="margin:4px 12px 8px" data-on-click="setupCourse(${jsAttr(c.code)}, event)">建立筆記本並上傳</button>` : ''}</li>`;
}

/**
 * Load the registered courses and draw the list on the batch page (and the 課程目錄).
 * @returns {Promise<void>}
 */
async function fetchCourses() {
  try {
    const res = await fetch('/api/courses');
    /** @type {Array<CourseSummaryResponse>} */
    const courses = await res.json();
    currentCoursesList = courses;
    const container = /** @type {HTMLElement} */ (document.getElementById('courseContainer'));
    if (typeof rescueBatchDetailCard === 'function') rescueBatchDetailCard();
    if (!courses || courses.length === 0) {
      container.innerHTML = `<li>${stateHtml('empty', '還沒有課程。點選放講義 PDF 的資料夾就能加入。', { label: '加入課程', call: 'openAddModal()' })}</li>`;
      renderCourseDirectory(); renderCoursePicker();
      if (typeof syncBatchDetailPlacement === 'function') syncBatchDetailPlacement();
      return;
    }
    container.innerHTML = courses.map(courseRowHtml).join('');
    renderCourseDirectory(); renderCoursePicker();
    if (typeof syncBatchDetailPlacement === 'function') syncBatchDetailPlacement();
  } catch (e) {
    console.error('Fetch courses failed:', e);
    const container = document.getElementById('courseContainer');
    const msg = e instanceof Error ? e.message : String(e);
    if (container && !container.querySelector('button[data-code]')) container.innerHTML = `<li>${stateHtml('error', `讀不到課程清單：${msg}`, { label: '再試一次', call: 'fetchCourses()' })}</li>`;
  }
}

/** Status names and badge styles for jobs.
 * @type {Record<string, {text: string, cls: string}>}
 */
const STATUS_LABELS = {
  done: { text: '完成', cls: 'badge-success' },
  pending: { text: '排隊中', cls: 'badge-neutral' },
  running: { text: '生成中', cls: 'badge-warning' },
  quota_wait: { text: '等待額度', cls: 'badge-warning' },
  needs_review: { text: '需審查', cls: 'badge-warning' },
  failed: { text: '失敗', cls: 'badge-danger' },
};

/**
 * When a job waiting for quota will continue.
 * @param {string} iso Time the quota resets
 * @returns {string} Readable text
 */
function formatResume(iso) {
  const t = new Date(iso);
  const mins = Math.max(0, Math.round((t.getTime() - Date.now()) / 60000));
  const hhmm = t.toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit' });
  return mins > 0 ? `預計 ${hhmm} 自動繼續（約 ${mins} 分鐘後）` : '額度已重置，即將自動繼續';
}

/**
 * Counts per status, plus when paused or waiting jobs continue.
 * @param {Array<Record<string, any>>} jobs Jobs of the course
 * @param {boolean} paused Whether the course is paused
 * @param {string} [code] Course code for bulk failed-job retry button
 * @returns {string} HTML
 */
function renderStatusBar(jobs, paused, code) {
  const activeJobs = jobs.filter(j => j.status !== 'skipped');
  /** @type {Record<string, number>} */
  const counts = {};
  activeJobs.forEach(j => { counts[j.status] = (counts[j.status] || 0) + 1; });
  const order = ['done', 'running', 'pending', 'quota_wait', 'needs_review', 'failed'];
  const chips = order.filter(k => counts[k]).map(k => `<span class="badge ${STATUS_LABELS[k].cls}">${STATUS_LABELS[k].text} ${counts[k]}</span>`).join('');
  const attnCount = (counts.failed || 0) + (counts.needs_review || 0);
  const retryAllBtn = attnCount && code
    ? `<button class="btn btn-soft btn-sm" data-on-click="retryFailedJobs(${jsAttr(code)})">重試失敗／需審查項目（${attnCount}）</button>` : '';
  const waits = activeJobs.filter(j => j.status === 'quota_wait' && j.cooldown_until).map(j => j.cooldown_until).sort();
  const notes = [];
  if (paused) notes.push('這門課暫停中，按上方「開始生成」才會繼續。');
  else if (waits.length) notes.push(`額度用完的工作會等額度重置，${formatResume(waits[0])}。網頁服務開著就會自己接著跑。`);
  if (counts.failed) notes.push('失敗的工作在冷卻後會由背景自動重試，也可按「重試」立即重新執行。');
  const noteHtml = notes.length ? `<div class="status-note">${notes.join(' ')}</div>` : '';
  return `<div class="status-chips"><strong class="small">共 ${activeJobs.length} 項</strong>${chips}${retryAllBtn}</div>${noteHtml}`;
}

/**
 * Semantic colour token for an artifact type (the same hue as its tile).
 * @param {string} type Artifact type
 * @returns {string} CSS custom property name
 */
function hueFor(type) {
  const t = String(type);
  if (t.includes('audio')) return '--h-audio';
  if (t.includes('video')) return '--h-video';
  if (t.includes('quiz') || t.includes('mock_exam')) return '--h-quiz';
  if (t.includes('flashcards')) return '--h-flash';
  if (t.includes('mind_map')) return '--h-mindmap';
  if (t.includes('infographic')) return '--h-infographic';
  if (t.includes('slide')) return '--h-slides';
  if (t.includes('data_table')) return '--h-table';
  return '--h-report';
}

/**
 * Show the running and waiting jobs of a course in the 進行中 column.
 * @param {Array<Record<string, any>>} jobs Jobs of the course
 * @param {string} code Course code
 */
function renderActiveJobs(jobs, code) {
  /** @type {Record<string, number>} */
  const rank = { running: 0, pending: 1, quota_wait: 2, failed: 3, needs_review: 4 };
  const list = jobs.filter(j => j.status in rank).sort((a, b) => rank[a.status] - rank[b.status]).slice(0, 8);
  /** @type {Record<string, number>} */
  const width = { running: 50, pending: 4, quota_wait: 4, failed: 100, needs_review: 100 };
  /** @type {HTMLElement} */ (document.getElementById('activeJobs')).innerHTML = list.length ? list.map(j => {
    const scope = j.lecture_no === null ? '整門課' : lectureName(j.lecture_no);
    const st = STATUS_LABELS[j.status] || { text: j.status, cls: '' };
    const hue = j.status === 'failed' ? '--danger' : hueFor(j.artifact_type);
    const retryBtn = (j.status === 'failed' || j.status === 'needs_review')
      ? `<button class="btn btn-ghost btn-sm" data-on-click="retryJob(${jsAttr(j.id)}, ${jsAttr(code)})">重試</button>` : '';
    return `<li data-style="--hue:var(${hue})"><div class="job-top"><span>${scope}　${escHtml(j.label || j.artifact_type)}</span><span>${st.text} ${retryBtn}</span></div><div class="bar hue"><i data-style="width:${width[j.status]}%"></i></div></li>`;
  }).join('') : `<li class="small muted">${escHtml(code)} 目前沒有進行中的工作。</li>`;
}

/**
 * One job row: name, version, status, prompt / settings buttons, download and regenerate.
 * @param {Record<string, any>} j Job
 * @param {string} code Course code
 * @param {Record<string, number>} versionsBySlot Newest version per "lecture|type"
 * @param {boolean} [isRecordOnly=false] Whether course runs in record-only mode (Refs: ISSUE-068)
 * @returns {string} HTML
 */
function jobRowHtml(j, code, versionsBySlot, isRecordOnly = false) {
  const st = STATUS_LABELS[j.status] || { text: j.status, cls: '' };
  const scope = j.lecture_no ? `L${pad2(j.lecture_no)}` : '全課程';
  const target = j.rel_path || (j.output_file ? j.output_file.split('/').pop() : null);
  const dlName = target ? (target.split('/').pop() || '') : '';
  const dlLink = target ? `<a href="/api/artifacts/${code}/download/${encodeURI(target)}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">${escHtml((dlName.split('.').pop() || '').toUpperCase())}</a>` : '—';
  const hasOwn = j.style_options ? ' ✱' : '';
  const total = versionsBySlot[`${j.lecture_no}|${j.artifact_type}`] || 1;
  const ver = `<span class="badge ${j.version > 1 ? 'badge-warning' : ''}">v${j.version || 1}</span>` +
    (total > 1 && j.version === total ? `<div class="job-sub">已生成 ${total} 版</div>` : '');
  let statusExtra = '';
  if (j.status === 'quota_wait' && j.cooldown_until) statusExtra = `<div class="job-sub">${formatResume(j.cooldown_until)}</div>`;
  else if ((j.status === 'needs_review' || j.status === 'failed') && j.error_message) statusExtra = `<div class="job-sub">${escHtml(j.error_message.slice(0, 80))}</div>`;
  const lecArg = j.lecture_no === null ? 'null' : j.lecture_no;
  const retryBtn = (j.status === 'failed' || j.status === 'needs_review')
    ? `<button class="btn btn-primary btn-sm" data-on-click="retryJob(${jsAttr(j.id)}, ${jsAttr(code)})">重試</button>` : '';
  const canRegen = (j.status === 'done' || j.status === 'needs_review' || j.status === 'failed') && j.version === total;
  const regenBtn = !canRegen ? ''
    : isRecordOnly
      ? '<button class="btn btn-soft btn-sm" disabled title="record-only 課程未連結筆記本，無法重新生成" data-style="opacity:.55;cursor:not-allowed">重新生成</button>'
      : `<button class="btn btn-soft btn-sm" data-on-click="regenerateArtifact(${jsAttr(code)}, ${lecArg}, ${jsAttr(j.artifact_type)}, { label: ${jsAttr(j.label || j.artifact_type)}, nextVersion: ${total + 1} })">重新生成</button>`;
  return `<tr><td><strong>${escHtml(j.label || j.artifact_type)}</strong><div class="job-sub"><code>${j.artifact_type}</code>　${scope}</div></td><td>${ver}</td>
    <td><span class="badge ${st.cls}">${st.text}</span>${statusExtra}</td>
    <td><button class="btn btn-ghost btn-sm" data-on-click="openPromptEditor(${jsAttr(j.id)}, ${jsAttr(`${scope} - ${j.artifact_type}`)})">Prompt</button><button class="btn btn-ghost btn-sm" data-on-click="openJobOptions(${jsAttr(j.id)})" title="只調整這一份產出的設定">設定${hasOwn}</button></td>
    <td>${dlLink}</td><td><div data-style="display:flex;gap:6px;flex-wrap:wrap">${retryBtn}${regenBtn}</div></td></tr>`;
}

/**
 * Every job grouped by lecture (whole course last); groups that need attention or are busy start open.
 * @param {Record<string, any>} data Course from GET /api/courses/{code}
 * @param {string} code Course code
 * @returns {string} HTML
 */
function jobGroupsHtml(data, code) {
  const jobs = data.jobs || [];
  /** @type {Record<string, number>} */
  const versionsBySlot = {};
  jobs.forEach((/** @type {any} */ j) => {
    const slot = `${j.lecture_no}|${j.artifact_type}`;
    versionsBySlot[slot] = Math.max(versionsBySlot[slot] || 0, j.version || 1);
  });
  const tableHead = '<table><thead><tr><th data-style="width:30%">產物</th><th>版本</th><th>狀態</th><th>Prompt / 設定</th><th>檔案</th><th></th></tr></thead><tbody>';
  /** @type {Map<number | string, Array<Record<string, any>>>} */
  const groups = new Map();
  (data.lectures || []).forEach((/** @type {any} */ l) => groups.set(l.no, []));
  groups.set('course', []);
  jobs.filter((/** @type {any} */ j) => j.status !== 'skipped').forEach((/** @type {any} */ j) => {
    const key = j.lecture_no === null ? 'course' : j.lecture_no;
    let bucket = groups.get(key);
    if (!bucket) {
      bucket = [];
      groups.set(key, bucket);
    }
    bucket.push(j);
  });
  const isRecordOnly = data.profile === 'record-only'; // Refs: ISSUE-068
  /** @param {number | string} no Lecture number or 'course' */
  const topicOf = no => ((data.lectures || []).find((/** @type {any} */ l) => l.no === no) || {}).topic || '';
  return [...groups.entries()].sort((a, b) => Number(a[0] === 'course') - Number(b[0] === 'course') || Number(a[0]) - Number(b[0])).map(([key, list]) => {
    const done = list.filter(j => j.status === 'done').length;
    const attention = list.some(j => ['failed', 'needs_review'].includes(j.status));
    const busy = list.some(j => ['running', 'pending', 'quota_wait'].includes(j.status));
    const title = key === 'course' ? '整門課' : `第 ${pad2(Number(key))} 講・${escHtml(topicOf(key))}`;
    const badge = attention ? 'badge-danger' : !list.length ? '' : done === list.length ? 'badge-success' : 'badge-warning';
    const body = list.length ? `${tableHead}${list.map(j => jobRowHtml(j, code, versionsBySlot, isRecordOnly)).join('')}</tbody></table>` : '<p class="small muted">目前尚未排入此範圍的產出項目。</p>';
    const addBar = !isRecordOnly && typeof addArtifactBarHtml === 'function' ? addArtifactBarHtml(code, key, list) : '';
    return `<details class="job-group" ${attention || busy ? 'open' : ''}>
      <summary><span>${title}</span><span class="badge ${badge}">${done} / ${list.length} 完成${attention ? '・需處理' : ''}</span></summary>
      <div>${body}${addBar}</div></details>`;
  }).join('');
}
