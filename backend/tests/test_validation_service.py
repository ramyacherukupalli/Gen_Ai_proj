from app.schemas.request import GenerateNotesRequest
from app.services.validation_service import find_missing_optional_sections


def test_comparisons_accepts_heading_vs_and_markdown_table() -> None:
    request = GenerateNotesRequest(
        algorithm="logistic_regression", difficulty="beginner", notes_format="detailed",
        optional_sections=["comparisons"],
    )
    assert find_missing_optional_sections("## Comparison with Other Models\n\n| Model | Strength |\n| --- | --- |\n| SVM | Margin |", request) == []
    assert find_missing_optional_sections("## Logistic Regression vs. SVM\nText", request) == []
