// Top-level let/const globals from untyped scripts, declared only for the strict // @ts-check program (jsconfig.json). Kept out of jsconfig.all.json so they do not collide with the real declarations.
declare var currentPlan: any;  // studio.js
declare const TAB_NAMES: Record<string, string>;  // studio-learning.js
declare var deck: Array<any>;  // studio-bench.js
declare var deckIdx: number;  // studio-bench.js
declare var layoutGuidesHooked: boolean;  // studio-cram.js (let)
declare var lastWrongIndexes: Array<number>;  // studio.js
declare var savedExplanations: Map<string, any>;  // studio.js
declare const BENCH: Array<{ id: string; name: string; [key: string]: any }>;  // studio-bench.js
declare var pinnedIds: Array<string>;  // studio-bench.js
declare var order: Array<string>;  // studio-bench.js
declare const PALETTES: Array<{ id: string; [key: string]: any }>;  // studio-cram.js / studio-start.js
declare var customPalettes: Array<{ id: string; [key: string]: any }>;  // studio-cram.js / studio-start.js
