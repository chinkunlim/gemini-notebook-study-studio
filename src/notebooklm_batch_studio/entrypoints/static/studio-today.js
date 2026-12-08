// @ts-check
/* studio-today.js — 研讀總覽 today area: greeting and clock, today's choices, the continue card and today's Leitner review cards (split from studio-bench.js, SPEC-030 R8). */

/** Greeting for the time of day with the user's initials. */
function renderGreeting() {
  const h = new Date().getHours();
  const word = h < 5 ? '夜深了' : h < 11 ? '早安' : h < 18 ? '午安' : '晚安';
  let name = '';
  try { const a = JSON.parse(load('avatar', '{"type":"text","value":""}')); if (a.type === 'text') name = a.value; } catch (e) { name = ''; }
  $('#greet').textContent = name ? `${word}，${name}` : word;
}

/** Update the date and time on 今日打卡 (every 15 seconds). */
function tickClock() {
  const now = new Date();
  $('#clockTime').textContent = now.toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit', hour12: false });
  $('#clockDate').textContent = now.toLocaleDateString('zh-TW', { month: 'long', day: 'numeric', weekday: 'long' });
}

/** Show the remembered 今天要讀幾講 and 專注時間 choices. */
function applyTodayChoices() {
  const goal = load('goal', '1');
  $$('#goalOptions button').forEach(x => x.classList.toggle('on', x.dataset.goal === goal));
  const focusMin = typeof todayFocus === 'function' ? todayFocus() : 25;
  $('#focusRange').value = String(focusMin); $('#focusMin').textContent = String(focusMin);
}

/** The "continue where you stopped" card: last lecture and page, with the audio position. */
function renderContinue() {
  const course = currentStudyCourse;
  const go_ = $('#contGo');
  if (!course) {
    $('#contEyebrow').textContent = '開始使用';
    $('#contTitle').textContent = currentCoursesList.length ? '選一門課開始' : '還沒有課程';
    $('#contSub').textContent = currentCoursesList.length ? '' : '到「批次排程」加入放講義 PDF 的資料夾';
    go_.textContent = currentCoursesList.length ? '進入研讀' : '加入課程';
    go_.onclick = () => (currentCoursesList.length ? go('studio') : (go('queue'), openAddModal()));
    return;
  }
  const place = typeof savedPlace === 'function' ? savedPlace() : null;
  const lec = place && place.lecture !== undefined ? place.lecture : activeStudyLectureNo;
  let audioAt = '';
  try {
    const a = JSON.parse(load(`audio:${course.code}:${lec === null ? 'course' : lec}`, 'null'));
    if (a && a.t > 5) audioAt = `語音摘要停在 ${fmt(a.t)}`;
  } catch (e) { audioAt = ''; }
  const tabName = place && place.tab && typeof TAB_NAMES !== 'undefined' ? TAB_NAMES[place.tab] : '';
  $('#contEyebrow').textContent = place ? '繼續上次的進度' : '開始研讀';
  $('#contTitle').textContent = `${lectureName(lec)}　${lec === null ? '全課跨章總複習' : lectureTopic(lec)}`;
  $('#contSub').textContent = [tabName ? `上次在${tabName}` : '', place && place.answered ? `答到第 ${place.answered} 題` : '', audioAt].filter(Boolean).join('　·　');
  go_.textContent = place ? '繼續研讀' : '進入研讀';
  go_.onclick = () => { if (place && typeof resumePlace === 'function') resumePlace(); else { selectStudyLecture(lec); go('studio'); } };
}

/**
 * Draw review boxes (1, 3, 7, 14, 30 days) for the due cards.
 * @param {HTMLElement} box Container
 * @param {Array<{stage: number}>} items Due items
 */
function renderLeitner(box, items) {
  const counts = [0, 0, 0, 0, 0];
  items.forEach(i => { counts[Math.max(0, Math.min(4, (i.stage || 0) - 1))] += 1; });
  const max = Math.max(1, ...counts);
  box.innerHTML = ['1 天', '3 天', '7 天', '14 天', '30 天'].map((label, k) =>
    `<div title="${counts[k]} 張"><i data-style="height:${Math.round(4 + 86 * counts[k] / max)}%"></i><span>${label}</span></div>`).join('');
}

/** Load the cards due now; fill the review deck, both review-box charts and the overview label. */
async function loadReviewCards() {
  if (!currentStudyCourse) return;
  /** @type {Array<any>} */
  let due = [];
  try {
    const res = await fetch(`/api/courses/${currentStudyCourse.code}/study/reviews/due`);
    due = res.ok ? await res.json() : [];
  } catch (e) { due = []; }
  deck = due.filter((/** @type {any} */ d) => d.kind === 'flashcard');
  deckIdx = 0;
  renderLeitner($('#reviewLeitner'), due);
  renderLeitner($('#dueLeitner'), due);
  $('#dueLabel').textContent = `間隔複習（今天到期 ${deck.length} 張）`;
  renderReviewDeck();
}

/** Draw the review card on screen (or a note when nothing is due). */
function renderReviewDeck() {
  const box = $('#reviewDeck');
  const left = deck.length - deckIdx;
  $('#cardCount').textContent = left > 0 ? `還有 ${left} 張` : '';
  if (left <= 0) {
    box.innerHTML = `<div class="empty-state">${deck.length ? '今天到期的學習卡都複習完了。' : '目前沒有到期的學習卡。'}<br><span class="small">在研讀工作室翻學習卡並評估「記得 / 不記得」後，它們會依間隔回到這裡。</span><br><button class="btn btn-soft" data-on-click="switchStudyTab('flashcards')">去翻這一講的學習卡</button></div>`;
    return;
  }
  const c = deck[deckIdx];
  box.innerHTML = `<div class="flashcard" id="reviewFlash" role="button" tabindex="0" aria-label="翻面"><div class="flashcard-inner"><div class="face">${escHtml(c.front)}</div><div class="face back">${escHtml(c.back)}</div></div></div>
    <p class="small muted" data-style="text-align:center;margin-top:8px">${lectureName(c.lecture_no ?? null)}　·　點卡片翻面</p>
    <div class="row section-gap" data-style="justify-content:center;flex-wrap:wrap"><button class="btn btn-ghost fc-rate" data-rate="0">忘記了</button><button class="btn btn-primary fc-rate" data-rate="1">記得</button></div>`;
}

/** Open today's due cards on the review page. */
function startReviewSession() {
  go('review'); setChoice('reviewTab', 'cards', false); loadReviewCards();
}
