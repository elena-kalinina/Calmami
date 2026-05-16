import { Link, Navigate, Route, Routes } from "react-router-dom";
import { DoctorForm } from "./components/DoctorForm";
import { HeartIcon, Logo } from "./components/Logo";
import { PatientApp } from "./components/PatientApp";
import { QrPage } from "./components/QrPage";

function Home() {
  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: 40,
        textAlign: "center",
      }}
    >
      <div
        className="rise d1"
        style={{
          width: 72,
          height: 72,
          borderRadius: "50%",
          background: "linear-gradient(135deg, var(--terra-soft), var(--linen))",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          marginBottom: 28,
          boxShadow: "0 8px 32px rgba(196, 115, 91, 0.15)",
        }}
      >
        <HeartIcon size={30} color="rgba(196, 115, 91, 0.8)" />
      </div>

      <div className="rise d2" style={{ maxWidth: 480 }}>
        <Logo size={36} />
        <p
          style={{
            fontSize: 12,
            color: "var(--muted)",
            textTransform: "uppercase",
            letterSpacing: 2.5,
            marginTop: 6,
            marginBottom: 28,
            fontStyle: "italic",
          }}
        >
          your pre-surgery companion
        </p>
        <p
          style={{
            fontSize: 16,
            color: "var(--warm)",
            lineHeight: 1.8,
            marginBottom: 36,
          }}
        >
          A calm visual briefing for patients before surgery. The doctor pastes their note; the patient
          scans a QR code and meets their companion.
        </p>
      </div>

      <div className="rise d3" style={{ display: "flex", gap: 12, justifyContent: "center" }}>
        <Link to="/doctor" className="pill pill-main" style={{ textDecoration: "none" }}>
          I am a clinician
        </Link>
        <Link
          to="/session/brain_tumor"
          className="pill pill-soft"
          style={{ textDecoration: "none" }}
        >
          See a demo
        </Link>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/doctor" element={<DoctorForm />} />
      <Route path="/qr/:id" element={<QrPage />} />
      <Route path="/session/:id" element={<PatientApp />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
