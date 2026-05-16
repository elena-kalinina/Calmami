import { useEffect, useState } from "react";

interface TypingProps {
  text: string;
  speed?: number;
  onDone?: () => void;
}

export function TypingText({ text, speed = 22, onDone }: TypingProps) {
  const [displayed, setDisplayed] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    setDisplayed("");
    setDone(false);
    let i = 0;
    const iv = setInterval(() => {
      i++;
      setDisplayed(text.slice(0, i));
      if (i >= text.length) {
        clearInterval(iv);
        setDone(true);
        onDone?.();
      }
    }, speed);
    return () => clearInterval(iv);
  }, [text, speed, onDone]);

  return (
    <>
      {displayed}
      {!done && <span style={{ opacity: 0.35, animation: "blink 1s infinite" }}>|</span>}
    </>
  );
}

export function Dots({ color = "var(--ocean)" }: { color?: string }) {
  return (
    <span style={{ display: "inline-flex", gap: 5 }}>
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          style={{
            width: 7,
            height: 7,
            borderRadius: "50%",
            background: color,
            animation: `dotPulse 1.4s ease-in-out ${i * 0.2}s infinite`,
          }}
        />
      ))}
    </span>
  );
}
