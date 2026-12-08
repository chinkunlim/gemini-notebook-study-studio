// Top-level let/const globals from untyped scripts, declared only for the strict // @ts-check program (jsconfig.json). Kept out of jsconfig.all.json so they do not collide with the real declarations.
declare var currentPlan: any;  // studio.js
declare var lastWrongIndexes: Array<number>;  // studio.js
declare var savedExplanations: Map<string, any>;  // studio.js
declare const PALETTES: Array<{ id: string; [key: string]: any }>;  // studio-cram.js / studio-start.js
declare var customPalettes: Array<{ id: string; [key: string]: any }>;  // studio-cram.js / studio-start.js
declare var currentReportGroup: Array<string>;  // studio-remote-artifacts.js / studio.js
