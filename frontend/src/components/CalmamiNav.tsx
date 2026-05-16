import { Logo } from "./Logo";

interface Props {
  forPatient?: string | null;
  language?: string;
}

export function CalmamiNav({ forPatient, language }: Props) {
  return (
    <nav
      style={{
        padding: "16px 24px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        borderBottom: "1px solid rgba(232, 221, 208, 0.4)",
      }}
    >
      <Logo size={18} />
      <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
        {forPatient && (
          <span style={{ fontSize: 12, color: "var(--muted)", fontStyle: "italic" }}>
            for {forPatient}
          </span>
        )}
        {language && (
          <span
            style={{
              fontSize: 10,
              padding: "3px 8px",
              borderRadius: 100,
              background: "var(--ocean-soft)",
              color: "var(--ocean)",
              textTransform: "uppercase",
              letterSpacing: 1.2,
              fontFamily: "var(--sans)",
              fontWeight: 600,
            }}
          >
            {language}
          </span>
        )}
      </div>
    </nav>
  );
}
