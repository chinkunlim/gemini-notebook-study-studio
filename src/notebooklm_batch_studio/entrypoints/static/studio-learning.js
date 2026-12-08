// @ts-check
/* Gemini Notebook 學習工作室 — learning-psychology layer for the study portal.
   - Forgetting curve: memory strength per lecture on the overview, weakest first (spacing).
   - Habit: study streak and a 4-week heatmap (goal gradient, habit formation).
   - Zeigarnik effect: "上次停在…" card that resumes unfinished work.
   - Metacognition: rate confidence before answering; "sure but wrong" questions are flagged.
   - Interleaving: mixed review across lectures.  Generation effect: hide choices / write before flipping.
   - Peak-end: a result summary that compares with the last attempt. (The focus timer is in studio-focus.js.)
   - Socratic tutor (Gemini Notebook chat that guides with questions).
   Uses globals from studio-app.js / studio.js / studio-shell.js: currentStudyCourse, activeStudyLectureNo,
   activeQuizVariant, currentQuizData, escHtml, showToast, selectStudyLecture, switchStudyTab,
   loadQuizForChapter, renderQuizQuestions, quizQuestions, loadTodayPanel, loadFlashcardsViewer, selectChoice.
   Moved out to keep files small (SPEC-030 R8): studio-tutor.js (tutor chat and mixed review). */

/* ---------- Helpers ---------- */
/**
 * Build a course API URL.
 * @param {string} path Path after /api/courses/<code>
 * @returns {string} URL
 */
function courseApi(path) {
  return `/api/courses/${encodeURIComponent(currentStudyCourse.code)}${path}`;
}

/**
 * Two-digit lecture label, e.g. "L03".
 * @param {number|null} no Lecture number
 * @returns {string} Label
 */
function lecLabel(no) {
  return no === null || no === undefined ? '全課' : `L${String(no).padStart(2, '0')}`;
}

/* ---------- Zeigarnik: remember where the student stopped ---------- */
/**
 * Remember the current place (course, lecture, tab, quiz, answered count) with the recorded preferences.
 * @param {Record<string, any>} extra Fields to merge, e.g. {tab: 'quiz'} or {answered: 12}
 */
function rememberPlace(extra) {
  if (!currentStudyCourse) return;
  try {
    const key = `place:${currentStudyCourse.code}`;
    const prev = JSON.parse(prefLoad(key, '{}'));
    const place = { ...prev, lecture: activeStudyLectureNo, variant: activeQuizVariant, at: Date.now() };
    // The answered count belongs to one quiz: drop it when the lecture, quiz or tab changes.
    if (prev.lecture !== place.lecture || prev.variant !== place.variant || (extra.tab && extra.tab !== 'quiz')) {
      delete place.answered;
    }
    Object.assign(place, extra);
    prefSave(key, JSON.stringify(place));
  } catch (e) { /* storage blocked: nothing to remember */ }
}

/**
 * Read the remembered place for the current course.
 * @returns {{ course?: string, lecture?: number | null, tab?: string, answered?: number, variant?: string, [key: string]: any } | null} Saved place or null
 */
function savedPlace() {
  try {
    return JSON.parse(prefLoad(`place:${currentStudyCourse.code}`, 'null'));
  } catch (e) {
    return null;
  }
}

/** Tab names shown in the resume card. */
/** @type {Record<string, string>} */
const TAB_NAMES = { reader: '講義', audio: '語音摘要', quiz: '測驗', mistakes: '錯題', flashcards: '學習卡', reports: '報告', tutor: 'AI 家教', qa_notes: '問答筆記' };

/**
 * Resume the remembered place.
 */
function resumePlace() {
  const place = savedPlace();
  if (!place) return;
  selectStudyLecture(place.lecture ?? null);
  switchStudyTab(place.tab || 'quiz');
  if (place.tab === 'quiz' && place.variant) loadQuizForChapter(place.variant);
}

/* ---------- Forgetting curve, streak and this week on the overview ---------- */
/**
 * Fill the overview with the activity and memory data: 今日打卡 (status, streak, week, 4-week heatmap),
 * memory strength on each lecture of 章節路線, and 掌握程度's "review this first".
 * @returns {Promise<void>}
 */
