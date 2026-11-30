"""Validation of LLM output before it is returned by the API."""

import re

from app.schemas.request import GenerateNotesRequest
from app.services.prompt_service import selected_section_heading


class GeneratedNotesValidationError(ValueError):
    """Raised when generated content is not safe to return as notes."""


SECTION_HEADING_ALIASES = {
    "formulas": ("formulas?", "mathematical concepts?", "mathematical details?"),
    "examples": ("examples?", "worked examples?", "illustrative examples?"),
    "advantages_disadvantages": (
        "advantages and disadvantages",
        "pros and cons",
        "strengths and limitations",
    ),
    "applications": ("applications?", "use cases?"),
    "comparisons": ("comparisons?", "comparison with .+"),
    "important_questions": ("important questions?", "exam questions?", "frequently asked questions?"),
}


def validate_generated_notes(notes: str) -> str:
    """Require a non-empty, reasonably bounded text response."""

    if not isinstance(notes, str):
        raise GeneratedNotesValidationError("Generated notes must be text.")

    normalized_notes = notes.replace("\r\n", "\n").strip()
    if not normalized_notes:
        raise GeneratedNotesValidationError("Generated notes cannot be empty.")
    if len(normalized_notes) > 100_000:
        raise GeneratedNotesValidationError("Generated notes exceed the allowed size.")
    if any(ord(character) < 32 and character not in "\n\t" for character in normalized_notes):
        raise GeneratedNotesValidationError("Generated notes contain invalid control characters.")
    return normalized_notes


def find_missing_optional_sections(
    notes: str, request: GenerateNotesRequest
) -> list[str]:
    """Return selected sections whose Markdown headings are absent."""

    missing = []
    for section in request.optional_sections:
        if section == "comparisons" and _has_comparison_section(notes):
            continue
        aliases = SECTION_HEADING_ALIASES.get(section, (re.escape(selected_section_heading(section)),))
        if not any(re.search(rf"(?im)^\s*#+\s+{alias}\s*$", notes) for alias in aliases):
            missing.append(section)
    return missing


def _has_comparison_section(notes: str) -> bool:
    """Recognize valid comparison headings and Markdown comparison tables."""

    heading_pattern = r"(?im)^\s*#+\s*(?:comparison(?:s)?(?:\s+(?:with|of|between)\b.*)?|.+?\s+vs\.?\s+.+?)\s*$"
    markdown_table_pattern = r"(?m)^\s*\|?.+\|.+\|?\s*$\n^\s*\|?\s*:?-{3,}:?\s*\|"
    return bool(re.search(heading_pattern, notes) or re.search(markdown_table_pattern, notes))
