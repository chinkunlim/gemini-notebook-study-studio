// Globals defined by the classic dashboard scripts and used by the type-checked ones (SPEC-031 R16).
declare function escHtml(value: unknown): string;
declare function showToast(message: string, type?: string, ms?: number): void;
declare function askConfirm(message: string, options?: { okLabel?: string; danger?: boolean }): Promise<boolean>;
declare function jsAttr(value: unknown): string;
declare function prefLoad(key: string, fallback: string): string;
declare function prefSave(key: string, value: string): void;
declare function setPlaying(on: boolean): void;
declare function seek(t: number): void;
interface Window {
  recordUsage?: (name: string) => void;
  loadRemoteDevices?: () => Promise<void>;
  loadDataTransferCard?: () => Promise<void>;
  loadBackupsCard?: () => Promise<void>;
  STUDY_CATEGORY_NAMES?: Record<string, string>;
  currentMistakes?: Array<Record<string, any>>;
  LitUi?: Record<string, any>;
  LitRows?: Record<string, any>;
  LitActions?: Record<string, any>;
  quizConfidence?: Record<number, any>;
  STUDY_CATEGORIES?: Array<string>;
  registerQaCitations?: (refs: Array<any>) => void;
  highlightQaCitationInPdf?: (text: string) => void;
  jumpToPdfPage?: (page: number) => void;
  _qaCitationHighlights?: Array<Record<string, any>>;
  getReaderDoc?: () => any;
  normPdfText?: (s: string) => string;
  loadLiteratureView?: () => Promise<void>;
  initNoteGenPanel?: () => Promise<void>;
  loadInsightsCards?: () => Promise<void>;
  loadSignInStatus?: () => Promise<void>;
  StudioBus?: {
    on(event: string, fn: (payload?: any) => void): void;
    off(event: string, fn: (payload?: any) => void): void;
    emit(event: string, payload?: any): void;
  };
  StudioStore?: {
    state: {
      activeCourseCode: string | null;
      activeStudyCourse: string | null;
      courseFilter: string;
      queueDigest: string;
      [key: string]: any;
    };
    patch(next?: Record<string, any>): void;
  };
}
// Modal helpers defined in studio-wizard.js and studio-modals.js.
declare function closeAddModal(): void;
declare function closeUsageModal(): void;
declare function closeNamingModal(): void;
declare function closePromptModal(): void;
declare function closeCopyOptionsModal(): void;
// Study/navigation helpers defined across studio.js, studio-nav.js, studio-shell.js, studio-bench.js,
// studio-batch.js, studio-today.js, studio-learning.js, studio-study-panels.js, studio-prefs.js, studio-record.js.
declare function go(view: string): void;
declare function fetchCourses(): Promise<void>;
declare function renderCoursePicker(): void;
declare function loadTodayPanel(): Promise<void>;
declare function onStudyDataChanged(): void;
declare function visibleCoursesList(): Array<any>;
declare function renderTermCourseOptionsHtml(visible: Array<any>): string;
declare function renderGroupedCourseDirectoryHtml(filtered: Array<any>): string;
declare function savedPlace(): { course?: string; lecture?: number | null; [key: string]: any } | null;
declare function loadWeaknessNotebook(selectId?: string): Promise<void>;
declare function loadReviewCards(): Promise<void>;
declare function load(key: string, fallback: any): any;
declare function setChoice(name: string, value: string, persist?: boolean): void;
declare function onLectureChanged(): void;
// QA drawer toggle defined in studio-qa-drawer.js.
declare function toggleQaDrawer(forceOpen?: boolean | null): void;
// Pickers, learning record, and course detail helpers defined in studio-pickers.js, studio-record.js, studio-course-detail.js.
declare function askText(
  message: string,
  options?: { value?: string; okLabel?: string; multiline?: boolean; placeholder?: string }
): Promise<string | null>;
declare function askPick(
  message: string,
  options: Array<{ value: string; label: string }>,
  opts?: { okLabel?: string; allowNew?: boolean }
): Promise<string | null>;
declare function loadSubfolderOptions(
  sel: HTMLSelectElement,
  code: string,
  category: string,
  current: string
): Promise<void>;
declare function loadLearningRecordView(term?: string): Promise<void>;
declare function viewCourseDetail(code: string, silent?: boolean): Promise<void>;
// Batch / queue / shell helpers defined in studio-note-schedule.js, studio-shell.js, studio-queue.js.
declare function fmtResumeTime(iso: string): string;
declare function animateRings(scope: Element | null): void;
declare function setQueueButtonsVisible(start: boolean, pause: boolean, resume: boolean): void;
declare function addArtifactBarHtml(code: string, key: number | string, list: Array<any>): string;
// Shell / learning / quiz helpers defined in studio-shell.js, studio-focus.js, studio-learning.js, studio-quiz.js, studio-player.js.
declare function notify(msg: string): void;
declare function todayFocus(): number;
declare function resumePlace(): void;
declare function switchStudyTab(tab: string): void;
declare function courseApi(path: string): string;
declare function lecLabel(no: number | null): string;
declare function openAddModal(): void;
declare function renderQuizQuestions(quiz: Record<string, any>, variant: string): void;
// Layout / QA / course detail helpers defined in studio-layout-tune.js, studio-qa-drawer.js, studio-nav.js, studio-bench.js, studio-settings.js, studio-sources.js, studio-remote-artifacts.js.
declare function guideFullPathFor(el: Element): string;
declare function guideViewportBucket(): string;
declare function selectedQaLectureNo(): number | null;
declare function showView(view: string): void;
declare function selectTool(id: string): void;
declare function loadCourseOptions(code: string): Promise<void>;
declare function loadArtifactSelection(code: string): Promise<void>;
declare function loadCourseSources(code: string): Promise<void>;
declare function loadCourseRemoteArtifacts(code: string): Promise<void>;
// Extras / designer / wizard helpers defined in studio-queue.js, studio-mindmap-designer.js, studio-quiz.js, studio-study-panels.js, studio-wizard.js.
declare function escAttr(value: unknown): string;
declare function applyMindmapPreset(presetId: string): void;
declare function submitQuizAttempt(): Promise<void>;
declare function nextFlashcard(): void;
declare function previewFolders(): Promise<void>;
declare function sendMindmapCmd(cmd: string, btn?: Element | null, value?: any): void;
declare function announce(msg: string): void;
// Quiz / nav / shell / player / bench helpers defined in studio-quiz.js, studio-learning.js, studio-shell.js, studio-player.js, studio-bench.js.
declare function decorateQuizResult(box: Element, score: number, total: number, wrong: Array<number>): void;
declare function reloadActiveQuiz(): void;
declare function placeDockPill(): void;
declare function sizeMini(el: Element): void;
declare function paintSkin(c: Element | null, t: number, amp: number): void;
declare function setDiscPop(open: boolean): void;
declare function sizeCanvases(): void;
declare function refreshThumbs(): void;
declare function ensurePendingReader(): void;
declare function renderPins(): void;
declare function refreshFocusLog(): Promise<void>;
// Exported to window by the studio-reader.js module (Object.assign(window, …)).
declare function loadReader(...args: any[]): any;
declare function highlightPage(...args: any[]): any;
declare function renderKeyPointList(...args: any[]): any;
declare function jumpToPoint(...args: any[]): any;
declare function generateKeyPoints(...args: any[]): any;
declare function stopReader(...args: any[]): any;
// Layout guides, settings, textbook, actions, reader-highlights, and learning helpers.
declare function guideLabelFor(el: Element): string;
declare function renderLayoutGuides(scope?: Element | null): void;
declare function renderOptionField(key: string, meta: Record<string, any>, ctx?: any): string;
declare function collectOptions(selector: string): Record<string, any>;
declare function getSelectedArtifacts(): { chapterArts: Array<string>; courseArts: Array<string>; language: string };
declare function loadNewCourseFolders(): Promise<void>;
declare function removeClosest(el: Element | null, selector: string): void;
declare function highlightQaCitationInPdf(citedText: string): Promise<void>;
declare function confidenceSummary(wrong: Array<number>, total: number): any;
declare function currentVisiblePdfPage(): number;
declare function runPdfSelectionAction(act: string, ctx: Record<string, any>, pageNo: number, text: string): Promise<void>;
declare function applyLayout(v: string): void;
declare function switchStudySidePane(v: string): void;
declare function markStep(step: string): void;
declare function loadMultiPrefs(): { hiddenTools: Array<string>; aiPrefs: Array<string>; [key: string]: any };
declare function triggerScopedGenerate(code: string, kind: string, sids: Array<string>, prompt: string): Promise<void>;
declare function jumpToStudyLecture(val: string): void;
declare function loadReportInViewer(kind: string): Promise<void>;
declare function loadFlashcardsViewer(): Promise<void>;
declare function applyColumns(pane: Element | null): void;
declare function persistQaNote(payload: Record<string, any>): Promise<void>;
declare function jumpToReaderPage(page: number): void;
declare function syncActivePageComments(page: number): void;
