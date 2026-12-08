// @ts-check
/* studio-tutor.js — 家教 tutor chat and mixed review in the study studio (split from studio-learning.js, SPEC-030 R8). */

/**
 * Build a 20-question quiz from random questions of every lecture's quizzes and start it.
 * @returns {Promise<void>}
 */
async function startMixedReview() {
  const jobs = (currentStudyCourse.jobs || []).filter((/** @type {any} */ j) => j.status === 'done' && j.lecture_no !== null
    && /^quiz_\d$/.test(j.artifact_type) && j.output_file);
  if (!jobs.length) { showToast('還沒有任何一講的測驗可以混合。', 'warning'); return; }
  showToast('正在從各講抽題…', 'info', 2000);
  /** @type {Array<any>} */
  const pool = [];
  await Promise.all(jobs.map(async (/** @type {any} */ j) => {
    const variant = j.output_file.split('/').pop().replace(/_quiz\.json$/, '');
    try {
      const res = await fetch(courseApi(`/lectures/${j.lecture_no}/quiz/${encodeURIComponent(variant)}?with_answers=true`));
      if (!res.ok) return;
      const data = await res.json();
      const qs = (data.quiz || data.json_data || {}).questions || [];
      qs.forEach((/** @type {any} */ q) => pool.push({ ...q, source: lecLabel(j.lecture_no) }));
    } catch (e) { /* skip this quiz */ }
  }));
  if (!pool.length) { showToast('抽不到題目。', 'warning'); return; }
  for (let i = pool.length - 1; i > 0; i--) { const k = Math.floor(Math.random() * (i + 1)); [pool[i], pool[k]] = [pool[k], pool[i]]; }
  const quiz = { title: '混合複習', questions: pool.slice(0, 20) };
  activeQuizVariant = 'mixed_review';
  currentQuizData = { quiz, json_data: quiz };
  /** @type {HTMLElement} */ (document.getElementById('quizScoreHeader')).textContent = '';
  document.querySelectorAll('#quizKindButtons button').forEach(b => b.classList.toggle('on', b.classList.contains('mixed-btn')));
  renderQuizQuestions(quiz, 'mixed_review');
  showToast(`從 ${new Set(pool.map(q => q.source)).size} 講抽出 ${quiz.questions.length} 題，交卷後看各講答對率。`, 'success');
}

/**
 * Show the tutor conversation for the selected lecture.
 * @returns {Promise<void>}
 */
async function loadTutor() {
  const box = /** @type {HTMLElement} */ (document.getElementById('tutorContainer'));
  if (!currentStudyCourse) return;
  const lec = activeStudyLectureNo;
  const headNote = document.getElementById('tutorHeadNote');
  if (headNote) headNote.textContent = `家教不直接給答案，而是用問題引導你想通（只根據這${lec === null ? '門課' : '一講'}的講義）。每則訊息會用到一次 Gemini Notebook 對話。`;
  box.innerHTML = `
    <div id="tutorLog" class="tutor-log">載入中…</div>
    <div class="tutor-suggest">
      ${['考考我這一講最核心的概念', '我不懂這一講在說什麼，請從頭引導我', '幫我找出我可能誤解的地方'].map(t => `<button type="button" class="reader-pill-btn" data-on-click="sendTutor(${jsAttr(t)})">${t}</button>`).join('')}
    </div>
    <form class="tutor-input" data-on-submit="event.preventDefault(); sendTutor();">
      <textarea id="tutorText" class="text-area" rows="2" placeholder="輸入你的想法或問題（⌘↵ 送出）" data-on-keydown="event.preventDefault(); sendTutor()" data-on-key="Mod+Enter"></textarea>
      <button class="btn btn-primary" type="submit" id="tutorSend">送出</button>
    </form>`;
  try {
    const res = await fetch(courseApi(`/study/tutor${lec === null ? '' : `?lecture_no=${lec}`}`));
    renderTutorLog(res.ok ? await res.json() : []);
  } catch (e) {
    renderTutorLog([]);
  }
}

/**
 * Draw the conversation bubbles.
 * @param {Array<Record<string, any>>} messages Messages with role, text and html
 */
function renderTutorLog(messages) {
  const log = document.getElementById('tutorLog');
  if (!log) return;
  log.innerHTML = messages.length ? messages.map(m => `<div class="bubble ${m.role}">${m.role === 'tutor' ? (m.html || escHtml(m.text)) : escHtml(m.text)}</div>`).join('')
    : '<div class="muted small">還沒有對話。可以點上面的建議開始，或直接說說你目前的理解。</div>';
  log.scrollTop = log.scrollHeight;
}

/**
 * Send a message to the tutor and show the reply.
 * @param {string} [preset] Suggested message to send instead of the text box
 * @returns {Promise<void>}
 */
async function sendTutor(preset) {
  const input = /** @type {HTMLTextAreaElement} */ (document.getElementById('tutorText'));
  const text = (preset || input.value).trim();
  if (!text) return;
  const log = /** @type {HTMLElement} */ (document.getElementById('tutorLog'));
  if (log.querySelector('.muted')) log.innerHTML = '';
  log.insertAdjacentHTML('beforeend', `<div class="bubble student">${escHtml(text)}</div><div class="bubble tutor typing">家教正在思考…</div>`);
  log.scrollTop = log.scrollHeight;
  input.value = '';
  const sendBtn = /** @type {HTMLButtonElement} */ (document.getElementById('tutorSend'));
  sendBtn.disabled = true;
  try {
    const res = await fetch(courseApi('/study/tutor'), {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ lecture_no: activeStudyLectureNo, message: text }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    const typing = /** @type {HTMLElement} */ (log.querySelector('.typing'));
    typing.outerHTML = `<div class="bubble tutor">${data.html || escHtml(data.text)}</div>`;
  } catch (e) {
    const typing = /** @type {HTMLElement} */ (log.querySelector('.typing'));
    typing.outerHTML = `<div class="bubble tutor error">沒有回應：${escHtml(e instanceof Error ? e.message : String(e))}</div>`;
  } finally {
    sendBtn.disabled = false;
    log.scrollTop = log.scrollHeight;
  }
}

/**
 * Start the tutor conversation over (local copy only).
 * @returns {Promise<void>}
 */
async function clearTutor() {
  if (!(await askConfirm('清除這段家教對話，重新開始？', { okLabel: '清除' }))) return;
  const lec = activeStudyLectureNo;
  await fetch(courseApi(`/study/tutor${lec === null ? '' : `?lecture_no=${lec}`}`), { method: 'DELETE' });
  renderTutorLog([]);
}