async function renderMemoryPanel() {
  if (!currentStudyCourse) return;
  let data;
  try {
    const res = await fetch(courseApi('/study/memory'));
    if (!res.ok) return;
    data = await res.json();
  } catch (e) {
    return;
  }
  renderCheckin(data);
  /** @type {Record<string, string>} */
  const levels = { strong: '穩固', fading: '開始遺忘', weak: '快忘了' };
  data.lectures.forEach((/** @type {Record<string, any>} */ l) => {
    const slot = document.querySelector(`#routeList [data-mem="${l.no}"]`);
    if (!slot) return;
    slot.innerHTML = l.percent === null ? '<span class="mem-val">還沒練習</span>'
      : `<div class="mem-bar ${l.level}" title="距上次練習 ${l.days_since} 天"><span data-style="width:${l.percent}%"></span></div><span class="mem-val ${l.level}">記憶 ${l.percent}% ${levels[l.level]}</span>`;
  });
  const weakest = data.lectures.filter((/** @type {Record<string, any>} */ l) => l.percent !== null && l.level !== 'strong').sort((/** @type {Record<string, any>} */ a, /** @type {Record<string, any>} */ b) => a.percent - b.percent)[0];
  const weakBox = document.getElementById('weakestBox');
  if (weakBox) {
    weakBox.innerHTML = weakest
      ? `<span class="field-label">最需要複習</span><button class="btn btn-soft" data-on-click="selectStudyLecture(${weakest.no}); switchStudyTab('flashcards')">${lecLabel(weakest.no)}　記憶 ${weakest.percent}%</button>`
      : '<span class="field-label">最需要複習</span><p class="small muted">做完測驗或翻過學習卡後，這裡會指出最快忘記的一講。</p>';
  }
}

/**
 * 今日打卡: today's status, the streak, and a four-week calendar (Monday to Sunday, this week last).
 * @param {{streak: number, studied_today: boolean, heatmap: Array<{date: string, count: number}>}} data Activity data
 */
function renderCheckin(data) {
  const streakEl = document.getElementById('streakNum');
  if (streakEl) streakEl.textContent = String(data.streak);
  const status = document.getElementById('todayStatus');
  if (status) {
    status.classList.toggle('done', data.studied_today);
    status.innerHTML = data.studied_today ? '<i class="icon-circle-check"></i>今天已打卡' : '<i class="icon-circle"></i>今天還沒開始，做一點點就打卡';
  }
  const counts = new Map(data.heatmap.map(d => [d.date, d.count]));
  const today = new Date();
  /**
   * Format a Date as YYYY-MM-DD.
   * @param {Date} d Date object
   * @returns {string} ISO date string
   */
  const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const monday = new Date(today); monday.setDate(today.getDate() - ((today.getDay() + 6) % 7));
  const start = new Date(monday); start.setDate(monday.getDate() - 21);
  // a four-week calendar: 一 … 日 columns, one row per week, this week last
  let cells = ['一', '二', '三', '四', '五', '六', '日'].map(n => `<span class="cal-head">${n}</span>`).join('');
  for (let i = 0; i < 28; i++) {
    const d = new Date(start); d.setDate(start.getDate() + i);
    const n = counts.get(iso(d)) || 0, future = d > today && iso(d) !== iso(today);
    const level = n === 0 ? 0 : Math.min(4, Math.ceil(n / 2));
    const label = d.getDate() === 1 ? `${d.getMonth() + 1}/1` : d.getDate();
    // aria-label and the dot marks (studio-states.css) say the level without relying on colour (SPEC-032 R16)
    cells += `<span class="cal-day h${level}${iso(d) === iso(today) ? ' today' : ''}${future ? ' future' : ''}" role="img" aria-label="${iso(d)}：學習 ${n} 次" title="${iso(d)}：${n} 次">${label}</span>`;
  }
  const calEl = document.getElementById('checkinCal');
  if (calEl) calEl.innerHTML = cells;
  const weekDays = [...Array(7).keys()].filter(i => { const d = new Date(monday); d.setDate(monday.getDate() + i); return (counts.get(iso(d)) || 0) > 0; }).length;
  const total = data.heatmap.reduce((a, d) => a + d.count, 0);
  const statsEl = document.getElementById('checkinStats');
  if (statsEl) {
    statsEl.innerHTML = `<div><b class="num">${counts.get(iso(today)) || 0}</b><span>今天學習次數</span></div>
    <div><b class="num">${weekDays} / 7</b><span>本週學習天數</span></div><div><b class="num">${total}</b><span>近四週次數</span></div>`;
  }
}

