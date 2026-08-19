"""College data loading and document preparation."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "sample_colleges.csv"


def load_colleges() -> pd.DataFrame:
    """Load the college dataset from CSV."""
    return pd.read_csv(DATA_PATH)


def college_to_text(row: pd.Series) -> str:
    """Serialize one college record into a retrieval-friendly text block."""
    placement = row["avg_placement_lpa"]
    if placement == 0:
        placement_note = (
            "avg_placement_lpa=0 (not reported / not applicable — "
            "see about field for context)"
        )
    else:
        placement_note = f"avg_placement_lpa={placement} lakhs per annum"

    return (
        f"college_id: {row['college_id']}\n"
        f"name: {row['name']}\n"
        f"city: {row['city']}, state: {row['state']}\n"
        f"type: {row['type']}\n"
        f"courses_offered: {row['courses_offered']}\n"
        f"annual_fees_inr: {int(row['annual_fees_inr'])} (per academic year, excludes hostel/mess/extra charges in about)\n"
        f"last_year_cutoff_pct: {int(row['last_year_cutoff_pct'])} (hard minimum aggregate percentage)\n"
        f"total_seats: {int(row['total_seats'])}\n"
        f"hostel_available: {row['hostel_available']}\n"
        f"naac_grade: {row['naac_grade']}\n"
        f"{placement_note}\n"
        f"established_year: {int(row['established_year'])}\n"
        f"about: {row['about']}"
    )


def colleges_to_records(df: pd.DataFrame) -> list[dict]:
    """Convert dataframe rows to structured records for prompting."""
    records = []
    for _, row in df.iterrows():
        records.append(
            {
                "college_id": row["college_id"],
                "name": row["name"],
                "city": row["city"],
                "state": row["state"],
                "type": row["type"],
                "courses_offered": row["courses_offered"],
                "annual_fees_inr": int(row["annual_fees_inr"]),
                "last_year_cutoff_pct": int(row["last_year_cutoff_pct"]),
                "total_seats": int(row["total_seats"]),
                "hostel_available": row["hostel_available"],
                "naac_grade": row["naac_grade"],
                "avg_placement_lpa": float(row["avg_placement_lpa"]),
                "established_year": int(row["established_year"]),
                "about": row["about"],
                "retrieval_text": college_to_text(row),
            }
        )
    return records


def records_as_json(records: list[dict]) -> str:
    """Compact JSON for LLM context (without retrieval_text)."""
    payload = []
    for record in records:
        payload.append({k: v for k, v in record.items() if k != "retrieval_text"})
    return json.dumps(payload, indent=2, ensure_ascii=False)
