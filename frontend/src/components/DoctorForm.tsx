import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import type { Language } from "../types/session";
import { CalmamiNav } from "./CalmamiNav";

export function DoctorForm() {
  const nav = useNavigate();
  const [language, setLanguage] = useState<Language>("en");
  const [patientName, setPatientName] = useState("");
  const [procedureLabel, setProcedureLabel] = useState("");
  const [scheduledDate, setScheduledDate] = useState("");
  const [medicalNote, setMedicalNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await api.createSession({
        medical_note: medicalNote,
        patient_name: patientName,
        procedure_label: procedureLabel,
        scheduled_date: scheduledDate || undefined,
        language,
      });
      nav(`/qr/${res.session_id}`);
    } catch (err) {
      setError(String(err));
      setBusy(false);
    }
  };

  return (
    <div>
      <CalmamiNav />
      <div style={{ padding: "40px 24px" }}>
        <div style={{ maxWidth: 640, margin: "0 auto" }}>
          <div className="rise d1">
            <p className="eyebrow" style={{ color: "var(--ocean)" }}>
              For the care team
            </p>
            <h1
              className="display"
              style={{ fontSize: 28, marginTop: 6, marginBottom: 8, lineHeight: 1.3 }}
            >
              Create a patient companion
            </h1>
            <p style={{ fontSize: 15, color: "var(--muted)", marginBottom: 32, lineHeight: 1.7 }}>
              Paste your clinical note. Calmami will prepare a calm, visual, voice-enabled briefing for
              your patient and give you back a QR code to send them.
            </p>
          </div>

          <form
            onSubmit={submit}
            className="rise d2"
            style={{ display: "flex", flexDirection: "column", gap: 14 }}
          >
            <div style={{ display: "flex", gap: 12 }}>
              <input
                className="field"
                placeholder="Patient first name"
                value={patientName}
                onChange={(e) => setPatientName(e.target.value)}
                required
              />
              <select
                className="field"
                value={language}
                onChange={(e) => setLanguage(e.target.value as Language)}
                style={{ maxWidth: 160 }}
              >
                <option value="en">English</option>
                <option value="fr">Français</option>
              </select>
            </div>

            <input
              className="field"
              placeholder="Procedure (plain-language label, e.g. 'Aortic valve replacement')"
              value={procedureLabel}
              onChange={(e) => setProcedureLabel(e.target.value)}
              required
            />

            <input
              className="field"
              placeholder="Scheduled date (optional)"
              value={scheduledDate}
              onChange={(e) => setScheduledDate(e.target.value)}
            />

            <textarea
              className="field"
              placeholder="Paste your clinical note here..."
              value={medicalNote}
              onChange={(e) => setMedicalNote(e.target.value)}
              required
            />

            {error && (
              <div style={{ color: "var(--terracotta)", fontSize: 14, fontStyle: "italic" }}>
                {error}
              </div>
            )}

            <button
              className="pill pill-main"
              type="submit"
              disabled={busy}
              style={{ fontSize: 16, padding: "16px 28px", marginTop: 8 }}
            >
              {busy ? "Preparing the companion (this takes a couple of minutes)..." : "Create QR code"}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
