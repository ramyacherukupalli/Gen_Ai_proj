"""Transparent, deterministic metrics for prompt-evaluation records."""

import re
from collections.abc import Iterable


CONCEPT_SYNONYMS = {
    "log-odds": ("log odds", "logit"), "gini": ("gini impurity", "gini index"),
    "out-of-bag": ("out of bag", "oob"), "support vectors": ("support vector",),
    "conditional independence": ("conditionally independent",), "feature scaling": ("feature normalization", "normalization"),
}
FORMULAS = {
    "logistic_regression": ("sigmoid function",), "decision_tree": ("entropy", "information gain", "gini index"),
    "random_forest": ("majority voting", "probability averaging"), "svm": ("hyperplane", "hinge loss"),
    "naive_bayes": ("bayes theorem",), "knn": ("euclidean distance",),
}


def concept_coverage(notes: str, expected_concepts: Iterable[str]) -> dict[str, object]:
    """Calculate exact expected-concept coverage; this is not a correctness claim."""

    normalized_notes = notes.casefold()
    concepts = tuple(expected_concepts)
    matched = [concept for concept in concepts if _matches_concept(normalized_notes, concept)]
    missing = [concept for concept in concepts if concept not in matched]
    percentage = round((len(matched) / len(concepts)) * 100, 2) if concepts else 100.0
    return {"matched": matched, "missing": missing, "expected": list(concepts), "total_expected": len(concepts), "percent": percentage}


def formula_coverage(notes: str, algorithm: str) -> dict[str, object]:
    """Detect named formula concepts in plain text, Unicode, or LaTeX notation."""
    expected = FORMULAS[algorithm]
    found = []
    for formula in expected:
        pattern = re.escape(formula).replace(r"\ ", r"[\s_-]*")
        aliases = {formula, formula.replace(" theorem", "' theorem"), formula.replace(" function", "")}
        match = next((re.search(re.escape(alias).replace(r"\ ", r"[\s_-]*"), notes, re.I) for alias in aliases), None)
        if match or _formula_math_pattern(notes, formula):
            start = (match.start() if match else 0)
            found.append({"name": formula, "snippet": notes[max(0, start - 50): start + 140].replace("\n", " ").strip()})
    return {"expected": list(expected), "found": found, "total_expected": len(expected), "percent": _percent(len(found), len(expected))}


def jaccard_similarity(first: Iterable[str], second: Iterable[str]) -> float:
    first_set, second_set = set(first), set(second)
    return 1.0 if not first_set and not second_set else round(len(first_set & second_set) / len(first_set | second_set), 4)


def aggregate_human_reviews(rows: Iterable[dict[str, str]]) -> dict[str, object]:
    """Aggregate only filled technical ratings; legacy CSV rows remain valid."""
    scores = []
    for row in rows:
        try:
            value = int((row.get("technical_correctness_1_to_5") or row.get("correctness_score_1_to_5") or "").strip())
            if 1 <= value <= 5: scores.append(value)
        except ValueError: pass
    average = round(sum(scores) / len(scores), 2) if scores else None
    return {"reviewed_count": len(scores), "average_technical_score": average, "normalized_technical_correctness_percent": round(average / 5 * 100, 2) if average is not None else None}


def _matches_concept(notes: str, concept: str) -> bool:
    variants = (concept, *CONCEPT_SYNONYMS.get(concept, ()))
    return any(variant.casefold() in notes for variant in variants)


def _formula_math_pattern(notes: str, formula: str) -> bool:
    patterns = {"sigmoid function": r"(?:sigmoid|σ\s*\(|1\s*/\s*\(?1\s*\+\s*e)", "entropy": r"(?:entropy|\bH\s*\()", "information gain": r"(?:information\s*gain|\bIG\s*\()", "gini index": r"(?:gini|1\s*[-−]\s*Σ)", "majority voting": r"(?:majority\s*vote|argmax)", "probability averaging": r"(?:probability\s*averag|mean.*probabilit)", "hyperplane": r"(?:hyperplane|w\s*[·.]\s*x\s*\+\s*b)", "hinge loss": r"(?:hinge\s*loss|max\s*\(\s*0\s*,\s*1)", "bayes theorem": r"(?:bayes|P\s*\(.*\|.*\))", "euclidean distance": r"(?:euclidean|√|sqrt.*Σ)"}
    return bool(re.search(patterns[formula], notes, re.I))


def _percent(numerator: int, denominator: int) -> float:
    return round(numerator / denominator * 100, 2) if denominator else 0.0


def estimated_api_cost(input_tokens: int | None, output_tokens: int | None, pricing: dict[str, object]) -> dict[str, float | None]:
    """Calculate only when authoritative prices and real token metadata both exist."""
    input_price, output_price = pricing.get("input_price_per_1m"), pricing.get("output_price_per_1m")
    if not isinstance(input_price, (int, float)) or not isinstance(output_price, (int, float)) or input_tokens is None or output_tokens is None:
        return {"input_estimated_api_cost": None, "output_estimated_api_cost": None, "total_estimated_api_cost": None}
    input_cost = input_tokens / 1_000_000 * input_price
    output_cost = output_tokens / 1_000_000 * output_price
    return {"input_estimated_api_cost": round(input_cost, 10), "output_estimated_api_cost": round(output_cost, 10), "total_estimated_api_cost": round(input_cost + output_cost, 10)}


def readability(notes: str) -> dict[str, float | int]:
    """Return basic text statistics and an approximate Flesch reading-ease score."""

    words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", notes)
    sentences = [segment for segment in re.split(r"[.!?]+", notes) if segment.strip()]
    word_count = len(words)
    sentence_count = max(len(sentences), 1)
    syllable_count = sum(_estimate_syllables(word) for word in words)
    score = (
        206.835 - 1.015 * (word_count / sentence_count) - 84.6 * (syllable_count / word_count)
        if word_count
        else 0.0
    )
    return {
        "word_count": word_count,
        "sentence_count": len(sentences),
        "flesch_reading_ease": round(score, 2),
    }


def difficulty_alignment(notes: str, difficulty: str) -> dict[str, object]:
    """Score observable cues for the requested level, not pedagogical quality."""

    expected_cues = {
        "beginner": ("example", "intuitive", "simple", "plain language"),
        "intermediate": ("formula", "assumption", "worked example", "technical"),
        "advanced": ("optimization", "complexity", "limitation", "mathematical"),
    }
    cues = expected_cues[difficulty]
    normalized_notes = notes.casefold()
    matched = [cue for cue in cues if cue in normalized_notes]
    return {
        "matched_cues": matched,
        "expected_cues": list(cues),
        "percent": round((len(matched) / len(cues)) * 100, 2),
    }


def _estimate_syllables(word: str) -> int:
    groups = re.findall(r"[aeiouy]+", word.casefold())
    return max(len(groups), 1)