/* ---------- Metacognition: confidence before answering ---------- */
/** Confidence per question index for the quiz on screen. */
window.quizConfidence = {};

/**
 * Add "很確定 / 不太確定 / 用猜的" buttons to every question card.
 */
function addConfidenceButtons() {
  window.quizConfidence = {};
  quizQuestions().forEach((/** @type {any} */ q, /** @type {number} */ i) => {
    const exp = document.getElementById(`explanation-${i}`);
    const card = exp && exp.parentElement;
    if (!card || !exp || card.querySelector('.confidence-row')) return;
    const row = document.createElement('div');
    row.className = 'confidence-row';
    row.innerHTML = '<span>作答前，你有多確定？</span>' +
      [['sure', '很確定'], ['unsure', '不太確定'], ['guess', '用猜的']]
        .map(([v, label]) => `<button type="button" data-v="${v}" data-on-click="setConfidence(${i}, ${jsAttr(v)}, this)">${label}</button>`).join('');
    exp.before(row);
  });
}

/**
 * Store the confidence for one question and highlight the chosen button.
 * @param {number} i Question index
 * @param {string} value 'sure' | 'unsure' | 'guess'
 * @param {HTMLElement} btn The clicked button
 */
function setConfidence(i, value, btn) {
  if (!window.quizConfidence) window.quizConfidence = {};
  window.quizConfidence[i] = value;
  btn.parentElement?.querySelectorAll('button').forEach(b => b.classList.toggle('on', b === btn));
}

/**
 * Count the confidence ratings that matter for review.
 * @param {Array<number>} wrong Indexes answered wrong
 * @param {number} total Question count
 * @returns {{sure_wrong: number, guess_right: number, rated: number}|null} {sure_wrong, guess_right, rated} or null when nothing was rated
 */
function confidenceSummary(wrong, total) {
  const qc = window.quizConfidence || {};
  const rated = Object.keys(qc).length;
  if (!rated) return null;
  let sureWrong = 0;
  let guessRight = 0;
  for (let i = 0; i < total; i++) {
    const c = qc[i];
    if (c === 'sure' && wrong.includes(i)) sureWrong += 1;
    if (c === 'guess' && !wrong.includes(i)) guessRight += 1;
  }
  return { sure_wrong: sureWrong, guess_right: guessRight, rated };
}

/* ---------- Peak-end: a result that compares with last time ---------- */
/** @type {{score: number, total_questions: number, [key: string]: any} | null} */
let previousAttempt = null;

/**
 * Remember the last attempt of this quiz before a new one starts (for the comparison).
 * @returns {Promise<void>}
 */
async function loadPreviousAttempt() {
  previousAttempt = null;
  try {
    const lec = activeQuizVariant === 'mixed_review' ? '' : `?lecture_no=${activeStudyLectureNo ?? ''}`;
    const res = await fetch(courseApi(`/study/history${lec}`));
    if (!res.ok) return;
    const same = (await res.json()).filter((/** @type {Record<string, any>} */ a) => a.quiz_variant === activeQuizVariant);
    same.sort((/** @type {Record<string, any>} */ a, /** @type {Record<string, any>} */ b) => String(b.created_at).localeCompare(String(a.created_at)));
    previousAttempt = same[0] || null;
  } catch (e) { /* no comparison */ }
}

