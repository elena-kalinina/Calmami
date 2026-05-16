import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../lib/api";
import { t } from "../lib/i18n";
import { sanitizePersonalNote } from "../lib/sanitize";
import { useNarrate } from "../lib/useNarrate";
import type { ChatMessage, SessionRecord, Stage } from "../types/session";
import { CalmamiNav } from "./CalmamiNav";
import { Disclaimer } from "./Disclaimer";
import { Dots, TypingText } from "./TypingText";
import { HeartIcon, Logo } from "./Logo";
import { ModelViewer } from "./ModelViewer";
import { VoiceBar } from "./VoiceBar";

type Step =
  | { kind: "welcome" }
  | { kind: "stage"; index: 0 | 1 | 2 }
  | { kind: "chat" };

type Tone = "ocean" | "terracotta" | "sage";

// Each of the three stages gets its own color voice:
//   organ      -> ocean       (cool, informational, "here is the part of you we're talking about")
//   pathology  -> terracotta  (warm, "here is what is happening")
//   surgery    -> sage        (green, healing, "here is what we do about it")
const STAGE_TONE: Record<Stage["id"], Tone> = {
  organ: "ocean",
  pathology: "terracotta",
  surgery: "sage",
};

const TONE_COLOR: Record<Tone, string> = {
  ocean: "var(--ocean)",
  terracotta: "var(--terracotta)",
  sage: "var(--sage)",
};

const TONE_SOFT: Record<Tone, string> = {
  ocean: "var(--ocean-soft)",
  terracotta: "var(--terra-soft)",
  sage: "var(--sage-soft)",
};

