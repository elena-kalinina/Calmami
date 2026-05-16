import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api";

/**
 * Browser autoplay policy: audio is blocked until the user has tapped the page.
 * We keep a module-level flag so the unlock survives re-renders / hook remounts.
 * Once unlocked it stays unlocked for the whole session.
 */
let _audioUnlocked = false;
const _pendingCallbacks: Array<() => void> = [];

export function unlockAudio() {
  _audioUnlocked = true;
  _pendingCallbacks.splice(0).forEach((cb) => cb());
}

function whenUnlocked(cb: () => void) {
  if (_audioUnlocked) cb();
  else _pendingCallbacks.push(cb);
}

/**
 * Auto-narrates text via the backend TTS whenever `text` or `sessionId` changes.
 * Waits for user audio unlock before playing; queues and plays as soon as unlocked.
 * Returns `{ audioUnlocked, unlockAudio }` so the parent can render the unlock button.
 */
export function useNarrate(sessionId: string, text: string | null) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [audioUnlocked, setAudioUnlocked] = useState(_audioUnlocked);

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.src = "";
      audioRef.current = null;
    }
  }, []);

  const unlock = useCallback(() => {
    unlockAudio();
    setAudioUnlocked(true);
  }, []);

  useEffect(() => {
    if (!sessionId || !text) return;
    let cancelled = false;
    stop();

    api.narrate(sessionId, text).then(({ audio_b64, audio_mime }) => {
      if (cancelled) return;
      const blob = new Blob(
        [Uint8Array.from(atob(audio_b64), (c) => c.charCodeAt(0))],
        { type: audio_mime },
      );
      const url = URL.createObjectURL(blob);

      whenUnlocked(() => {
        if (cancelled) return;
        const audio = new Audio(url);
        audioRef.current = audio;
        audio.play().catch(() => {});
        audio.onended = () => URL.revokeObjectURL(url);
      });
    }).catch(() => {});

    return () => {
      cancelled = true;
      stop();
    };
  }, [sessionId, text, stop]);

  return { stopNarration: stop, audioUnlocked, unlock };
}
