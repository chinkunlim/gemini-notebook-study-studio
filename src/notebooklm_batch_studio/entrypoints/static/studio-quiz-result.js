// @ts-check
/* studio-quiz-result.js — after a quiz is submitted: score by chapter, review annotations, retry wrong answers, and Gemini Notebook explanations (split from studio.js, SPEC-030 R8). */

/**
 * Build per-chapter accuracy badges HTML when questions carry chapter tags.
 * @param {Array<Record<string, any>>} questions Quiz questions
 * @param {Array<number>} wrong Indexes of wrong answers
 * @returns {string} HTML snippet or empty string
 */
function buildChapterBreakdown(questions, wrong) {
  /** @type {Record<string, {ok: number, all: number}>} */
  const byChapter = {};
  questions.forEach((q, i) => {
    const tag = /^(Ch|L)\d+$/i.test(q.source || '') ? q.source : null;
    if (!tag) return;
    byChapter[tag] = byChapter[tag] || { ok: 0, all: 0 };
    byChapter[tag].all += 1;
    if (!wrong.includes(i)) byChapter[tag].ok += 1;
  });
  const chapters = Object.entries(byChapter).sort();
  if (!chapters.length) return '';
  return `<div class="small" data-style="margin-top:10px">各章答對率　${chapters.map(([c, v]) => {
    const r = Math.round(100 * v.ok / v.all);
    return `<span class="badge ${r < 60 ? 'badge-danger' : r < 80 ? 'badge-warning' : 'badge-success'}" data-style="margin:2px;">${escHtml(c)} ${r}%</span>`;
  }).join('')}</div>`;
}

/**
 * Mark each rendered question with its verdict badge, explanation button, and lock state.
 * @param {Array<Record<string, any>>} questions Quiz questions
 * @param {Array<number>} wrong Indexes of wrong answers
 */
function annotateQuizQuestions(questions, wrong) {
  questions.forEach((q, i) => {
    const title = document.querySelector(`#explanation-${i}`)?.parentElement?.firstElementChild;
    if (title && !title.querySelector('.verdict')) {
      title.insertAdjacentHTML('beforeend', wrong.includes(i) ? '<span class="verdict bad">✗ 答錯</span>' : '<span class="verdict ok">✓ 答對</span>');
    }
    const exp = document.getElementById(`explanation-${i}`);
    if (exp && !exp.querySelector('.why-btn, .explain-box')) {
      exp.insertAdjacentHTML('beforeend', explanationSlot(q.question, `explainQuestion(${i}, this)`, `explainQuestion(${i}, this, true)`));
    }
    document.querySelectorAll(`[id^="choice-${i}-"]`).forEach(el => el.classList.add('locked'));
  });
}

/**
 * Return the questions of the quiz currently shown.
 * @returns {Array<Record<string, any>>} Quiz questions
 */
function quizQuestions() {
  return (currentQuizData.quiz && currentQuizData.quiz.questions) || (currentQuizData.json_data && currentQuizData.json_data.questions) || [];
}

/**
 * Show the in-page result after submitting: score, per-chapter breakdown, verdict and 'why?' per question.
 * @param {number} score Correct answers
 * @param {number} total Question count
 * @param {Array<number>} wrong Indexes of wrong answers
 */
