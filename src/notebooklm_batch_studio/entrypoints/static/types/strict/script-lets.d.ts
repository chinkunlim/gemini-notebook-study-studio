// Top-level let/const globals from untyped scripts, declared only for the strict // @ts-check program (jsconfig.json). Kept out of jsconfig.all.json so they do not collide with the real declarations.
declare var currentPlan: any;  // studio.js
declare function $(selector: string, root?: ParentNode): any;  // studio-shell.js (const)
declare function $$(selector: string, root?: ParentNode): Array<any>;  // studio-shell.js (const)
declare const TAB_NAMES: Record<string, string>;  // studio-learning.js
declare var deck: Array<any>;  // studio-bench.js
declare var deckIdx: number;  // studio-bench.js
declare function fmt(seconds: number): string;  // studio-player.js (const)
declare var copyOptionsSourceCode: string | null;  // studio-settings.js (let)
declare var layoutGuidesHooked: boolean;  // studio-cram.js (let)
declare const qaState: { messages: Array<any>; conversationId: string | null; [key: string]: any };  // studio-qa-drawer.js
declare const root: HTMLElement;  // studio-shell.js
declare const TOOLS: Array<{ id: string; name: string; [key: string]: any }>;  // studio-shell.js
declare var lastWrongIndexes: Array<number>;  // studio.js
declare var savedExplanations: Map<string, any>;  // studio.js
declare const player: { playing: boolean; t: number; dur: number; speed: number; last: number; src: string; track: any };  // studio-player.js
declare var skin: string;  // studio-player.js
declare const BENCH: Array<{ id: string; name: string; [key: string]: any }>;  // studio-bench.js
declare var pinnedIds: Array<string>;  // studio-bench.js
declare var order: Array<string>;  // studio-bench.js
declare function miniClass(): string;  // studio-player.js (const)
declare function lowMotion(): boolean;  // studio-shell.js (const)
declare const handlers: Record<string, Function>;  // studio-shell.js
declare const persisted: Array<string>;  // studio-shell.js
declare const OPTION_LABELS: Record<string, any>;  // studio-settings.js
declare const COURSE_FIELD_LABELS: Record<string, any>;  // studio-settings.js
