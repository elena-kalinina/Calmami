# Calmami

> *your pre-surgery companion*

| Knee replacement — post-surgery | Coronary bypass — surgery | Brain — craniotomy |
|:---:|:---:|:---:|
| ![Knee replacement](https://my.clevelandclinic.org/-/scassets/images/org/health/articles/knee-replacement) | ![Bypass surgery](https://my.clevelandclinic.org/-/scassets/images/org/health/articles/16897-bypass-surgery) | ![Craniotomy](https://assets.neurosurgicalatlas.com/aaroncohen-gadol-com/patients/craniotomy-Fig1.jpg) |

An empathic pre-surgery patient companion. A surgeon pastes a jargon-heavy clinical note; a backend pipeline (Tavily research + OpenAI synthesis + fal.ai Tripo3D) precomputes a patient-friendly briefing — three visual stages (organ, pathology, surgery) with 3D anatomy, supporting images, a personal note, voice persona, and FAQ. The patient scans a QR code from their phone and meets their calm companion: visuals, narration, voice Q&A, and a clear medical disclaimer.

Built for the Paris hackathon. Multilingual (EN / FR) from day one — the name itself works in both.

The active visual reference of record is [`calmami.jsx`](calmami.jsx). The earlier prototype [`surgery-companion.jsx`](surgery-companion.jsx) is superseded and kept for history only.

## Stack

- Frontend: React + Vite + TypeScript, `<model-viewer>` for GLB rendering, brand ported from [`calmami.jsx`](calmami.jsx) (Playfair Display + Libre Baskerville, cream / linen / sand / terracotta / sage / ocean palette)
- Backend: Python FastAPI (async)
- LLM: OpenAI `gpt-4o` with structured outputs (`response_format=SessionBundle`)
- Research: Tavily, scoped to authoritative medical domains
- 3D: fal.ai Tripo3D (text-to-3D → GLB)
- Voice: Gradium TTS (Olivia EN / Claire FR) + SLNG STT (Deepgram Nova 3 Medical) with OpenAI Whisper fallback

## Layout

```
backend/
  app/          FastAPI app + provider clients
  scripts/      api_smoketests.py, prebake.py
  requirements.txt
frontend/
  src/          React + TS app (Calmami brand)
  package.json
cases/          pre-baked SessionRecord JSON for demo cases
calmami.jsx                 active design reference
surgery-companion.jsx       earlier prototype (superseded, retained for history)
```

## Quickstart

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # fill in keys
```

Run the API:
```bash
uvicorn app.main:app --reload --port 8000
```

Health check: `curl http://localhost:8000/healthz`.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env       # usually fine as-is for local dev (uses /api proxy)
npm run dev
```

Visit `http://localhost:5173`.

### 3. Smoketest every provider

```bash
cd backend
python -m scripts.api_smoketests
```

Each line is OK or FAIL. Set `SKIP_FAL=1` to skip the slow/pricey fal.ai test while iterating.

### 4. Pre-bake demo cases

```bash
cd backend
python -m scripts.prebake                       # all cases, EN + FR
python -m scripts.prebake brain_tumor           # one case
python -m scripts.prebake --lang fr             # only French versions
```

Output lands in `cases/<id>.json`. The patient app can then be opened at `/session/<id>` (e.g. `/session/brain_tumor`, `/session/heart_bypass_fr`).

## Routes

Frontend:
- `/` — landing
- `/doctor` — clinician form
- `/qr/:id` — QR code for the just-created session
- `/session/:id` — patient experience

Backend:
- `POST /sessions` — run pipeline → return `{session_id, qr_data_url, session_url}`
- `GET /sessions/{id}` — full SessionRecord
- `POST /sessions/{id}/chat` — grounded chat reply
- `POST /sessions/{id}/voice` — audio in → `{transcript, answer, audio_b64}`
- `GET /sessions/{id}/qr.png`
- `GET /healthz`

## Demo cases (pre-baked)

| ID | Language | Procedure |
|---|---|---|
| `brain_tumor` | EN | Frontal lobe benign tumour resection |
| `knee_meniscus` | EN | Arthroscopic partial meniscectomy |
| `heart_bypass` | EN | Coronary artery bypass grafting |
| `brain_tumor_fr` | FR | Résection d'un méningiome du lobe frontal |
| `knee_meniscus_fr` | FR | Méniscectomie partielle arthroscopique |
| `heart_bypass_fr` | FR | Pontage aorto-coronarien |

## The framing line

*Calmami. The doctor's voice, scaled.*

## Disclaimer

Calmami is an educational support tool. It is not medical advice and does not replace your surgical team.
