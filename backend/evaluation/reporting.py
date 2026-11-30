"""Offline aggregation of saved evaluation data; never makes provider calls."""

import csv
import json
from pathlib import Path

from evaluation.metrics import aggregate_human_reviews


def aggregate_run(run_dir: Path) -> dict[str, object]:
    result_files = sorted(run_dir.glob("*.json"))
    if not result_files:
        raise FileNotFoundError("No evaluation JSON found in the supplied run directory.")
    data = json.loads(result_files[0].read_text(encoding="utf-8"))
    review_file = next(iter(run_dir.glob("*-annotations.csv")), None)
    reviews = list(csv.DictReader(review_file.open(encoding="utf-8"))) if review_file else []
    human = aggregate_human_reviews(reviews)
    rows = []
    for measurement in data.get("measurements", []):
        rows.append({"algorithm": measurement.get("algorithm"), "difficulty": measurement.get("difficulty"), "prompt_type": measurement.get("variant"), "concept_coverage_percent": measurement.get("concept_coverage", {}).get("percent"), "readability": measurement.get("readability", {}).get("flesch_reading_ease"), "difficulty_alignment_percent": measurement.get("difficulty_alignment", {}).get("percent"), "formula_coverage_percent": measurement.get("formula_coverage", {}).get("percent"), "input_tokens": measurement.get("prompt_tokens"), "output_tokens": measurement.get("output_tokens"), "latency_seconds": measurement.get("latency_seconds"), "technical_correctness_status": "Pending" if human["reviewed_count"] == 0 else human["normalized_technical_correctness_percent"]})
    out = run_dir / "basic-vs-adaptive.csv"
    with out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ["algorithm"]); writer.writeheader(); writer.writerows(rows)
    difficulty_out = run_dir / "by-difficulty.csv"
    with difficulty_out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ["algorithm"]); writer.writeheader(); writer.writerows(rows)
    _charts(run_dir, rows)
    return {"rows": len(rows), "human_review": human, "comparison_csv": str(out), "difficulty_csv": str(difficulty_out)}


def _charts(run_dir: Path, rows: list[dict[str, object]]) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        (run_dir / "charts-unavailable.txt").write_text("matplotlib is not installed; charts were not generated.", encoding="utf-8")
        return
    metrics = [("concept_coverage_percent", "Concept coverage"), ("readability", "Readability"), ("formula_coverage_percent", "Formula coverage"), ("input_tokens", "Input tokens"), ("latency_seconds", "Generation latency")]
    for field, title in metrics:
        values = [row[field] for row in rows if isinstance(row.get(field), (int, float))]
        figure, axis = plt.subplots(figsize=(6, 3)); axis.set_title(title)
        if values: axis.bar(range(len(values)), values)
        else: axis.text(.5, .5, "Unavailable/Pending", ha="center", va="center", transform=axis.transAxes)
        figure.tight_layout(); figure.savefig(run_dir / f"{field}.png", dpi=150); plt.close(figure)
