from types import SimpleNamespace

from evaluation.cases import EVALUATION_CASES
from evaluation.metrics import aggregate_human_reviews, concept_coverage, difficulty_alignment, estimated_api_cost, formula_coverage, jaccard_similarity, readability
from evaluation.runner import build_adaptive_prompt, build_basic_prompt, consistency_score, run_experiment


def test_evaluation_matrix_covers_every_algorithm_and_difficulty() -> None:
    assert len(EVALUATION_CASES) == 18
    assert {case.algorithm for case in EVALUATION_CASES} == {
        "logistic_regression",
        "decision_tree",
        "random_forest",
        "svm",
        "naive_bayes",
        "knn",
    }
    assert {case.difficulty for case in EVALUATION_CASES} == {
        "beginner",
        "intermediate",
        "advanced",
    }


def test_adaptive_prompt_has_more_specific_context_than_basic_prompt() -> None:
    case = EVALUATION_CASES[0]

    assert len(build_adaptive_prompt(case)) > len(build_basic_prompt(case))
    assert "Algorithm-specific coverage" in build_adaptive_prompt(case)


def test_metrics_report_expected_observable_values() -> None:
    notes = "A simple example explains the sigmoid formula and regularization."

    assert concept_coverage(notes, ("sigmoid", "regularization"))["percent"] == 100.0
    assert difficulty_alignment(notes, "beginner")["percent"] == 50.0
    assert readability(notes)["word_count"] == 9


def test_runner_writes_measurements_and_annotation_template(tmp_path) -> None:
    fake_response = SimpleNamespace(
        text="A simple example covers sigmoid, log-odds, and regularization.",
        usage_metadata=SimpleNamespace(
            prompt_token_count=10,
            candidates_token_count=20,
            total_token_count=30,
        ),
    )
    fake_client = SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **_: fake_response)
    )
    output_path = tmp_path / "evaluation.json"

    result = run_experiment(
        api_key="test-key",
        model="test-model",
        output_path=output_path,
        case_limit=1,
        client=fake_client,
        delay=0,
    )

    assert result["measurement_count"] == 2
    assert result["summary"]["basic"]["avg_total_tokens"] == 30.0
    assert result["summary"]["adaptive"]["avg_correctness_score"] is None
    assert output_path.exists()
    assert output_path.with_name("evaluation.csv").exists()
    assert output_path.with_name("evaluation-annotations.csv").exists()


def test_runner_uses_groq_chat_api_and_real_usage_metadata(tmp_path) -> None:
    fake_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Sigmoid function example."))],
        usage=SimpleNamespace(prompt_tokens=11, completion_tokens=22, total_tokens=33),
    )
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: fake_response))
    )
    result = run_experiment(
        api_key="test-key", model="groq-test", output_path=tmp_path / "groq.json",
        case_limit=1, client=fake_client, provider="groq", delay=0,
    )

    assert result["provider"] == "groq"
    measurement = result["measurements"][0]
    assert measurement["prompt_tokens"] == 11
    assert measurement["output_tokens"] == 22
    assert measurement["total_tokens"] == 33
    assert measurement["latency_seconds"] >= 0


def test_concepts_support_common_synonyms_and_missing_values() -> None:
    result = concept_coverage("The logit uses the gini impurity.", ("log-odds", "gini", "entropy"))
    assert result["matched"] == ["log-odds", "gini"]
    assert result["missing"] == ["entropy"]
    assert result["total_expected"] == 3


def test_formula_coverage_matches_latex_unicode_and_plain_text() -> None:
    result = formula_coverage("The sigmoid function is σ(z)=1/(1+e^-z).", "logistic_regression")
    assert result["percent"] == 100.0
    assert result["found"][0]["snippet"]


def test_partial_human_reviews_and_pricing_are_safe() -> None:
    review = aggregate_human_reviews([{"technical_correctness_1_to_5": "5"}, {"technical_correctness_1_to_5": ""}])
    assert review["reviewed_count"] == 1
    assert review["normalized_technical_correctness_percent"] == 100.0
    assert estimated_api_cost(None, 4, {})["total_estimated_api_cost"] is None
    assert estimated_api_cost(1_000_000, 1_000_000, {"input_price_per_1m": 1, "output_price_per_1m": 2})["total_estimated_api_cost"] == 3


def test_jaccard_and_consistency_are_zero_guarded() -> None:
    assert jaccard_similarity([], []) == 1.0
    assert consistency_score([["sigmoid"], ["sigmoid", "regularization"]])["average_consistency"] == 0.5
