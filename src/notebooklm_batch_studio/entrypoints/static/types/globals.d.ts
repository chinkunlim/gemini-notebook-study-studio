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
}
// Exported to window by the studio-reader.js module (Object.assign(window, …)).
declare function loadReader(...args: any[]): any;
declare function highlightPage(...args: any[]): any;
declare function renderKeyPointList(...args: any[]): any;
declare function jumpToPoint(...args: any[]): any;
declare function generateKeyPoints(...args: any[]): any;
declare function stopReader(...args: any[]): any;
