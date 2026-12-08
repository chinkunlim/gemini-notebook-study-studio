// @ts-check
/* Gemini Notebook 學習工作室 — study features: the study course and lecture, 課程目錄, quizzes, 弱點複習
   mistakes, study flashcards, and the report / mind map / infographic / slides / table / video viewer.
   Part of the page's former inline script (the batch page is in studio-batch.js and studio-settings.js);
   same API calls, rendered into the v05 pages of index.html.
   Globals used from the shell scripts: go, setChoice, onLectureChanged, onStudyDataChanged, prefLoad, prefSave.
   Moved out to keep files small (SPEC-030 R8): studio-quiz.js (quizzes). */

/** @type {string | null} */
let activeJobId = null;
/** @type {string | null} */
let activeCourseCode = null;
/** @type {Array<any>} */
let currentCoursesList = [];
/** @type {any} */
let currentStudyCourse = null;
/** @type {number | null} */
let activeStudyLectureNo = null; // null represents course-wide
let activeStudyTab = 'today';
/** @type {string | null} */
let activeQuizVariant = null;
/** @type {any} */
let currentQuizData = null;
/** @type {Record<string, any>} */
let currentQuizAnswers = {};
/** @type {Array<any>} */
let currentFlashcards = [];
let currentFlashcardIdx = 0;
/** @type {Array<any>} */
let studyHistory = [];
/** @type {Array<any>} */
let studyMistakes = [];

/**
 * Two-digit number, e.g. 3 -> "03".
 * @param {number} n Number
 * @returns {string} Padded text
 */
function pad2(n) {
  return String(n).padStart(2, '0');
}

/**
 * Human label for a lecture, e.g. "第 03 講" or "整門課".
 * @param {number|null} no Lecture number (null = whole course)
 * @returns {string} Label
 */
function lectureName(no) {
  return no === null || no === undefined ? '整門課' : `第 ${pad2(no)} 講`;
}

/**
 * Topic of a lecture in the current study course.
 * @param {number|null} no Lecture number
 * @returns {string} Topic or ''
 */
function lectureTopic(no) {
  if (!currentStudyCourse || no === null) return '';
  return ((currentStudyCourse.lectures || []).find((/** @type {any} */ l) => l.no === no) || {}).topic || '';
}

/**
 * Older entry point kept for callers that still switch "views".
 * @param {string} mode 'study' or 'admin'
 */
function switchMainView(mode) {
  go(mode === 'study' ? 'studio' : 'queue');
}

/* ================= Courses for studying ================= */

/**
 * Fill the course picker and open the remembered (or first) course.
 * @returns {Promise<void>}
 */
async function initStudyPortal() {
  const select = /** @type {HTMLSelectElement} */ (document.getElementById('studyCourseSelect'));
  if (!currentCoursesList || currentCoursesList.length === 0) await fetchCourses();
  if (currentCoursesList.length === 0) {
    currentStudyCourse = null;
    activeStudyLectureNo = null;
    currentPlan = null;
    studyHistory = [];
    studyMistakes = [];
    currentQuizData = null;
    currentFlashcards = [];
    select.innerHTML = '<option value="">還沒有課程</option>';
    renderCourseDirectory();
    renderCoursePicker();
    await loadTodayPanel();
    onStudyDataChanged();
    return;
  }
  const visible = typeof visibleCoursesList === 'function' ? visibleCoursesList() : currentCoursesList;
  select.innerHTML = typeof renderTermCourseOptionsHtml === 'function'
    ? renderTermCourseOptionsHtml(visible)
    : visible.map((/** @type {any} */ c) => `<option value="${escHtml(c.code)}">${escHtml(c.code)}　${escHtml(c.name)}</option>`).join('');
  const pool = visible.length ? visible : currentCoursesList;
  const remembered = prefLoad('course', '');
  const target = currentCoursesList.some((/** @type {any} */ c) => c.code === remembered) ? remembered : pool[0].code;
  select.value = target;
  await loadStudyCourseData(target);
}

/**
 * Open the course chosen in the top-bar picker and remember it.
 * @returns {Promise<void>}
 */
