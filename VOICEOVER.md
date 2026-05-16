# Calmami — Submission Voiceover Script

## HOW TO RECORD

1. Copy the TTS TEXT block below into your TTS tool of choice (ElevenLabs, Gradium, etc.)
2. Record the voiceover
3. In your video editor: layer the voiceover over the screen recording
   - 0:00–0:75 (or until voiceover ends): doctor form + QR generation screen
   - Remainder: play the live session with its own narration + voice audio

---

## TTS TEXT
*(Edit this block freely — it is the only thing that goes into the voice recording)*

Every year, millions of patients walk into surgery scared and under-informed. They don't Google out of curiosity — they Google because their surgeon had four minutes between two other patients, and there was simply no time. So they type "will I survive my knee replacement" at midnight and end up more anxious than before. Hospitals know this. They budget real resources for pre-surgery debriefs — and it still isn't enough.

We built Calmami. Calm, plus ami — French for friend. A calm friend that scales.

Here is how it works. A doctor pastes a clinical note — one sentence, full medical jargon — selects the patient's language, and clicks send. That single action triggers our pipeline. Tavily searches a curated whitelist of authoritative medical sources — Mayo Clinic, Cleveland Clinic, NIH — and retrieves both grounding text and real medical images. Those images are not decoration. We feed them directly into GPT-4o vision to generate anatomically precise prompts, which we then pass to fal-dot-ai's Tripo3D to render patient-specific 3D models of the organ, the pathology, and the surgical result. Meanwhile, OpenAI synthesises a fully personalised session: a personal note addressed to this patient, empathetic narration for each stage, and a set of generated FAQ questions — because the questions a knee replacement patient has are not the same as the questions a bypass patient has. Gradium voices — Olivia in English, Claire in French — then narrate it all aloud.

Thirty seconds later, a QR code appears. The patient scans it on their phone and meets their companion.

What the patient sees is not a generic brochure. It is their procedure, their anatomy, their questions — explained in their language, spoken in a warm voice, at their pace. That is the bet: personalisation at the moment it matters most.

Calmami. The doctor's voice, scaled.

---

## SCREEN RECORDING CUE SHEET

| Time | What is on screen |
|------|-------------------|
| 0:00 | Doctor form at `/doctor` — blank |
| 0:05 | Paste clinical note (e.g. knee replacement note for Alex) |
| 0:10 | Select language EN, click **Generate** |
| 0:15 – 0:40 | Spinner / pipeline running — show the terminal log briefly if possible |
| 0:40 | QR code appears |
| 0:45 | Scan QR / navigate to `/session/6db9f9c77c` |
| 0:50 → end | Let the session run with its own audio: welcome narration → stage 1 (organ) → stage 2 (pathology) → stage 3 (surgery) → show chat / FAQ questions being clicked |

---

## EDITING NOTES

- Voiceover ends before session audio kicks in — no overlap needed
- If the pipeline takes > 30s during recording, cut and splice to the QR moment
- The 3D model rotation in `<model-viewer>` is auto-spin — no interaction needed
- Click one pre-generated question at the end to show voice Q&A working
- Suggested total runtime: **90 – 120 seconds** (voiceover ≈ 70s + session highlights ≈ 30–50s)

---

## KEY TALKING POINTS (for live Q&A after the video)

- **Why restricted Tavily sources?** Hallucination risk. If we search the open web a patient could see misinformation. We whitelist peer-reviewed and hospital sources only.
- **Why 3D and not just images?** 3D is rotatable, explorable, and emotionally different from a flat diagram. The patient owns it.
- **Why personalised questions?** A meniscus patient and a bypass patient have completely different anxieties. Generic FAQ is lazy and wrong.
- **Multilingual from day one?** Yes — the same pipeline generates EN or FR (or any language) from a single toggle. The voice switches automatically: Olivia for EN, Claire for FR.
- **Medical disclaimer?** Generated and displayed on every session. Calmami is educational, not medical advice.
