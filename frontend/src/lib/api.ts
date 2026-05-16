import type { ChatMessage, Language, SessionRecord } from "../types/session";

const BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function jfetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export interface CreateSessionRequest {
  medical_note: string;
  patient_name: string;
  procedure_label: string;
  scheduled_date?: string;
  language: Language;
}

export interface CreateSessionResponse {
  session_id: string;
  qr_data_url: string;
  session_url: string;
}

export const api = {
  createSession: (req: CreateSessionRequest) =>
    jfetch<CreateSessionResponse>("/sessions", { method: "POST", body: JSON.stringify(req) }),

  getSession: (id: string) => jfetch<SessionRecord>(`/sessions/${id}`),

  chat: (id: string, history: ChatMessage[], question: string) =>
    jfetch<{ answer: string }>(`/sessions/${id}/chat`, {
      method: "POST",
      body: JSON.stringify({ history, question }),
    }),

  narrate: (id: string, text: string) =>
    jfetch<{ audio_b64: string; audio_mime: string }>(`/sessions/${id}/narrate`, {
      method: "POST",
      body: JSON.stringify({ text }),
    }),

  voice: async (id: string, audioBlob: Blob, history: ChatMessage[]) => {
    const form = new FormData();
    form.append("audio", audioBlob, "input.webm");
    form.append("history_json", JSON.stringify(history));
    const res = await fetch(`${BASE}/sessions/${id}/voice`, { method: "POST", body: form });
    if (!res.ok) throw new Error(await res.text());
    return res.json() as Promise<{
      transcript: string;
      answer: string;
      audio_b64: string;
      audio_mime: string;
    }>;
  },
};
