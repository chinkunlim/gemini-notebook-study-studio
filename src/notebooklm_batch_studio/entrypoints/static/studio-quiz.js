// @ts-check
/* studio-quiz.js — 測驗 in the study studio: pick a quiz variant, show one question at a time, grade and submit an attempt (split from studio-app.js, SPEC-030 R8). */

/**
 * The finished quizzes for the current scope, newest version of each.
 * @returns {Array<{type: string, label: string, variant: string, version: number}>} Quizzes
 */
function availableQuizzes() {
  const isCourse = activeStudyLectureNo === null;
  return (QUIZ_KINDS[isCourse ? 'course' : 'lecture'] || []).map((/** @type {Array<string>} */ [type, label]) => {
    const job = (currentStudyCourse.jobs || [])
      .filter((/** @type {Record<string, any>} */ j) => j.artifact_type === type && j.status === 'done' && j.output_file
        && (isCourse ? j.lecture_no === null : j.lecture_no === activeStudyLectureNo))
      .sort((/** @type {Record<string, any>} */ a, /** @type {Record<string, any>} */ b) => (b.version || 1) - (a.version || 1))[0];
    // The quiz files are named "<variant>[_vN]_quiz.json"; that prefix selects the newest version.
    const variant = job ? job.output_file.split('/').pop().replace(/_quiz\.json$/, '') : null;
    return { type, label, variant, version: job ? job.version || 1 : null };
  }).filter((/** @type {Record<string, any>} */ k) => k.variant);
}

/**
 * Fetch and render a single quiz variant once selected, adding mock-exam timer banner when needed.
 * @param {HTMLElement} container Quiz container element
 * @param {string} variant Selected quiz variant name
 * @returns {Promise<void>} Resolves when quiz questions are rendered
 */
async function fetchAndRenderQuizVariant(container, variant) {
  const code = currentStudyCourse.code, lecNo = activeStudyLectureNo !== null ? activeStudyLectureNo : 0;
  try {
    const res = await fetch(`/api/courses/${code}/lectures/${lecNo}/quiz/${encodeURIComponent(variant)}?with_answers=true`);
    if (!res.ok) throw new Error('尚無此測驗資料');
    currentQuizData = await res.json();
    currentQuizAnswers = {};
    const payload = currentQuizData.quiz || currentQuizData.json_data;
    const questions = payload && payload.questions;
    if (!questions || questions.length === 0) {
      container.innerHTML = '<div class="empty-state">這份測驗沒有題目，可到「批次排程」重新生成。</div>';
      return;
    }
    renderQuizQuestions(payload, variant);
    if (variant.startsWith('course_')) {
      const n = questions.length;
      container.insertAdjacentHTML('afterbegin',
        `<div class="plan-card row" data-style="justify-content:space-between;flex-wrap:wrap;margin-bottom:var(--s3)">
           <span class="small">模擬考模式：限時 ${Math.round(n * 1.5)} 分鐘，交卷前看不到答案，交卷後顯示各章答對率。</span>
           <button class="btn btn-primary btn-sm" data-on-click="startMockTimer(${n}); removeClosest(this, '.plan-card')">開始計時</button></div>`);
    }
  } catch (e) {
    container.innerHTML = '<div class="empty-state">這份測驗還沒生成，可到「批次排程」排入生成。</div>';
  }
}

/**
 * Show the quiz chooser and load one quiz (the first available when none is given).
 * @param {string|null} variant Quiz file variant
 * @returns {Promise<void>} Resolves when quiz UI is updated
 */
async function loadQuizForChapter(variant) {
  stopMockTimer();
  if (!currentStudyCourse) return;
  const kinds = availableQuizzes();
  if (!variant || !kinds.some(k => k.variant === variant)) variant = kinds.length ? kinds[0].variant : null;
  activeQuizVariant = variant;
  const kindBtns = document.getElementById('quizKindButtons');
  if (kindBtns) {
    kindBtns.innerHTML = kinds.map(k =>
      `<button type="button" class="reader-pill-btn${k.variant === variant ? ' on' : ''}" data-on-click="loadQuizForChapter(${jsAttr(k.variant)})">${k.label}${k.version > 1 ? ` v${k.version}` : ''}</button>`).join('');
  }
  const container = /** @type {HTMLElement} */ (document.getElementById('quizContainer'));
  const scoreHeader = document.getElementById('quizScoreHeader');
  if (scoreHeader) scoreHeader.textContent = '';
  const actionBar = document.getElementById('quizActionBar');
  if (actionBar) actionBar.style.display = 'none';
  container.innerHTML = '<p class="loading-line">正在載入題目與解析…</p>';
  if (!variant) {
    container.innerHTML = `<div class="empty-state">這個範圍還沒有完成的測驗。<br>可到「批次排程」的「產出內容」勾選後生成。<br><button class="btn btn-soft" data-on-click="go('queue')">前往批次排程</button></div>`;
    return;
  }
  await fetchAndRenderQuizVariant(container, variant);
}

