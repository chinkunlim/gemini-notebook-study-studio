// @ts-check
/* Gemini Notebook 學習工作室 — study and UX layer (loaded after studio-app.js).
   Toasts / confirm dialog, the overview built from the study plan, quiz review, explanations,
   mock-exam timer, spaced review, audio resume and the add-course wizard. Uses globals from
   studio-app.js (currentStudyCourse, activeStudyLectureNo, activeQuizVariant, currentQuizData,
   currentQuizAnswers, studyHistory, escHtml, lectureName, selectStudyLecture, loadQuizForChapter)
   and studio-shell.js (go, switchStudyTab, animateRings).
   Moved out to keep files small (SPEC-030 R8): studio-quiz-result.js (quiz results and explanations). */

/* ---------- Toasts and confirm dialog ---------- */
/**
 * Show a short non-blocking message in the corner.
 * @param {string} message Text to show
 * @param {string} type 'info' | 'success' | 'warning' | 'error'
 * @param {number} ms How long it stays, in milliseconds
 */
function showToast(message, type = 'info', ms = 4500) {
  let stack = document.getElementById('toastStack');
  if (!stack) {
    stack = document.createElement('div');
    stack.id = 'toastStack';
    stack.setAttribute('role', 'status');
    stack.setAttribute('aria-live', 'polite');
    document.body.appendChild(stack);
  }
  const el = document.createElement('div');
  el.className = `note ${type}`;
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => el.remove(), ms);
}

/**
 * Ask the user to confirm an action in an in-page dialog (replaces window.confirm).
 * @param {string} message Question to show
 * @param {{okLabel?: string, danger?: boolean}} options Button label and danger styling
 * @returns {Promise<boolean>} True when the user confirms
 */
function askConfirm(message, { okLabel = '確定', danger = false } = {}) {
  return new Promise(resolve => {
    let overlay = document.getElementById('confirmOverlay');
    if (!overlay) {
      overlay = document.createElement('div');
      overlay.id = 'confirmOverlay';
      overlay.innerHTML = `<div id="confirmBox" role="dialog" aria-modal="true"><div id="confirmText"></div>
        <div class="actions"><button id="confirmCancel" class="btn btn-ghost">取消</button><button id="confirmOk" class="btn btn-primary">確定</button></div></div>`;
      document.body.appendChild(overlay);
    }
    const textEl = document.getElementById('confirmText');
    if (textEl) textEl.textContent = message;
    const ok = document.getElementById('confirmOk');
    if (ok) {
      ok.textContent = okLabel;
      ok.className = danger ? 'btn btn-danger' : 'btn btn-primary';
      ok.onclick = () => close(true);
    }
    /**
     * Hide dialog and resolve confirmation promise.
     * @param {boolean} result True if confirmed
     */
    const close = result => { if (overlay) overlay.style.display = 'none'; resolve(result); };
    const cancelBtn = document.getElementById('confirmCancel');
    if (cancelBtn) cancelBtn.onclick = () => close(false);
    overlay.onclick = e => { if (e.target === overlay) close(false); };
    overlay.style.display = 'flex';
    ok?.focus();
  });
}

/* ---------- 研讀總覽: built from the study plan ---------- */
/** @type {Record<string, any> | null} */
let currentPlan = null;
/**
 * A label without its leading emoji (the server's step names start with one; v05 shows plain text).
 * @param {string} text Label from the server
 * @returns {string} Plain label
 */
function plainLabel(text) {
  return String(text || '').replace(/[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE0F}\u{200D}]/gu, '').trim();
}
/** Which part of the learning cycle each step belongs to. */
/** @type {Record<string, string>} */
const STEP_TAGS = { audio: '輸入', guide: '輸入', flashcards: '間隔' };

/**
 * Put HTML into an element when it exists.
 * @param {string} id Element id
 * @param {string} html Content
 * @returns {void}
 */
function setHtmlIfPresent(id, html) {
  const el = document.getElementById(id);
  if (el) el.innerHTML = html;
}

/**
 * Without any course, panels that wait for one show what to do instead of "讀取中…" (SPEC-035 R3).
 * @returns {void}
 */
function renderNoCourseStates() {
  const add = '<button type="button" class="btn btn-soft btn-sm" data-on-click="openAddModal()">加入課程</button>';
  setHtmlIfPresent('todayStatus', '<i class="icon-circle"></i>加入課程後開始打卡');
  setHtmlIfPresent('mistakeList', `<li class="empty-state small muted">還沒有課程，做完測驗後答錯的題目會出現在這裡。${add}</li>`);
  setHtmlIfPresent('cramPanelBody', '<p class="small muted">加入課程並設定考試日期後，這裡會整理考前重點。</p>');
}

