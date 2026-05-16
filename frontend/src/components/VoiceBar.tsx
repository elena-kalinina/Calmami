import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { t } from "../lib/i18n";
import type { ChatMessage, Language } from "../types/session";
import { Dots } from "./TypingText";

interface Props {
  sessionId: string;
  language: Language;
  history: ChatMessage[];
  onTurn: (userText: string, assistantText: string) => void;
  /**
   * Inline render-prop: if provided, the caller controls layout.
   * Receives the mic icon button and an optional transcript feedback line.
   * Used to embed the mic between the text input and the send button.
   */
  renderInline?: (micButton: React.ReactNode, feedbackLine: React.ReactNode) => React.ReactNode;
}

export function VoiceBar({ sessionId, language, history, onTurn, renderInline }: Props) {
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [transcript, setTranscript] = useState("");
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(
    () => () => {
      if (recorderRef.current?.state === "recording") recorderRef.current.stop();
    },
    [],
  );

  const start = async () => {
    setTranscript("");
    chunksRef.current = [];
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream, { mimeType: "audio/webm" });
      rec.ondataavailable = (e) => e.data.size > 0 && chunksRef.current.push(e.data);
      rec.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        setBusy(true);
        try {
          const result = await api.voice(sessionId, blob, history);
          setTranscript(result.transcript);
          onTurn(result.transcript, result.answer);
          if (audioRef.current) {
            audioRef.current.src = `data:${result.audio_mime};base64,${result.audio_b64}`;
            audioRef.current.play().catch(() => {});
          }
        } catch (e) {
          console.error("voice turn failed:", e);
        } finally {
          setBusy(false);
        }
      };
      recorderRef.current = rec;
      rec.start();
      setRecording(true);
    } catch (e) {
      console.error("Mic permission denied or unavailable:", e);
    }
  };

  const stop = () => {
    recorderRef.current?.stop();
    setRecording(false);
  };

  // ── Mic button ──────────────────────────────────────────────────────────────
  const micButton = (
    <button
      onClick={recording ? stop : start}
      disabled={busy}
      title={recording ? t(language, "stop") : t(language, "speakToCompanion")}
      style={{
        width: 48,
        height: 48,
        borderRadius: "50%",
        border: "none",
        flexShrink: 0,
        cursor: busy ? "not-allowed" : "pointer",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        transition: "all 0.2s ease",
        background: recording
          ? "var(--terracotta)"
          : busy
          ? "var(--sand)"
          : "var(--terra-soft)",
        color: recording ? "white" : "var(--terracotta)",
        boxShadow: recording ? "0 0 0 3px rgba(196,115,91,0.25)" : "none",
      }}
    >
      {busy ? (
        <Dots color={recording ? "white" : "var(--terracotta)"} />
      ) : recording ? (
        <StopIcon />
      ) : (
        <MicIcon />
      )}
    </button>
  );

  // ── Feedback line (transcript or listening state) ────────────────────────────
  const feedbackLine =
    busy || transcript ? (
      <div
        className="soft-in"
        style={{
          fontSize: 12,
          color: "var(--muted)",
          fontStyle: "italic",
          marginTop: 6,
          paddingLeft: 2,
          minHeight: 18,
        }}
      >
        {busy && !transcript
          ? `${t(language, "listening")}…`
          : transcript
          ? `${t(language, "transcript")}: "${transcript}"`
          : null}
      </div>
    ) : null;

  // ── Audio element (hidden) ───────────────────────────────────────────────────
  const audioEl = <audio ref={audioRef} style={{ display: "none" }} />;

  // ── Render ───────────────────────────────────────────────────────────────────
  if (renderInline) {
    return (
      <>
        {renderInline(micButton, feedbackLine)}
        {audioEl}
      </>
    );
  }

  // Standalone fallback (centred pill row, used if rendered outside the chat input)
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
      <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
        {micButton}
        {(busy || recording) && (
          <span style={{ fontSize: 13, color: "var(--muted)", fontStyle: "italic" }}>
            {recording ? t(language, "stop") : t(language, "listening")}
          </span>
        )}
      </div>
      {feedbackLine}
      {audioEl}
    </div>
  );
}

function MicIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
      <path d="M12 2a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3zm-1 13.93V18h-2v2h6v-2h-2v-2.07A7 7 0 0 0 19 11h-2a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.93z" />
    </svg>
  );
}

function StopIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden>
      <rect x="4" y="4" width="16" height="16" rx="2" />
    </svg>
  );
}
