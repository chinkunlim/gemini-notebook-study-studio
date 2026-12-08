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
declare var pickedFolders: Array<any>;
// Exported to window by the studio-reader.js module (Object.assign(window, …)).
declare function loadReader(...args: any[]): any;
declare function highlightPage(...args: any[]): any;
declare function renderKeyPointList(...args: any[]): any;
declare function jumpToPoint(...args: any[]): any;
declare function generateKeyPoints(...args: any[]): any;
declare function stopReader(...args: any[]): any;
