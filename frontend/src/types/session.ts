export type Language = "en" | "fr";

export interface Stage {
  id: "organ" | "pathology" | "surgery";
  title: string;
  narration: string;
  three_d_prompt: string;
  support_image_query: string;
  glb_url: string | null;
  support_image_url: string | null;
}

export interface SessionBundle {
  patient_friendly_summary: string;
  stages: Stage[];
  suggested_questions: string[];
  personal_note_html: string;
  voice_persona_brief: string;
  medical_disclaimer: string;
}

export interface SessionMeta {
  session_id: string;
  created_at: string;
  patient_name: string;
  procedure_label: string;
  scheduled_date?: string | null;
  language: Language;
  medical_note: string;
}

export interface SessionRecord {
  meta: SessionMeta;
  bundle: SessionBundle;
}

export interface ChatMessage {
  role: "user" | "assistant";
  text: string;
}
