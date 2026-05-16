"""Pre-bake the demo cases. Run BEFORE the hackathon, then commit /cases/*.json.

Usage:
    cd backend
    python -m scripts.prebake                  # all cases
    python -m scripts.prebake brain_tumor      # one case by id
    python -m scripts.prebake --lang fr        # only the French versions

Outputs SessionRecord JSON files at /cases/<id>.json. The patient app can load
them by visiting /session/<id>.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import store  # noqa: E402
from app.pipeline import run_pipeline  # noqa: E402
from app.schemas import CreateSessionRequest, Language  # noqa: E402


@dataclass
class Case:
    case_id: str
    patient_name: str
    procedure_label: str
    medical_note: str
    scheduled_date: str | None = None


CASES_EN: list[Case] = [
    Case(
        case_id="brain_tumor",
        patient_name="Sam",
        procedure_label="Frontal lobe benign tumour resection",
        medical_note=(
            "Right frontal lobe meningioma, ~3.2cm, slow-growing, benign. "
            "Awake craniotomy with intraoperative cortical mapping scheduled. "
            "No prior neurosurgical history. ASA II."
        ),
        scheduled_date="June 20, 2026",
    ),
    Case(
        case_id="knee_meniscus",
        patient_name="Alex",
        procedure_label="Arthroscopic partial meniscectomy",
        medical_note=(
            "Left knee medial meniscus complex tear, persistent mechanical symptoms "
            "despite 8 weeks of conservative management. Arthroscopic partial "
            "meniscectomy planned, outpatient, regional anaesthesia."
        ),
        scheduled_date="June 8, 2026",
    ),
    Case(
        case_id="heart_bypass",
        patient_name="Sarah",
        procedure_label="Coronary artery bypass grafting (CABG)",
        medical_note=(
            "Triple-vessel coronary artery disease with reduced EF (45%). "
            "Off-pump CABG planned using LIMA to LAD and saphenous vein grafts "
            "to OM and RCA. Sternotomy approach."
        ),
        scheduled_date="June 12, 2026",
    ),
]


# French versions: same cases, French note text where realistic, French target language.
CASES_FR: list[Case] = [
    Case(
        case_id="brain_tumor_fr",
        patient_name="Camille",
        procedure_label="Résection d'un méningiome du lobe frontal",
        medical_note=(
            "Méningiome frontal droit ~3.2cm, bénin, à croissance lente. "
            "Craniotomie éveillée avec cartographie corticale peropératoire prévue. "
            "Pas d'antécédents neurochirurgicaux. ASA II."
        ),
        scheduled_date="20 juin 2026",
    ),
    Case(
        case_id="knee_meniscus_fr",
        patient_name="Léo",
        procedure_label="Méniscectomie partielle arthroscopique",
        medical_note=(
            "Déchirure complexe du ménisque médial du genou gauche, symptômes "
            "mécaniques persistants après 8 semaines de traitement conservateur. "
            "Méniscectomie partielle arthroscopique en ambulatoire, anesthésie locorégionale."
        ),
        scheduled_date="8 juin 2026",
    ),
    Case(
        case_id="heart_bypass_fr",
        patient_name="Marie",
        procedure_label="Pontage aorto-coronarien",
        medical_note=(
            "Coronaropathie tritronculaire avec FEVG abaissée (45%). "
            "Pontage aorto-coronarien sans CEC prévu, LIMA sur IVA et greffons "
            "veineux saphènes sur marginale et coronaire droite. Voie de sternotomie."
        ),
        scheduled_date="12 juin 2026",
    ),
]


async def bake_one(case: Case, language: Language) -> None:
    print(f"[prebake] {case.case_id} ({language}) starting...")
    req = CreateSessionRequest(
        medical_note=case.medical_note,
        patient_name=case.patient_name,
        procedure_label=case.procedure_label,
        scheduled_date=case.scheduled_date,
        language=language,
    )
    record = await run_pipeline(req)
    # Override the random session_id with the case_id so URLs are stable.
    record.meta.session_id = case.case_id
    store.save(record)
    # Also drop a copy at /cases/<case_id>.json (not inside sessions/) for easy demo loading.
    top_level = store.CASES_DIR / f"{case.case_id}.json"
    top_level.write_text(record.model_dump_json(indent=2), encoding="utf-8")
    print(f"[prebake] {case.case_id} ({language}) done -> {top_level}")


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("case_ids", nargs="*", help="Optional list of case ids to bake.")
    parser.add_argument("--lang", choices=["en", "fr", "both"], default="both")
    args = parser.parse_args()

    selected: list[tuple[Case, Language]] = []
    if args.lang in ("en", "both"):
        for c in CASES_EN:
            if not args.case_ids or c.case_id in args.case_ids:
                selected.append((c, "en"))
    if args.lang in ("fr", "both"):
        for c in CASES_FR:
            if not args.case_ids or c.case_id in args.case_ids:
                selected.append((c, "fr"))

    if not selected:
        print("No cases matched. Available:")
        for c in CASES_EN + CASES_FR:
            print(f"  {c.case_id}")
        return 1

    for case, language in selected:
        try:
            await bake_one(case, language)
        except Exception as e:  # noqa: BLE001
            print(f"[prebake] {case.case_id} ({language}) FAILED: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