/**
 * Show only one question card at index idx and update pager buttons.
 * @param {number} idx Target 0-based question index
 */
function showQuizQuestion(idx) {
  const cards = [...document.querySelectorAll('#quizContainer .q-card')];
  if (!cards.length) return;
  currentQuizIndex = Math.max(0, Math.min(cards.length - 1, idx));
  cards.forEach((c, i) => { (/** @type {HTMLElement} */ (c)).hidden = i !== currentQuizIndex; });
  const meta = document.getElementById('quizPagerMeta');
  if (meta) meta.textContent = `第 ${currentQuizIndex + 1} / ${cards.length} 題`;
  const prev = /** @type {HTMLButtonElement | null} */ (document.getElementById('quizPrevBtn'));
  const next = /** @type {HTMLButtonElement | null} */ (document.getElementById('quizNextBtn'));
  if (prev) prev.disabled = currentQuizIndex === 0;
  if (next) next.disabled = currentQuizIndex >= cards.length - 1;
}

/**
 * Step to the previous (-1) or next (+1) question in single-question quiz mode.
 * @param {number} delta -1 or 1
 */
function stepQuizQuestion(delta) {
  showQuizQuestion(currentQuizIndex + delta);
}

/**
 * Draw every question of a quiz (choices reshuffled on every attempt).
 * @param {{questions: Array<Record<string, any>>}} quiz Quiz data
 * @param {string} variant Quiz variant (unused here; kept for add-ons that wrap this function)
 */
function renderQuizQuestions(quiz, variant) {
  const container = /** @type {HTMLElement} */ (document.getElementById('quizContainer'));
  container.innerHTML = '';
  currentQuizAnswers = {};
  currentQuizIndex = 0;
  quizSubmitted = false;
  clearTimeout(quizAutoTimer);
  // New choice order on every attempt (first try, full retake and wrong-only retake).
  quiz.questions = quiz.questions.map(q => shuffleQuestion(/** @type {{choices?: Array<any>, answer_index: number}} */ (q)));
  quiz.questions.forEach((q, qIdx) => {
    const card = document.createElement('div');
    card.className = 'q-card';
    card.dataset.qidx = String(qIdx);
    const choices = (q.choices || []).map((/** @type {Record<string, any> | string} */ c, /** @type {number} */ cIdx) => {
      const choiceText = typeof c === 'object' && c !== null && c.text !== undefined ? c.text : c;
      return `<div class="choice-btn" id="choice-${qIdx}-${cIdx}" data-on-click="selectChoice(${qIdx}, ${cIdx})"><b>${String.fromCharCode(65 + cIdx)}.</b>${escHtml(choiceText)}</div>`;
    }).join('');
    card.innerHTML = `
      <div class="q-title">${qIdx + 1}. ${escHtml(q.question)}</div>
      <div>${choices}</div>
      <div class="q-explain" id="explanation-${qIdx}" data-style="display:none">
        <div class="answer">正確答案：${String.fromCharCode(65 + q.answer_index)}</div>
        <div>${escHtml(q.explanation || '暫無解析')}</div>
        ${q.explanation ? `<button type="button" class="btn btn-ghost btn-sm" data-style="margin-top:6px" data-cite="${escHtml(q.explanation.slice(0, 180))}" data-on-click="highlightQaCitationInPdf(this.dataset.cite)">在講義中標記出處</button>` : ''}
      </div>`;
    container.appendChild(card);
  });
  container.insertAdjacentHTML('beforeend', `<div class="quiz-pager" id="quizPager">
    <button type="button" class="btn btn-soft btn-sm" id="quizPrevBtn" data-on-click="stepQuizQuestion(-1)">← 上一題</button>
    <span class="quiz-pager-meta" id="quizPagerMeta"></span>
    <button type="button" class="btn btn-soft btn-sm" id="quizNextBtn" data-on-click="stepQuizQuestion(1)">下一題 →</button>
  </div>`);
  showQuizQuestion(0);
  const actionBar = document.getElementById('quizActionBar');
  if (actionBar) actionBar.style.display = 'flex';
  updateQuizProgress();
}

/**
 * Record the answer picked for one question.
 * @param {number} qIdx Question index
 * @param {number} cIdx Choice index
 */