async function onStudyCourseSelected() {
  const code = /** @type {HTMLSelectElement} */ (document.getElementById('studyCourseSelect')).value;
  if (!code) return;
  prefSave('course', code);
  await loadStudyCourseData(code);
}

/**
 * Load one course with its study history and open mistakes, then refresh every study page.
 * @param {string} code Course code
 * @param {boolean} [keepView] True after a quiz is saved: only refresh numbers, stay on the same lecture
 * @returns {Promise<void>}
 */
async function loadStudyCourseData(code, keepView = false) {
  try {
    const res = await fetch(`/api/courses/${encodeURIComponent(code)}`);
    if (!res.ok) throw new Error('無法載入課程');
    currentStudyCourse = await res.json();
    const [histRes, mistRes] = await Promise.all([
      fetch(`/api/courses/${encodeURIComponent(code)}/study/history`),
      fetch(`/api/courses/${encodeURIComponent(code)}/study/mistakes?only_unresolved=true`),
    ]);
    studyHistory = histRes.ok ? await histRes.json() : [];
    studyMistakes = mistRes.ok ? await mistRes.json() : [];
    const select = /** @type {HTMLSelectElement} */ (document.getElementById('studyCourseSelect'));
    if (select.value !== code) select.value = code;
    renderCourseDirectory();
    renderCoursePicker();
    if (!keepView) {
      const place = typeof savedPlace === 'function' ? savedPlace() : null;
      const lectures = currentStudyCourse.lectures || [];
      const remembered = place && (place.lecture === null || lectures.some((/** @type {any} */ l) => l.no === place.lecture)) ? place.lecture : undefined;
      selectStudyLecture(remembered !== undefined ? remembered : (lectures.length ? lectures[0].no : null));
      loadWeaknessNotebook();
      if (typeof loadReviewCards === 'function') loadReviewCards();
    }
    loadTodayPanel();
    onStudyDataChanged();
  } catch (e) {
    console.error('Failed to load study course:', e);
    showToast('讀不到這門課：' + (e instanceof Error ? e.message : String(e)), 'error');
  }
}

/**
 * Colour for a course cover, stable per course code.
 * @param {string} code Course code
 * @returns {string} CSS colour
 */
function courseColour(code) {
  const hues = ['#3f6f57', '#8a5b3e', '#44699a', '#85609a', '#2c8580', '#ad4f68', '#5759ab', '#b07d2a'];
  let h = 0;
  for (const ch of String(code)) h = (h * 31 + ch.charCodeAt(0)) % 9973;
  return hues[h % hues.length];
}

/**
 * Build HTML for the left course list in 課程目錄 under the active filter.
 * @returns {string} HTML for course list container
 */
function buildCourseDirectoryListHtml() {
  const filter = typeof load === 'function' ? load('courseFilter', 'all') : 'all';
  const base = typeof visibleCoursesList === 'function' ? visibleCoursesList() : currentCoursesList;
  const filtered = base.filter((/** @type {any} */ c) => filter === 'all' || c.study_state === filter);
  /** @type {HTMLElement} */ (document.getElementById('courseCount')).textContent = currentCoursesList.length
    ? (filtered.length === currentCoursesList.length ? `${currentCoursesList.length} 門` : `${filtered.length} / ${currentCoursesList.length} 門`)
    : '';
  if (typeof renderGroupedCourseDirectoryHtml === 'function') {
    return renderGroupedCourseDirectoryHtml(filtered);
  }
  if (!filtered.length) {
    return currentCoursesList.length ? '<div class="empty-state">目前這個篩選分類下沒有課程。</div>' : '<div class="empty-state">還沒有課程。</div>';
  }
  return filtered.map((/** @type {any} */ c) => `<button class="course" data-on-click="pickStudyCourse(${jsAttr(c.code)})">${escHtml(c.name)}</button>`).join('');
}

/**
 * Draw the 課程目錄 pane: every course on the left, the current course's lectures on the right.
 */