async function renderQuizResult(score, total, wrong) {
  await loadSavedExplanations();
  stopMockTimer();
  const pct = Math.round((score / total) * 100);
  lastWrongIndexes = wrong;
  const questions = quizQuestions();
  const breakdown = buildChapterBreakdown(questions, wrong);
  const message = pct >= 90 ? '很穩！可以往下一個難度走。' : pct >= 70 ? '不錯，把錯的幾題弄懂就更穩了。' : '先看每題解析，再「只重做錯題」一次。';
  const box = document.createElement('div');
  box.className = 'result-card';
  box.id = 'quizResultCard';
  box.innerHTML = `<div class="row" data-style="justify-content:space-between;flex-wrap:wrap;align-items:flex-start">
      <div><div class="score">${score} / ${total}（${pct}%）</div><div class="muted">${message}</div>${breakdown}</div>
      <div class="row" data-style="flex-wrap:wrap;gap:8px">
        ${wrong.length ? `<button class="btn btn-primary" data-on-click="retryWrongOnly()">只重做錯的 ${wrong.length} 題</button>` : ''}
        <button class="btn btn-ghost" data-on-click="reloadActiveQuiz()">整份重做</button>
        ${wrong.length ? `<button class="btn btn-soft" data-on-click="switchStudyTab('mistakes')">看弱點複習</button>` : ''}
      </div></div>`;
  /** @type {HTMLElement} */ (document.getElementById('quizContainer')).prepend(box);
  if (typeof decorateQuizResult === 'function') decorateQuizResult(box, score, total, wrong);
  annotateQuizQuestions(questions, wrong);
  /** @type {HTMLElement} */ (document.getElementById('quizActionBar')).style.display = 'none';
  box.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Re-render the quiz with only the questions answered wrong last time.
 */
function retryWrongOnly() {
  const questions = quizQuestions();
  const subset = lastWrongIndexes.map(i => questions[i]).filter(Boolean);
  if (!subset.length) return;
  const quiz = { ...(currentQuizData.quiz || currentQuizData.json_data), questions: subset };
  currentQuizData = { ...currentQuizData, quiz, json_data: quiz };
  renderQuizQuestions(quiz, activeQuizVariant || '');
  showToast(`只重做錯的 ${subset.length} 題`, 'info');
}

/**
 * Load the explanations already saved for this course, keyed by question text.
 * @returns {Promise<Map<string, Record<string, any>>>} Question text to saved explanation
 */
async function loadSavedExplanations() {
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/study/explanations`);
    const items = res.ok ? await res.json() : [];
    savedExplanations = new Map(items.map((/** @type {any} */ i) => [String(i.question || '').trim(), i]));
  } catch (e) {
    savedExplanations = new Map();
  }
  return savedExplanations;
}

/**
 * HTML for an explanation box with its source label and an "ask again" button.
 * @param {string} html Rendered explanation (escaped and rendered by the server)
 * @param {string} savedAt ISO time it was saved
 * @param {string} askAgain JavaScript to run for "ask again"
 * @returns {string} Box HTML
 */
function explanationBox(html, savedAt, askAgain) {
  const when = savedAt ? new Date(savedAt).toLocaleString('zh-TW', { dateStyle: 'short', timeStyle: 'short' }) : '';
  return `<div class="explain-box"><div class="explain-head">Gemini Notebook 解釋${when ? `（已儲存 ${escHtml(when)}）` : ''}
    <span class="row" data-style="gap:8px"><button class="link-btn" data-on-click="collectExplanationAsNote(this)">收錄為問答筆記</button><button class="link-btn" data-on-click="${askAgain}">重新問</button></span></div>${html}</div>`;
}

/**
 * Ask Gemini Notebook (or reuse the saved answer) why a question's answer is correct, and show it.
 * @param {{question: string, choices: Array<any>, answer_index: number, lecture_no: (number|null)}} q Question
 * @param {HTMLElement} anchor Element to put the explanation after (replaced when it is a button)
 * @param {boolean} force Ask again even if an explanation is saved
 * @param {string} askAgain JavaScript for the "ask again" button
 * @returns {Promise<void>} Resolves when shown or failed
 */
async function askExplanation(q, anchor, force, askAgain) {
  const original = anchor.textContent;
  if (anchor.tagName === 'BUTTON') { /** @type {HTMLButtonElement} */ (anchor).disabled = true; anchor.textContent = 'Gemini Notebook 回答中…'; }
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/study/explain`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        lecture_no: q.lecture_no,
        question: q.question,
        choices: (q.choices || []).map(c => (c.text !== undefined ? c.text : c)),
        answer_index: q.answer_index,
        force,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    savedExplanations.set(q.question.trim(), { answer_md: data.answer, html: data.html, created_at: data.saved_at });
    const box = explanationBox(data.html || escHtml(data.answer), data.saved_at, askAgain);
    const holder = anchor.closest('.explain-box') || anchor;
    holder.insertAdjacentHTML('afterend', box);
    holder.remove();
    if (!data.from_cache) showToast('已向 Gemini Notebook 詢問並儲存，下次直接顯示', 'success', 2500);
  } catch (e) {
    if (anchor.tagName === 'BUTTON') { /** @type {HTMLButtonElement} */ (anchor).disabled = false; anchor.textContent = original; }
    showToast('Gemini Notebook 沒有回應：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Explain one question of the quiz on screen.
 * @param {number} index Question index
 * @param {HTMLElement} anchor Button or explanation box to replace
 * @param {boolean} [force] Ask again even if saved
 * @returns {Promise<void>} Resolves when shown
 */
function explainQuestion(index, anchor, force = false) {
  const q = /** @type {{question: string, choices: Array<any>, answer_index: number} | undefined} */ (quizQuestions()[index]);
  if (!q) return Promise.resolve();
  return askExplanation({ ...q, lecture_no: activeStudyLectureNo }, anchor, force, `explainQuestion(${index}, this, true)`);
}

/**
 * Explain one question from the mistake notebook.
 * @param {string} mistakeId Mistake id
 * @param {HTMLElement} anchor Button or explanation box to replace
 * @param {boolean} [force] Ask again even if saved
 * @returns {Promise<void>} Resolves when shown
 */
function explainMistake(mistakeId, anchor, force = false) {
  const m = (window.currentMistakes || []).find(x => x.id === mistakeId);
  if (!m) return Promise.resolve();
  const q = { question: m.question_text, choices: m.choices, answer_index: m.correct_index, lecture_no: m.lecture_no };
  return askExplanation(q, anchor, force, `explainMistake(${jsAttr(mistakeId)}, this, true)`);
}

/**
 * Explanation area for a question: the saved explanation, or a "why?" button.
 * @param {string} question Question text
 * @param {string} askJs JavaScript (with `this`) that asks for it
 * @param {string} askAgainJs JavaScript that asks again
 * @returns {string} HTML
 */
function explanationSlot(question, askJs, askAgainJs) {
  const saved = savedExplanations.get(String(question).trim());
  if (saved) return explanationBox(saved.html || escHtml(saved.answer_md || ''), saved.created_at, askAgainJs);
  return `<button class="btn btn-ghost btn-sm why-btn" data-on-click="${askJs}">為什麼？問 Gemini Notebook</button>`;
}