/**
 * Add the comparison with last time and the confidence findings to the result card.
 * @param {HTMLElement} box Result card
 * @param {number} score Correct answers
 * @param {number} total Question count
 * @param {Array<number>} wrong Wrong indexes
 */
function decorateQuizResult(box, score, total, wrong) {
  const lines = [];
  if (previousAttempt && previousAttempt.total_questions === total) {
    const diff = score - previousAttempt.score;
    lines.push(diff > 0 ? `比上次多對 ${diff} 題，進步看得見。` : diff === 0 ? '和上次一樣，把錯題弄懂就能往上走。' : `比上次少對 ${-diff} 題，間隔一段時間再測很正常，這正是在練記憶。`);
  } else if (!previousAttempt) {
    lines.push('第一次完成這份測驗。明天再做一次，記得會更牢。');
  }
  const summary = confidenceSummary(wrong, total);
  const sureWrong = wrong.filter(i => (window.quizConfidence || {})[i] === 'sure');
  if (sureWrong.length) {
    lines.push(`有 ${sureWrong.length} 題你「很確定」卻答錯（第 ${sureWrong.map(i => i + 1).join('、')} 題）：這是最值得弄懂的誤解，看完解析印象會特別深。`);
  }
  if (summary && summary.guess_right) lines.push(`有 ${summary.guess_right} 題是猜對的，下次複習時別跳過。`);
  if (!lines.length) return;
  box.insertAdjacentHTML('beforeend', `<div class="result-notes">${lines.map(l => `<div>${escHtml(l)}</div>`).join('')}</div>`);
  previousAttempt = { score, total_questions: total };
}

/* ---------- Generation effect: hide the choices until the student has recalled ---------- */
let hideChoices = false;

/**
 * Turn "先回想再看選項" on or off and apply it to the quiz on screen.
 * @param {boolean} on True to hide choices
 */
function setHideChoices(on) {
  hideChoices = on;
  prefSave('hideChoices', on ? '1' : '0');
  applyHideChoices();
}

/**
 * Hide (or show) every question's choices behind a "show" button.
 */
function applyHideChoices() {
  quizQuestions().forEach((/** @type {any} */ q, /** @type {number} */ i) => {
    const first = document.getElementById(`choice-${i}-0`);
    const wrap = first && first.parentElement;
    if (!wrap) return;
    wrap.classList.toggle('choices-hidden', hideChoices);
    if (hideChoices && !wrap.previousElementSibling?.classList.contains('reveal-btn')) {
      wrap.insertAdjacentHTML('beforebegin', '<button type="button" class="btn btn-soft btn-sm reveal-btn" data-on-click="revealChoices(this)">先在心裡回答，再按這裡看選項</button>');
    }
    if (!hideChoices) wrap.previousElementSibling?.classList.contains('reveal-btn') && wrap.previousElementSibling.remove();
  });
}

/**
 * Put the quiz tools (mixed review, hide-choices switch) above the questions.
 */
function addQuizTools() {
  const bar = document.getElementById('quizKindButtons');
  if (!bar || bar.querySelector('.mixed-btn')) return;
  bar.insertAdjacentHTML('beforeend', `
    <button type="button" class="reader-pill-btn mixed-btn${activeQuizVariant === 'mixed_review' ? ' on' : ''}" data-on-click="startMixedReview()" title="從學過的各講隨機抽題（交錯練習）">混合複習</button>
    <label class="hide-toggle"><input type="checkbox" ${hideChoices ? 'checked' : ''} data-on-change="setHideChoices(this.checked)"> 先回想再看選項</label>`);
}

/* ---------- Interleaving: mixed review across lectures ---------- */

/* ---------- Tutor ---------- */

/* ---------- Flashcards: write the answer before flipping ---------- */
/**
 * Add a "write your answer first" box above the flashcard.
 */
function addRecallBox() {
  const box = document.getElementById('flashcardsViewerContainer');
  if (!box || box.querySelector('.recall-box') || !box.querySelector('.flashcard')) return;
  box.insertAdjacentHTML('afterbegin', '<textarea class="recall-box text-area" rows="2" placeholder="先寫下（或在心裡說出）你的答案，再翻面對照：自己想出來的比直接看更記得住。"></textarea>');
}