function renderCourseDirectory() {
  /** @type {HTMLElement} */ (document.getElementById('courseList')).innerHTML = buildCourseDirectoryListHtml();
  const course = currentStudyCourse, lectures = course ? course.lectures || [] : [];
  /** @type {HTMLElement} */ (document.getElementById('cdCode')).textContent = course ? course.code : '';
  /** @type {HTMLElement} */ (document.getElementById('cdName')).textContent = course ? course.name : '選一門課';
  /** @type {HTMLElement} */ (document.getElementById('cdMeta')).textContent = course ? `${lectures.length} 講　·　測驗作答 ${studyHistory.length} 次　·　待複習錯題 ${studyMistakes.length} 題` : '';
  /** @param {number|null} no Lecture number */
  const best = no => {
    const tries = studyHistory.filter((/** @type {any} */ h) => h.lecture_no === no && h.total_questions);
    return tries.length ? Math.max(...tries.map((/** @type {any} */ a) => Math.round((a.score / a.total_questions) * 100))) : null;
  };
  /** @param {number|null} no Lecture number */
  const doneOutputs = no => (course ? course.jobs || [] : []).filter((/** @type {any} */ j) => j.lecture_no === no && j.status === 'done').length;
  /**
   * One lecture row HTML with its open button.
   * @param {number|null} no Lecture number (null = whole course)
   * @param {string} title Lecture topic
   * @param {string} meta Second line (best score, outputs)
   * @returns {string} HTML
   */
  const row = (no, title, meta) => {
    const current = activeStudyLectureNo === no;
    return `<li><span class="lec-no">${no === null ? '全' : no}</span><span><b>${escHtml(title)}</b><br><span class="small muted">${meta}</span></span>
      <button class="btn ${current ? 'btn-soft' : 'btn-ghost'}" data-on-click="openLecture(${no === null ? 'null' : no})">${current ? '研讀中' : '進入研讀'}</button></li>`;
  };
  /** @type {HTMLElement} */ (document.getElementById('lectureList')).innerHTML = course ? lectures.map((/** @type {any} */ l) => {
    const b = best(l.no);
    return row(l.no, l.topic, `${b !== null ? `最佳 ${b}%` : '還沒做測驗'}　·　${doneOutputs(l.no)} 項產出物`);
  }).join('') + row(null, '全課跨章總複習', `模擬考、全課心智圖與語音　·　${doneOutputs(null)} 項產出物`) : '';
}

/* Course picker popover helpers live in studio-study-panels.js. */

/**
 * Switch the study course from the 課程目錄 list.
 * @param {string} code Course code
 * @returns {Promise<void>}
 */
async function pickStudyCourse(code) {
  prefSave('course', code);
  /** @type {HTMLSelectElement} */ (document.getElementById('studyCourseSelect')).value = code;
  await loadStudyCourseData(code);
}

/**
 * Open one lecture in the 研讀 pane.
 * @param {number|null} no Lecture number (null = whole course)
 */
function openLecture(no) {
  selectStudyLecture(no);
  setChoice('studioPane', 'study', false);
}

/**
 * Make a lecture the current one and refresh what depends on it.
 * @param {number|null} lectureNo Lecture number (null = whole course)
 */
function selectStudyLecture(lectureNo) {
  activeStudyLectureNo = lectureNo;
  renderCourseDirectory();
  onLectureChanged();
}

/* ================= Quiz ================= */

/** Quizzes a student can take: lecture quizzes per chapter, mock exams for the whole course. */
const QUIZ_KINDS = {
  lecture: [['quiz_1', '測驗 1・基礎'], ['quiz_2', '測驗 2・理解'], ['quiz_3', '測驗 3・模擬考'],
            ['quiz_academic', '學術精研'], ['quiz_concept', '概念刷題']],
  course: [['course_mock_exam', '全課程模擬考'], ['course_quiz_academic', '全課程學術精研'],
           ['course_quiz_concept', '全課程概念刷題']],
};

let currentQuizIndex = 0;
let quizSubmitted = false;
/** @type {any} */
let quizAutoTimer = null;

/* Weakness notebook, flashcards viewer, and document/report viewer live in studio-study-panels.js. */
