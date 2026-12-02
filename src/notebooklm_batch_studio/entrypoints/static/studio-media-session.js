// @ts-check
/* studio-media-session.js — lock screen and Control Center controls for the lecture audio (SPEC-031 R26).
   iOS / iPadOS and macOS show the title and play / pause / ±15 s buttons, and audio keeps playing with
   the screen locked. Uses the page's own <audio id="portalAudio"> and setPlaying / seek. */

/**
 * Publish the current track to the system media controls (or clear them).
 * @param {{title: string, sub: string}|null} info Track shown in the player
 */
function updateMediaSession(info) {
  if (!('mediaSession' in navigator)) return;
  const ms = navigator.mediaSession;
  if (!info) { ms.metadata = null; return; }
  ms.metadata = new MediaMetadata({ title: info.title, artist: info.sub, album: 'Gemini Notebook 學習工作室' });
  const audioEl = /** @type {HTMLAudioElement|null} */ (document.getElementById('portalAudio'));
  /** @type {Array<[MediaSessionAction, MediaSessionActionHandler]>} */
  const handlers = [
    ['play', () => setPlaying(true)],
    ['pause', () => setPlaying(false)],
    ['seekbackward', () => audioEl && seek(Math.max(0, audioEl.currentTime - 15))],
    ['seekforward', () => audioEl && seek(audioEl.currentTime + 15)],
  ];
  handlers.forEach(([action, fn]) => {
    try { ms.setActionHandler(action, fn); } catch (e) { /* action not supported here */ }
  });
}
