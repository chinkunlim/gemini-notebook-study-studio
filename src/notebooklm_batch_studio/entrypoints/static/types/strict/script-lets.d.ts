// Top-level let/const globals from untyped scripts, declared only for the strict // @ts-check program (jsconfig.json). Kept out of jsconfig.all.json so they do not collide with the real declarations.
declare var pickedFolders: Array<any>;  // studio-wizard.js
declare var currentPlan: any;  // studio.js
declare const PICK_NEW: string;  // studio-pickers.js
declare function $(selector: string, root?: ParentNode): any;  // studio-shell.js (const)
declare function $$(selector: string, root?: ParentNode): Array<any>;  // studio-shell.js (const)
declare const TAB_NAMES: Record<string, string>;  // studio-learning.js
declare var deck: Array<any>;  // studio-bench.js
declare var deckIdx: number;  // studio-bench.js
declare function fmt(seconds: number): string;  // studio-player.js (const)