function selectChoice(qIdx, cIdx) {
  currentQuizAnswers[qIdx] = cIdx;
  const questions = (currentQuizData.quiz && currentQuizData.quiz.questions) || (currentQuizData.json_data && currentQuizData.json_data.questions);
  for (let i = 0; i < questions[qIdx].choices.length; i++) {
    document.getElementById(`choice-${qIdx}-${i}`)?.classList.remove('selected');
  }
  document.getElementById(`choice-${qIdx}-${cIdx}`)?.classList.add('selected');
  updateQuizProgress();
  if (!quizSubmitted && (typeof load === 'function' ? load('quizAdvance', 'manual') : 'manual') === 'auto' && qIdx < questions.length - 1) {
    clearTimeout(quizAutoTimer);
    quizAutoTimer = setTimeout(() => showQuizQuestion(qIdx + 1), 320);
  }
}

/**
 * Update the "answered n / total" text on the submit bar.
 */
function updateQuizProgress() {
  const questions = (currentQuizData.quiz && currentQuizData.quiz.questions) || (currentQuizData.json_data && currentQuizData.json_data.questions);
  const el = document.getElementById('quizProgressText');
  if (el) el.textContent = `已作答 ${Object.keys(currentQuizAnswers).length} / ${questions.length} 題`;
}

/**
 * Reveal answer explanations, highlight right/wrong DOM choices, and tally score and mistakes.
 * @param {Array<Record<string, any>>} questions Current quiz questions
 * @returns {{score: number, mistakes: Array<Record<string, any>>, wrongIndexes: Array<number>}} Graded summary
 */
function gradeQuizQuestionsDom(questions) {
  let score = 0;
  /** @type {Array<Record<string, any>>} */
  const mistakes = [];
  /** @type {Array<number>} */
  const wrongIndexes = [];
  questions.forEach((q, qIdx) => {
    const selected = currentQuizAnswers[qIdx] !== undefined ? currentQuizAnswers[qIdx] : -1;
    const correct = q.answer_index, expEl = document.getElementById(`explanation-${qIdx}`);
    if (expEl) expEl.style.display = 'block';
    (q.choices || []).forEach((/** @type {Record<string, any> | string} */ c, /** @type {number} */ cIdx) => {
      const el = document.getElementById(`choice-${qIdx}-${cIdx}`);
      if (el && cIdx === correct) el.classList.add('correct');
      else if (el && cIdx === selected) el.classList.add('wrong');
    });
    if (selected === correct) score++;
    else {
      wrongIndexes.push(qIdx);
      mistakes.push({
        question_text: q.question, choices: q.choices.map((/** @type {Record<string, any> | string} */ c) => (typeof c === 'object' && c !== null && c.text !== undefined ? c.text : c)),
        correct_index: correct, selected_index: selected, explanation: q.explanation || '',
        confidence: (window.quizConfidence || {})[qIdx] || null,
      });
    }
  });
  return { score, mistakes, wrongIndexes };
}

/**
 * Grade the quiz, show answers and explanations, and save the attempt (wrong answers go to 弱點複習).
 * @returns {Promise<void>} Resolves once attempt is posted
 */
async function submitQuizAttempt() {
  quizSubmitted = true;
  clearTimeout(quizAutoTimer);
  document.querySelectorAll('#quizContainer .q-card').forEach(c => { (/** @type {HTMLElement} */ (c)).hidden = false; });
  const pager = document.getElementById('quizPager');
  if (pager) pager.style.display = 'none';
  const questions = (currentQuizData.quiz && currentQuizData.quiz.questions) || (currentQuizData.json_data && currentQuizData.json_data.questions);
  const total = questions.length;
  const { score, mistakes, wrongIndexes } = gradeQuizQuestionsDom(questions);
  const pct = Math.round((score / total) * 100);
  const scoreHeader = document.getElementById('quizScoreHeader');
  if (scoreHeader) scoreHeader.textContent = `得分 ${score} / ${total}（${pct}%）`;
  renderQuizResult(score, total, wrongIndexes);
  const code = currentStudyCourse.code;
  try {
    await fetch(`/api/courses/${code}/study/quiz-attempts`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        lecture_no: activeQuizVariant === 'mixed_review' ? null : activeStudyLectureNo,
        quiz_variant: activeQuizVariant, score, total_questions: total, mistakes,
        confidence: typeof confidenceSummary === 'function' ? confidenceSummary(wrongIndexes, total) : null,
      }),
    });
    loadStudyCourseData(code, true);
    loadWeaknessNotebook();
    if (mistakes.length) showToast(`${mistakes.length} 題錯題已收進「弱點複習」`, 'info');
  } catch (e) { console.error('Failed to save attempt:', e); }
}

/** Redo the quiz that is open now (整份重做). */
function reloadActiveQuiz() {
  loadQuizForChapter(activeQuizVariant);
}
