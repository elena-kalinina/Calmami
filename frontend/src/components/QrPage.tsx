import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { CalmamiNav } from "./CalmamiNav";

const BASE = import.meta.env.VITE_API_BASE_URL || "/api";

export function QrPage() {
  const { id } = useParams<{ id: string }>();
  const [sessionUrl, setSessionUrl] = useState<string>("");

  useEffect(() => {
    if (!id) return;
    setSessionUrl(`${window.location.origin}/session/${id}`);
  }, [id]);

  if (!id) return null;
  const qrSrc = `${BASE}/sessions/${id}/qr.png`;

  return (
    <div>
      <CalmamiNav />
      <div
        style={{
          minHeight: "calc(100vh - 56px)",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          padding: 40,
        }}
      >
        <div className="rise d1" style={{ textAlign: "center", maxWidth: 420 }}>
          <p className="eyebrow" style={{ color: "var(--ocean)" }}>
            Ready
          </p>
          <h1
            className="display"
            style={{ fontSize: 26, marginTop: 6, marginBottom: 12, lineHeight: 1.3 }}
          >
            Send this to your patient
          </h1>
          <p style={{ fontSize: 15, color: "var(--muted)", marginBottom: 28, lineHeight: 1.7 }}>
            Have them scan this code from their phone. The visuals will be there waiting for them.
          </p>
        </div>

        <div
          className="rise d2"
          style={{
            background: "white",
            padding: 24,
            borderRadius: 28,
            boxShadow: "0 12px 48px rgba(46, 41, 37, 0.08)",
          }}
        >
          <img src={qrSrc} alt="QR code" style={{ width: 240, height: 240, display: "block" }} />
        </div>

        <p
          className="rise d3"
          style={{
            fontSize: 12,
            color: "var(--muted)",
            marginTop: 20,
            wordBreak: "break-all",
            fontFamily: "var(--sans)",
            opacity: 0.7,
          }}
        >
          {sessionUrl}
        </p>

        <div className="rise d4" style={{ display: "flex", gap: 12, marginTop: 28 }}>
          <Link to={`/session/${id}`} className="pill pill-soft" style={{ textDecoration: "none" }}>
            Preview as patient
          </Link>
          <Link to="/doctor" className="pill pill-warm" style={{ textDecoration: "none" }}>
            New patient
          </Link>
        </div>
      </div>
    </div>
  );
}
