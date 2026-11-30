"""Run the live, reproducible Gemini prompt comparison."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from evaluation.runner import run_experiment
from evaluation.reporting import aggregate_run
from app.config import settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare basic and adaptive ML-notes prompts.")
    default_model = settings.groq_model if settings.llm_provider == "groq" else settings.gemini_model
    parser.add_argument("--model", default=default_model)
    parser.add_argument("--provider", choices=("groq", "gemini"), default=settings.llm_provider)
    parser.add_argument("--output", type=Path, default=Path("evaluation/results/latest.json"))
    parser.add_argument("--aggregate", type=Path, default=None, help="Offline report regeneration directory; makes zero LLM calls.")
    parser.add_argument("--case-limit", type=int, default=None)
    parser.add_argument("--delay", type=float, default=2.0, help="Seconds to pause between provider calls.")
    parser.add_argument("--consistency-repeats", type=int, default=0, help="Opt-in repeat count; 0 disables consistency calls.")
    parser.add_argument("--consistency-subset", default=None, help="Optional algorithm identifier for a future consistency subset.")
    args = parser.parse_args()

    if args.aggregate:
        report = aggregate_run(args.aggregate)
        print(f"Regenerated reports for {report['rows']} measurements without provider calls.")
        return 0

    api_key = settings.groq_api_key if args.provider == "groq" else settings.gemini_api_key
    if not api_key:
        required_key = "GROQ_API_KEY" if args.provider == "groq" else "GEMINI_API_KEY or GOOGLE_API_KEY"
        print(f"{required_key} is required for a live evaluation; no results were generated.", file=sys.stderr)
        return 2
    if args.case_limit is not None and args.case_limit < 1:
        parser.error("--case-limit must be at least 1")

    run_dir = args.output.parent / datetime.now().strftime("run-%Y%m%d-%H%M%S")
    output_path = run_dir / args.output.name
    result = run_experiment(
        api_key=api_key,
        model=args.model,
        output_path=output_path,
        case_limit=args.case_limit,
        delay=args.delay,
        provider=args.provider,
        consistency_repeats=args.consistency_repeats,
        consistency_subset=args.consistency_subset,
    )
    print(
        f"Wrote {result['measurement_count']} measurements across {result['case_count']} cases to {output_path}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