/**
 * Load the study plan and draw the overview: learning cycle, progress, exam countdown and the lecture route.
 * @returns {Promise<void>} Resolves when rendered
 */
async function loadTodayPanel() {
  if (!currentStudyCourse) {
    setHtmlIfPresent('todaySteps', '<li class="small muted">還沒有課程，加入課程後這裡會顯示今日學習循環。</li>'
      + '<li><button type="button" class="btn btn-primary btn-sm" data-on-click="openAddModal()">加入第一門課</button></li>');
    renderNoCourseStates();
    /**
     * Set textContent on an element if it exists.
     * @param {string} id Element id
     * @param {string} t Text content
     */
    const setText = (/** @type {string} */ id, /** @type {string} */ t) => { const el = document.getElementById(id); if (el) el.textContent = t; };
    setText('routeCourse', '');
    const ringEl = document.getElementById('masteryRing');
    if (ringEl) ringEl.dataset.p = '0';
    setText('masteryVal', '0%');
    setText('statDone', '0 / 0');
    setText('statAcc', '—');
    setHtmlIfPresent('examBox', '');
    setText('sprintLine', '到「批次排程」加入課程以開始。');
    setHtmlIfPresent('routeList', '');
    return;
  }
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/study/plan`);
    currentPlan = await res.json();
    if (!res.ok) throw new Error(currentPlan?.detail || res.statusText);
  } catch (e) {
    setHtmlIfPresent('todaySteps', `<li class="small muted">讀不到學習計畫：${escHtml((/** @type {Error} */ (e)).message)}</li>`);
    return;
  }
  if (!currentPlan) return;
  renderCycle(currentPlan);
  renderMastery(currentPlan);
  renderExamBox(currentPlan);
  renderRoute(currentPlan);
  examReminder(currentPlan);
  if (typeof animateRings === 'function') animateRings(document.getElementById('view-overview'));
}

/**
 * 學習循環: the steps of the next lecture to study, then today's reviews.
 * @param {Record<string, any>} p Study plan
 */
function renderCycle(p) {
  const tick = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
  const focus = p.lectures.find((/** @type {Record<string, any>} */ l) => p.next && l.lecture_no === p.next.lecture_no) || p.lectures[0];
  const steps = focus ? focus.steps.filter((/** @type {Record<string, any>} */ st) => st.available) : [];
  const dueCards = p.due.flashcards, dueMistakes = p.due.mistakes;
  setHtmlIfPresent('todaySteps', (focus ? `<li class="steps-head">${lectureName(focus.lecture_no)}　${escHtml(focus.topic)}</li>` : '') +
    steps.map((/** @type {Record<string, any>} */ st) => `<li class="${st.done ? 'done' : ''}" data-style="cursor:pointer" data-on-click="goToStep(${focus.lecture_no}, ${jsAttr(st.step)})"><span class="check">${tick}</span><span class="step-text">${escHtml(plainLabel(st.label))}</span><span class="tag">${STEP_TAGS[st.step] || '提取'}</span></li>`).join('') +
    `<li class="${dueCards ? '' : 'done'}" data-style="cursor:pointer" data-on-click="startReviewSession()"><span class="check">${tick}</span><span class="step-text">複習 ${dueCards} 張到期學習卡</span><span class="tag">間隔</span></li>` +
    (dueMistakes ? `<li data-style="cursor:pointer" data-on-click="switchStudyTab('mistakes')"><span class="check">${tick}</span><span class="step-text">看 ${dueMistakes} 題錯題</span><span class="tag warn">弱點</span></li>` : '') +
    (!steps.length && !p.next ? '<li class="small muted">這門課的步驟都完成了，做模擬考或複習錯題來檢查自己。</li>' : ''));
}

/**
 * 掌握程度: overall progress, finished lectures and the last 7 days' quiz accuracy.
 * @param {Record<string, any>} p Study plan
 */
function renderMastery(p) {
  const n = p.lectures.length;
  const avg = n ? Math.round(p.lectures.reduce((/** @type {number} */ a, /** @type {Record<string, any>} */ l) => a + l.percent, 0) / n) : 0;
  const rc = document.getElementById('routeCourse'); if (rc) rc.textContent = p.code;
  const mr = document.getElementById('masteryRing'); if (mr) mr.dataset.p = String(avg);
  const mv = document.getElementById('masteryVal'); if (mv) mv.textContent = `${avg}%`;
  const sd = document.getElementById('statDone'); if (sd) sd.textContent = `${p.lectures.filter((/** @type {Record<string, any>} */ l) => l.percent >= 100).length} / ${n}`;
  const weekAgo = Date.now() - 7 * 86400000;
  const recent = (studyHistory || []).filter((/** @type {Record<string, any>} */ h) => h.total_questions && new Date(h.created_at).getTime() >= weekAgo);
  const sa = document.getElementById('statAcc');
  if (sa) {
    sa.textContent = recent.length
      ? `${Math.round(recent.reduce((/** @type {number} */ a, /** @type {Record<string, any>} */ h) => a + h.score / h.total_questions, 0) / recent.length * 100)}%` : '—';
  }
}

/**
 * What to focus on at this distance from the exam.
 * @param {number} days Days left
 * @returns {string} Advice
 */
function examTip(days) {
  if (days < 0) return '考試日期已過，可以改成下一次考試。';
  if (days === 0) return '今天考試：只看錯題和重點，相信自己。';
  if (days <= 1) return '明天考試：複習錯題與學習卡，早點休息。';
  if (days <= 7) return '最後一週：集中在錯題、到期學習卡和一回模擬考。';
  if (days <= 14) return '考前兩週：每天一回測驗，弱的章節先補。';
  if (days <= 30) return '考前一個月：開始全課複習，每週一次模擬考。';
  return '還有時間：照章節路線穩定前進，每天一點點。';
}

/**
 * 考試倒數 in the check-in card, or a date field to set the exam date right here.
 * @param {Record<string, any>} p Study plan
 */
function renderExamBox(p) {
  const box = document.getElementById('examBox');
  const line = document.getElementById('sprintLine');
  if (!box || !line) return;
  if (p.days_left === null) {
    box.innerHTML = `<span class="field-label">考試倒數</span>
      <p class="small muted" data-style="margin-bottom:8px">在這門課的設定填考試日期，研讀計畫與提醒會跟著倒數。</p>
      <button class="btn btn-soft btn-sm" data-on-click="openExamSetting()">到課程設定填寫</button>`;
    line.textContent = '今天先完成學習循環裡最重要的三件事。';
    return;
  }
  const d = Math.max(0, p.days_left), soon = p.days_left >= 0 && p.days_left <= 7;
  box.innerHTML = `<div class="exam ${soon ? 'soon' : ''}"><div class="exam-days"><b class="num">${d}</b><span>天後考試</span></div>
    <div data-style="min-width:0"><div class="small muted num">${escHtml(p.exam_date)}　<button class="link-btn" data-on-click="openExamSetting()">到課程設定修改</button></div>
    <div class="exam-tip">${escHtml(examTip(p.days_left))}</div></div></div>`;
  line.textContent = p.days_left < 0 ? examTip(p.days_left) : `距離考試還有 ${d} 天。${examTip(p.days_left)}`;
}

/**
 * Open this course's settings on 批次排程 with the 考試日期 field in view and highlighted
 * (the exam date is a course setting, so it is changed in one place only).
 */
function openExamSetting() {
  if (!currentStudyCourse) return;
  const code = currentStudyCourse.code;
  const already = activeCourseCode === code && document.querySelector('#detailOptions [data-opt="exam_date"]');
  activeCourseCode = code;  // so opening 批次排程 does not load another course first
  go('queue');
  setTimeout(() => {
    if (!already) viewCourseDetail(code);
    const optBox = /** @type {HTMLDetailsElement | null} */ (document.getElementById('detailOptionsBox'));
    if (optBox) optBox.open = true;
    const t0 = Date.now();
    /** Check every 150 ms (up to 4 s) for the exam-date field, then scroll to it and highlight it. */
    const wait = () => {
      const field = /** @type {HTMLElement | null} */ (document.querySelector('#detailOptions [data-opt="exam_date"]'));
      if (!field) { if (Date.now() - t0 < 4000) setTimeout(wait, 150); return; }
      const label = field.closest('.opt-field');
      if (!label) return;
      label.scrollIntoView({ behavior: 'smooth', block: 'center' });
      label.classList.add('flash-field');
      setTimeout(() => { label.classList.remove('flash-field'); field.focus({ preventScroll: true }); }, 900);
    };
    wait();
  }, 320);
}

/**
 * Once a day, remind about the exam when it is two weeks away or closer.
 * @param {Record<string, any>} p Study plan
 */
function examReminder(p) {
  if (p.days_left === null || p.days_left < 0 || p.days_left > 14) return;
  const key = `examNotice:${p.code}`, today = new Date().toDateString();
  if (prefLoad(key, '') === today) return;
  prefSave(key, today);
  showToast(`${p.days_left === 0 ? '今天考試' : `距離考試還有 ${p.days_left} 天`}。${examTip(p.days_left)}`, p.days_left <= 3 ? 'warning' : 'info', 9000);
}

/**
 * 章節路線: every lecture with its progress ring, steps (one click away) and a slot for memory strength.
 * @param {Record<string, any>} p Study plan
 */
function renderRoute(p) {
  /**
   * Build progress ring HTML for percentage n.
   * @param {number} n Completion percent
   * @returns {string} HTML string
   */
  const ring = n => `<span class="ring" data-p="${n}"><svg viewBox="0 0 44 44"><circle class="bg" cx="22" cy="22" r="19"/><circle class="fg" cx="22" cy="22" r="19"/></svg><b>${n}</b></span>`;
  setHtmlIfPresent('routeList', p.lectures.map((/** @type {Record<string, any>} */ l) => {
    const current = p.next && p.next.lecture_no === l.lecture_no;
    const tag = l.percent >= 100 ? '<span class="tag good">完成</span>' : current ? '<span class="tag">研讀中</span>' : l.percent > 0 ? '<span class="tag warn">進行中</span>' : '<span class="tag">未開始</span>';
    const chips = l.steps.map((/** @type {Record<string, any>} */ st) => {
      const cls = !st.available ? 'na' : (st.done ? 'done' : 'todo');
      const click = st.available ? `data-on-click="goToStep(${l.lecture_no}, ${jsAttr(st.step)})"` : 'disabled';
      return `<button class="step-chip ${cls}" ${click} title="${st.available ? (st.done ? '已完成' : '還沒做') : '尚未生成'}">${st.done ? '✓ ' : ''}${escHtml(plainLabel(st.label))}</button>`;
    }).join('');
    return `<div class="route-row ${current ? 'current' : ''}">${ring(l.percent)}
      <button class="route-title" data-on-click="selectStudyLecture(${l.lecture_no}); go('studio')"><span class="path-title">${escHtml(l.topic)}</span><span class="path-meta">${lectureName(l.lecture_no)}　·　完成 ${l.percent}%</span></button>
      <div class="step-chips">${chips}</div><div class="route-mem" data-mem="${l.lecture_no}"></div>${tag}</div>`;
  }).join('') || '<p class="small muted">這門課還沒有講次。</p>');
}

/**
 * Jump to the lecture and tab for one study step.
 * @param {number} lectureNo Lecture number
 * @param {string} step Step key such as 'audio', 'guide', 'quiz_1', 'flashcards'
 */
function goToStep(lectureNo, step) {
  /** @type {Record<string, string>} */
  const tabMap = { audio: 'audio', guide: 'reports', flashcards: 'flashcards' };
  const tab = tabMap[step] || 'quiz';
  selectStudyLecture(lectureNo);
  switchStudyTab(tab);
  if (tab === 'quiz') setTimeout(() => loadQuizForChapter(step), 300);
}

/**
 * Mark the current lecture's listening or reading step done (or undone).
 * @param {string} step 'audio' or 'guide'
 * @param {boolean} done True to mark done
 * @returns {Promise<void>} Resolves after saving
 */
async function markStep(step, done = true) {
  if (!currentStudyCourse || activeStudyLectureNo === null) return;
  const res = await fetch(`/api/courses/${currentStudyCourse.code}/study/progress`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lecture_no: activeStudyLectureNo, step, done }),
  });
  if (res.ok) { showToast(done ? '已記錄完成，下一步會出現在「研讀總覽」' : '已取消完成標記', 'success'); loadTodayPanel(); }
  else showToast('記錄失敗', 'error');
}

/* ---------- Quiz: results, retry wrong only, explanations ---------- */
/** @type {Array<number>} */
let lastWrongIndexes = [];

/** @type {Map<string, any>} */
let savedExplanations = new Map();

/* Mock-exam timer, flashcards, audio resume, and add-course wizard live in studio-study-extras.js. */
