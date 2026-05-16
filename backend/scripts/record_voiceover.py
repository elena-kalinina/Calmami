#!/usr/bin/env python3
"""
record_voiceover.py — Record the pitch voiceover using SLNG TTS.

Splits the text into chunks ≤ 1500 chars at sentence boundaries,
synthesises each chunk, then concatenates all WAV files into one.

Output: backend/scripts/voiceover_out/voiceover_full.wav
        backend/scripts/voiceover_out/chunk_01.wav, chunk_02.wav, ...

Usage:
    cd backend
    python scripts/record_voiceover.py
"""
from __future__ import annotations

# ─────────────────────────────────────────────────────────────────────────────
# VOICEOVER TEXT — edit here, then run the script
# ─────────────────────────────────────────────────────────────────────────────
VOICEOVER_TEXT = """\
Every year, millions of patients walk into surgery scared and under-informed. \
They don't ask Chat GPT out of curiosity — they ask Chat GPT because their surgeon had four minutes \
between two other patients, and there was simply no time. So they type "will I survive my \
knee replacement" at midnight and end up more anxious than before. Hospitals know this. \
They budget real resources for pre-surgery debriefs — and it still isn't enough.

We built Calmami. Calm, plus ami — French for friend. A calm friend that scales.

Here is how it works. A doctor pastes a clinical note — one sentence, full medical jargon \
— selects the patient's language, and clicks send. That single action triggers our pipeline. \
Tavily searches a curated whitelist of authoritative medical sources — Mayo Clinic, \
Cleveland Clinic, NIH — and retrieves both grounding text and real medical images. \
Those images are not decoration. We feed them directly into GPT-5.1 vision to generate \
anatomically precise prompts, which we then pass to fal-dot-ai Tripo3D to render \
patient-specific 3D models of the organ, the pathology, and the surgical result.

Meanwhile, OpenAI synthesises a fully personalised session: a personal note addressed \
to this patient, empathetic narration for each stage, and a set of generated FAQ questions \
— because the questions a knee replacement patient has are not the same as the questions \
a bypass patient has. Gradium voices — Olivia in English, Claire in French — narrate it \
all aloud. Thirty seconds later, a QR code appears. The patient scans it and meets their \
companion.

What the patient sees is not a generic brochure. It is their procedure, their anatomy, \
their questions — explained in their language, spoken in a warm voice, at their own pace. \
That is the bet: personalisation at the moment it matters most.

Calmami. The doctor's voice, scaled.\
"""
# ─────────────────────────────────────────────────────────────────────────────

import asyncio
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.voice import _synthesize_openai

OUT_DIR = Path(__file__).parent / "voiceover_out"
MAX_CHARS = 1400  # stay safely under the 1500-char limit


def split_chunks(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Split text into chunks ≤ max_chars, breaking only at sentence endings."""
    sentences = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        candidate = (current + " " + sentence).strip() if current else sentence
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            # If a single sentence exceeds the limit, split at commas
            if len(sentence) > max_chars:
                parts = sentence.split(", ")
                sub = ""
                for part in parts:
                    c = (sub + ", " + part).strip(", ") if sub else part
                    if len(c) <= max_chars:
                        sub = c
                    else:
                        if sub:
                            chunks.append(sub)
                        sub = part
                current = sub
            else:
                current = sentence
    if current:
        chunks.append(current)
    return chunks


def wav_frames(data: bytes) -> bytes:
    """Extract raw PCM frames from a WAV byte string (skip the 44-byte header)."""
    if data[:4] == b"RIFF":
        return data[44:]
    return data  # already raw / mp3 fallback


def write_wav(path: Path, chunks_pcm: list[bytes], sample_rate: int = 22050) -> None:
    """Concatenate raw PCM chunks and wrap in a single WAV file."""
    pcm = b"".join(chunks_pcm)
    num_channels = 1
    bits_per_sample = 16
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8
    data_size = len(pcm)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_size, b"WAVE",
        b"fmt ", 16, 1, num_channels,
        sample_rate, byte_rate, block_align, bits_per_sample,
        b"data", data_size,
    )
    path.write_bytes(header + pcm)


async def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)

    chunks = split_chunks(VOICEOVER_TEXT)
    print(f"Split into {len(chunks)} chunk(s):")
    for i, c in enumerate(chunks, 1):
        print(f"  [{i}] {len(c)} chars — {c[:60]}…")

    print()
    raw_chunks: list[bytes] = []
    for i, chunk in enumerate(chunks, 1):
        print(f"Synthesising chunk {i}/{len(chunks)}…")
        audio = await _synthesize_openai(chunk)
        out_path = OUT_DIR / f"chunk_{i:02d}.wav"
        out_path.write_bytes(audio)
        print(f"  → {out_path.name}  ({len(audio):,} bytes)")
        raw_chunks.append(wav_frames(audio))

    # Try to detect sample rate from first chunk header
    first = (OUT_DIR / "chunk_01.wav").read_bytes()
    sample_rate = 22050
    if first[:4] == b"RIFF" and len(first) >= 28:
        sample_rate = struct.unpack_from("<I", first, 24)[0]

    full_path = OUT_DIR / "voiceover_full.wav"
    write_wav(full_path, raw_chunks, sample_rate)
    print(f"\nDone! Full voiceover → {full_path}  ({full_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    asyncio.run(main())