export function PatientApp() {
  const { id } = useParams<{ id: string }>();
  const [record, setRecord] = useState<SessionRecord | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [step, setStep] = useState<Step>({ kind: "welcome" });
  const [typingDone, setTypingDone] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  // Derive the text to narrate based on current step.
  const narrateText = useMemo(() => {
    if (!record) return null;
    const b = record.bundle;
    if (step.kind === "welcome") return b.patient_friendly_summary;
    if (step.kind === "stage") return b.stages[step.index]?.narration ?? null;
    return null; // chat: voice answers narrate themselves via the voice endpoint
  }, [record, step]);

  const { audioUnlocked, unlock } = useNarrate(id ?? "", narrateText);

  useEffect(() => {
    if (!id) return;
    let cancelled = false;
    api
      .getSession(id)
      .then((r) => {
        if (!cancelled) setRecord(r);
      })
      .catch((e) => {
        if (!cancelled) setLoadError(String(e));
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, chatLoading]);

  const language = record?.meta.language ?? "en";

  const playAudioB64 = useCallback((audio_b64: string, audio_mime: string) => {
    const blob = new Blob(
      [Uint8Array.from(atob(audio_b64), (c) => c.charCodeAt(0))],
      { type: audio_mime },
    );
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.play().catch(() => {});
    audio.onended = () => URL.revokeObjectURL(url);
  }, []);

  const askChat = useCallback(
    async (question: string) => {
      if (!record) return;
      setChatLoading(true);
      try {
        // Use narrate endpoint so the answer is voice-capped (2 sentences) and
        // audio comes back in the same call — no second round-trip needed.
        const result = await api.chat(record.meta.session_id, messages, question);
        setMessages((prev) => [...prev, { role: "assistant", text: result.answer }]);
        api.narrate(record.meta.session_id, result.answer)
          .then(({ audio_b64, audio_mime }) => playAudioB64(audio_b64, audio_mime))
          .catch(() => {});
      } catch (e) {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            text:
              "I'm sorry — something went wrong on my end. Could you ask again? I'm not going anywhere.",
          },
        ]);
        console.error(e);
      } finally {
        setChatLoading(false);
      }
    },
    [record, messages, playAudioB64],
  );

  const handleSend = () => {
    const q = input.trim();
    if (!q) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: q }]);
    askChat(q);
  };

  const personalNoteSafe = useMemo(
    () => (record ? sanitizePersonalNote(record.bundle.personal_note_html) : ""),
    [record],
  );

  if (loadError) {
    return (
      <div style={{ padding: 40, textAlign: "center", color: "var(--muted)" }}>
        Could not load session: {loadError}
      </div>
    );
  }
  if (!record) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Dots color="var(--terracotta)" />
      </div>
    );
  }

  const { meta, bundle } = record;
  const stages = bundle.stages;

  const showNav = step.kind !== "welcome";

  return (
    <div style={{ minHeight: "100vh" }}>
      {/* Floating audio-unlock button — shown until the user taps it once.
          Browser autoplay policy requires a user gesture before any audio plays. */}
      {!audioUnlocked && (
        <button
          onClick={unlock}
          title={language === "fr" ? "Activer le son" : "Enable audio"}
          style={{
            position: "fixed",
            bottom: 24,
            right: 24,
            zIndex: 999,
            background: "var(--terracotta)",
            color: "#fff",
            border: "none",
            borderRadius: "50%",
            width: 52,
            height: 52,
            fontSize: 22,
            cursor: "pointer",
            boxShadow: "0 4px 20px rgba(0,0,0,0.18)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          🔊
        </button>
      )}

      {showNav && <CalmamiNav forPatient={meta.patient_name} language={language} />}

      {step.kind === "welcome" && (
        <div
          style={{
            minHeight: "100vh",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            padding: "48px 28px",
            textAlign: "center",
          }}
        >
          <div
            className="rise d1"
            style={{
              width: 72,
              height: 72,
              borderRadius: "50%",
              background:
                "linear-gradient(135deg, var(--terra-soft), var(--linen))",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              marginBottom: 28,
              boxShadow: "0 8px 32px rgba(196, 115, 91, 0.15)",
            }}
          >
            <HeartIcon size={30} color="rgba(196, 115, 91, 0.8)" />
          </div>

          <div className="rise d2" style={{ maxWidth: 420 }}>
            <Logo size={32} />
            <p
              className="eyebrow"
              style={{
                color: "var(--muted)",
                marginTop: 6,
                marginBottom: 32,
                fontStyle: "italic",
                fontFamily: "var(--serif)",
                fontWeight: 400,
                letterSpacing: 2.5,
              }}
            >
              {language === "fr" ? "votre compagnon avant l'intervention" : "your pre-surgery companion"}
            </p>
          </div>

          <div className="rise d3" style={{ maxWidth: 400 }}>
            <h1 className="display" style={{ fontSize: 26, lineHeight: 1.4, marginBottom: 12 }}>
              {t(language, "greeting")}, {meta.patient_name}
            </h1>
            <p style={{ fontSize: 16, color: "var(--warm)", lineHeight: 1.8, marginBottom: 10 }}>
              {bundle.patient_friendly_summary}
            </p>
            <p
              style={{
                fontSize: 14.5,
                color: "var(--muted)",
                lineHeight: 1.7,
                marginBottom: 36,
                fontStyle: "italic",
              }}
            >
              {t(language, "takeYourTime")}
            </p>
          </div>

          <div className="rise d4">
            <button
              className="pill pill-main"
              onClick={() => {
                setTypingDone(false);
                setStep({ kind: "stage", index: 0 });
              }}
              style={{ fontSize: 16.5, padding: "17px 40px" }}
            >
              {t(language, "iAmReady")}
            </button>
            {meta.scheduled_date && (
              <p
                style={{
                  fontSize: 12,
                  color: "var(--muted)",
                  marginTop: 24,
                  opacity: 0.6,
                  fontStyle: "italic",
                }}
              >
                {meta.procedure_label} &middot; {meta.scheduled_date}
              </p>
            )}
          </div>

          <div className="rise d5" style={{ marginTop: 32 }}>
            <Disclaimer text={bundle.medical_disclaimer || t(language, "educationalNotice")} />
          </div>
        </div>
      )}

      {step.kind === "stage" && (
        <StageView
          stage={stages[step.index]}
          stepIndex={step.index}
          language={language}
          typingDone={typingDone}
          onTypingDone={() => setTypingDone(true)}
          onPrev={
            step.index > 0
              ? () => {
                  setTypingDone(false);
                  setStep({ kind: "stage", index: (step.index - 1) as 0 | 1 });
                }
              : null
          }
          onNext={() => {
            setTypingDone(false);
            if (step.index < 2) setStep({ kind: "stage", index: (step.index + 1) as 1 | 2 });
            else setStep({ kind: "chat" });
          }}
          disclaimer={bundle.medical_disclaimer || t(language, "educationalNotice")}
        />
      )}

      {step.kind === "chat" && (
        <ChatView
          record={record}
          messages={messages}
          chatLoading={chatLoading}
          input={input}
          setInput={setInput}
          handleSend={handleSend}
          askChat={askChat}
          setMessages={setMessages}
          personalNoteSafe={personalNoteSafe}
          chatEndRef={chatEndRef}
          onReviewVisuals={() => {
            setTypingDone(false);
            setStep({ kind: "stage", index: 0 });
          }}
        />
      )}
    </div>
  );
}

interface StageViewProps {
  stage: Stage;
  stepIndex: 0 | 1 | 2;
  language: "en" | "fr";
  typingDone: boolean;
  onTypingDone: () => void;
  onPrev: (() => void) | null;
  onNext: () => void;
  disclaimer: string;
}

function StageView({
  stage,
  stepIndex,
  language,
  typingDone,
  onTypingDone,
  onPrev,
  onNext,
  disclaimer,
}: StageViewProps) {
  const tone = STAGE_TONE[stage.id];
  const accent = TONE_COLOR[tone];
  const soft = TONE_SOFT[tone];

  const lastStep = stepIndex === 2;

  return (
    <div style={{ padding: "28px 24px", maxWidth: 520, margin: "0 auto" }}>
      <div className="rise d1">
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
          <span className="eyebrow" style={{ color: accent }}>
            {t(language, "step", { n: stepIndex + 1 })}
          </span>
          <span style={{ flex: 1, height: 1, background: "var(--sand)" }} />
        </div>
        <h2
          className="display"
          style={{ fontSize: 23, marginBottom: 4, lineHeight: 1.35 }}
        >
          {stage.title}
        </h2>
      </div>

      <div className="rise d2" style={{ margin: "20px 0 24px" }}>
        <ModelViewer
          src={stage.glb_url}
          fallbackImage={`/api/proxy-image?url=${encodeURIComponent(stage.support_image_url)}`}
          title={stage.title}
          tone={tone}
        />
      </div>

      <div
        className="rise d3"
        style={{
          background: soft,
          borderRadius: 22,
          padding: "22px 26px",
          marginBottom: 24,
          borderLeft: `3px solid ${accent}`,
        }}
      >
        <p style={{ fontSize: 15.5, lineHeight: 1.85, color: "var(--ink)" }}>
          <TypingText key={stage.id} speed={22} onDone={onTypingDone} text={stage.narration} />
        </p>
      </div>

      {stage.support_image_url && stage.glb_url && (
        <div className="rise d4" style={{ marginBottom: 24 }}>
          <img
            src={`/api/proxy-image?url=${encodeURIComponent(stage.support_image_url)}`}
            alt={`reference for ${stage.title}`}
            onError={(e) => { (e.currentTarget as HTMLImageElement).style.display = "none"; }}
            style={{
              width: "100%",
              borderRadius: 18,
              maxHeight: 200,
              objectFit: "contain",
              background: "var(--white)",
              boxShadow: "0 2px 12px rgba(0,0,0,0.05)",
            }}
          />
        </div>
      )}

      <div
        className="rise d4"
        style={{
          display: "flex",
          gap: 12,
          opacity: typingDone ? 1 : 0.25,
          transition: "opacity 0.6s ease",
          pointerEvents: typingDone ? "auto" : "none",
        }}
      >
        {onPrev && (
          <button className="pill pill-ghost" onClick={onPrev}>
            ← {t(language, "seeBeforeAgain")}
          </button>
        )}
        <button
          className="pill pill-main"
          onClick={onNext}
          style={{ flex: 1, fontSize: 15.5, padding: "16px 0" }}
        >
          {lastStep ? t(language, "iHaveQuestions") : t(language, "nextStage")} →
        </button>
      </div>

      <Disclaimer text={disclaimer} />
    </div>
  );
}

interface ChatViewProps {
  record: SessionRecord;
  messages: ChatMessage[];
  chatLoading: boolean;
  input: string;
  setInput: (v: string) => void;
  handleSend: () => void;
  askChat: (q: string) => void;
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
  personalNoteSafe: string;
  chatEndRef: React.RefObject<HTMLDivElement>;
  onReviewVisuals: () => void;
}

function ChatView({
  record,
  messages,
  chatLoading,
  input,
  setInput,
  handleSend,
  askChat,
  setMessages,
  personalNoteSafe,
  chatEndRef,
  onReviewVisuals,
}: ChatViewProps) {
  const { meta, bundle } = record;
  const language = meta.language;

  return (
    <div
      style={{
        padding: "28px 24px",
        maxWidth: 520,
        margin: "0 auto",
        display: "flex",
        flexDirection: "column",
        minHeight: "calc(100vh - 56px)",
      }}
    >
      <div className="rise d1">
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 4 }}>
          <span className="eyebrow" style={{ color: "var(--terracotta)" }}>
            {t(language, "step", { n: 3 })}
          </span>
          <span style={{ flex: 1, height: 1, background: "var(--sand)" }} />
        </div>
        <h2 className="display" style={{ fontSize: 23, marginBottom: 4, lineHeight: 1.35 }}>
          {t(language, "askMeAnything")}
        </h2>
        <p style={{ fontSize: 14.5, color: "var(--muted)", marginBottom: 20, lineHeight: 1.6 }}>
          {t(language, "noQuestionTooSmall")}
        </p>
      </div>

      {personalNoteSafe && (
        <div
          className="rise d2 personal-note"
          style={{
            background: "var(--white)",
            borderRadius: 22,
            padding: "22px 26px",
            marginBottom: 20,
            boxShadow: "0 2px 16px rgba(46, 41, 37, 0.04)",
            borderLeft: "3px solid var(--ocean)",
          }}
        >
          <p
            className="eyebrow"
            style={{ color: "var(--ocean)", marginBottom: 12, letterSpacing: 1.8 }}
          >
            {t(language, "personalNoteTitle")}
          </p>
          <div
            style={{ color: "var(--ink)" }}
            dangerouslySetInnerHTML={{ __html: personalNoteSafe }}
          />
        </div>
      )}

      {messages.length === 0 && (
        <div
          className="rise d2"
          style={{
            background: "var(--ocean-soft)",
            borderRadius: 22,
            padding: "20px 24px",
            marginBottom: 20,
          }}
        >
          <p style={{ fontSize: 14, color: "var(--ocean)", marginBottom: 14, fontStyle: "italic" }}>
            {t(language, "suggestedHeader")}
          </p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {bundle.suggested_questions.map((q, i) => (
              <button
                key={i}
                className="sug"
                onClick={() => {
                  setMessages((prev) => [...prev, { role: "user", text: q }]);
                  askChat(q);
                }}
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      <div style={{ flex: 1, overflowY: "auto", marginBottom: 14 }}>
        {messages.map((m, i) => (
          <div
            key={i}
            className="rise"
            style={{
              display: "flex",
              justifyContent: m.role === "user" ? "flex-end" : "flex-start",
              marginBottom: 14,
              alignItems: "flex-start",
            }}
          >
            {m.role === "assistant" && <AssistantAvatar />}
            <div
              style={{
                maxWidth: "80%",
                padding: "14px 20px",
                borderRadius: m.role === "user" ? "20px 20px 6px 20px" : "20px 20px 20px 6px",
                background: m.role === "user" ? "var(--terracotta)" : "var(--white)",
                color: m.role === "user" ? "#fff" : "var(--ink)",
                boxShadow: m.role === "user" ? "none" : "0 2px 16px rgba(46, 41, 37, 0.04)",
                fontSize: 15,
                lineHeight: 1.75,
              }}
            >
              {m.text}
            </div>
          </div>
        ))}
        {chatLoading && (
          <div
            className="soft-in"
            style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}
          >
            <AssistantAvatar />
            <div
              style={{
                padding: "14px 20px",
                background: "var(--white)",
                borderRadius: "20px 20px 20px 6px",
                boxShadow: "0 2px 16px rgba(46, 41, 37, 0.04)",
              }}
            >
              <Dots color="var(--terracotta)" />
            </div>
          </div>
        )}
        <div ref={chatEndRef} />
      </div>

      <div
        style={{
          position: "sticky",
          bottom: 0,
          background: "linear-gradient(0deg, var(--cream) 80%, transparent)",
          paddingTop: 20,
          paddingBottom: 8,
        }}
      >
        <VoiceBar
          sessionId={meta.session_id}
          language={language}
          history={messages}
          onTurn={(userText, assistantText) => {
            setMessages((prev) => [
              ...prev,
              { role: "user", text: userText },
              { role: "assistant", text: assistantText },
            ]);
          }}
          renderInline={(micButton, feedbackLine) => (
            <>
              <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                <input
                  className="field"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleSend()}
                  placeholder={t(language, "placeholder")}
                  disabled={chatLoading}
                />
                {micButton}
                <button
                  className="pill pill-main"
                  onClick={handleSend}
                  disabled={chatLoading || !input.trim()}
                  style={{ padding: "14px 20px", flexShrink: 0 }}
                >
                  {t(language, "send")}
                </button>
              </div>
              {feedbackLine}
            </>
          )}
        />

        <div style={{ display: "flex", justifyContent: "center", paddingTop: 14 }}>
          <button
            className="pill pill-ghost"
            style={{ fontSize: 13, padding: "9px 20px" }}
            onClick={onReviewVisuals}
          >
            ← {t(language, "reviewVisuals")}
          </button>
        </div>

        <Disclaimer text={bundle.medical_disclaimer || t(language, "educationalNotice")} />
      </div>
    </div>
  );
}

function AssistantAvatar() {
  return (
    <div
      style={{
        width: 28,
        height: 28,
        borderRadius: "50%",
        background: "var(--terra-soft)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        marginRight: 10,
        flexShrink: 0,
        marginTop: 4,
      }}
    >
      <HeartIcon size={12} color="var(--terracotta)" />
    </div>
  );
}