/* ---------- Wire into the existing page ---------- */
/**
 * Wrap an existing global function so extra work runs after it.
 * @param {string} name Global function name
 * @param {function(...*): *} after Called with the same arguments after the original finishes
 */
function runAfter(name, after) {
  const win = /** @type {Record<string, any>} */ (window);
  const original = win[name];
  if (typeof original !== 'function') return;
  /**
   * Invoke the original global function and then run the add-on callback.
   * @param {...any} args Forwarded arguments
   * @returns {Promise<any>} Result of the original function
   */
  win[name] = async function (...args) {
    const result = await original.apply(this, args);
    try { await after(...args); } catch (e) { console.warn(`${name} add-on failed`, e); }
    return result;
  };
}

document.addEventListener('DOMContentLoaded', () => {
  hideChoices = prefLoad('hideChoices', '0') === '1';
  runAfter('loadTodayPanel', renderMemoryPanel);
  runAfter('loadFlashcardsViewer', addRecallBox);
  runAfter('renderFlashcard', addRecallBox);
  runAfter('renderQuizQuestions', async () => {
    addQuizTools();
    addConfidenceButtons();
    applyHideChoices();
    await loadPreviousAttempt();
  });
  runAfter('selectChoice', () => rememberPlace({ tab: 'quiz', answered: Object.keys(currentQuizAnswers).length }));
  const win = /** @type {Record<string, any>} */ (window);
  const loadQuiz = win.loadQuizForChapter;
  win.loadQuizForChapter = (/** @type {string|null} */ variant) => (variant === 'mixed_review' ? startMixedReview() : loadQuiz(variant));
});

/**
 * Populate the inline lecture switcher dropdown in the Study view.
 * @returns {void}
 */
function syncStudyLectureSwitcher() {
  const select = /** @type {HTMLSelectElement | null} */ (document.getElementById('studyLectureSelect'));
  if (!select) return;
  const course = typeof currentStudyCourse !== 'undefined' ? currentStudyCourse : null;
  if (!course) { select.innerHTML = ''; return; }
  const opts = ['<option value="all">全課程總覽</option>'];
  (course.lectures || []).forEach((/** @type {Record<string, any>} */ l) => {
    const label = `L${String(l.no).padStart(2, '0')} ${l.topic || l.title || ''}`.trim();
    opts.push(`<option value="${l.no}">${escHtml(label)}</option>`);
  });
  select.innerHTML = opts.join('');
  select.value = activeStudyLectureNo === null ? 'all' : String(activeStudyLectureNo);
  if (typeof renderLecturePopover === 'function') renderLecturePopover();
}

/**
 * Jump directly to a chosen lecture number or 'all' from the inline switcher.
 * @param {string} value 'all' or numeric lecture number
 * @returns {void}
 */
function jumpToStudyLecture(value) {
  if (typeof selectStudyLecture !== 'function') return;
  selectStudyLecture(value === 'all' ? null : Number(value));
}

/**
 * Step to the previous or next lecture in the active course.
 * @param {number} delta -1 for previous, +1 for next
 * @returns {void}
 */
function stepStudyLecture(delta) {
  const course = typeof currentStudyCourse !== 'undefined' ? currentStudyCourse : null;
  if (!course || !course.lectures?.length || typeof selectStudyLecture !== 'function') return;
  const nos = [null, ...course.lectures.map((/** @type {Record<string, any>} */ l) => l.no)];
  const idx = nos.indexOf(activeStudyLectureNo);
  const nextIdx = Math.max(0, Math.min(nos.length - 1, (idx === -1 ? 0 : idx) + delta));
  selectStudyLecture(nos[nextIdx]);
}

/**
 * Show the hidden choices that follow this "answer in your head first" button, then drop the button.
 * @param {HTMLElement} btn The reveal button
 */
function revealChoices(btn) {
  if (btn.nextElementSibling) btn.nextElementSibling.classList.remove('choices-hidden');
  btn.remove();
}
