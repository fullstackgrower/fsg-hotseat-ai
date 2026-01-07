"""Scoring calculations for performance reports.

Contains scoring logic extracted from ReportGenerator for better
modularity and testability.
"""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.services.jd_analyzer import JDAnalysisResult

logger = logging.getLogger(__name__)

__all__ = [
    "calculate_overall_score",
    "calculate_jd_match_score",
    "aggregate_scores_by_phase",
    "calculate_benchmark_comparison",
    "SCORE_WEIGHTS",
]

# Score weights for overall calculation
SCORE_WEIGHTS = {
    "clarity": 0.25,
    "technical_accuracy": 0.35,
    "confidence": 0.20,
    "relevance": 0.20,
}


def calculate_overall_score(scores: dict[str, int]) -> int:
    """Calculate weighted overall score.

    Args:
        scores: Dictionary of score category -> value (0-100)

    Returns:
        Weighted overall score (0-100)
    """
    total = 0
    weight_sum = 0

    for key, weight in SCORE_WEIGHTS.items():
        if key in scores:
            total += scores[key] * weight
            weight_sum += weight

    if weight_sum == 0:
        return 0

    return round(total / weight_sum)


def calculate_jd_match_score(
    skills_demonstrated: list[str],
    jd_analysis: "JDAnalysisResult",
) -> int:
    """Calculate how well responses aligned with JD requirements.

    Args:
        skills_demonstrated: List of skills mentioned in responses
        jd_analysis: Analyzed job description

    Returns:
        Match score (0-100)
    """
    required = {s.lower() for s in jd_analysis.required_skills()}
    demonstrated = {s.lower() for s in skills_demonstrated}

    if not required:
        return 70  # Default if no requirements

    matched = required & demonstrated
    match_ratio = len(matched) / len(required) if required else 0

    # Scale to 0-100
    return min(100, round(match_ratio * 100))


def detect_question_phase(
    question_number: int, total_questions: int, question: str
) -> str:
    """Detect the phase of an interview question.

    Args:
        question_number: 1-indexed question number
        total_questions: Total number of questions
        question: The question text

    Returns:
        Phase string: "introduction", "qa", "candidate_questions", or "closing"
    """
    question_lower = question.lower()

    # Introduction phase detection (first questions or greeting patterns)
    if question_number <= 1:
        return "introduction"
    if any(
        p in question_lower
        for p in [
            "tell me about yourself",
            "introduce yourself",
            "walk me through your background",
            "how are you",
        ]
    ):
        return "introduction"

    # Closing phase detection (last questions or closing patterns)
    if question_number >= total_questions:
        return "closing"
    if any(
        p in question_lower
        for p in [
            "any questions for me",
            "questions for us",
            "anything else",
            "before we wrap up",
        ]
    ):
        return "candidate_questions"

    # Main Q&A phase
    return "qa"


def aggregate_scores_by_phase(
    qa_details: list[dict],
    total_questions: int,
) -> dict:
    """Aggregate Q&A details into phase-based scores.

    Args:
        qa_details: List of Q&A detail dictionaries with scores and feedback
        total_questions: Total number of questions in the interview

    Returns:
        Dictionary with phase -> {score, feedback, qa_count}
    """
    phases = {
        "introduction": {"scores": [], "feedback": [], "qa_count": 0},
        "qa": {"scores": [], "feedback": [], "qa_count": 0},
        "candidate_questions": {"scores": [], "feedback": [], "qa_count": 0},
        "closing": {"scores": [], "feedback": [], "qa_count": 0},
    }

    for qa in qa_details:
        if qa.get("skipped"):
            continue

        q_num = qa.get("question_number", 1)
        question = qa.get("question", "")

        # Use stored phase if available, otherwise detect
        raw_phase = qa.get("phase")
        if raw_phase:
            # Normalize engine states to report phases
            if raw_phase in ["greeting", "interviewer_intro", "introduction"]:
                phase = "introduction"
            elif raw_phase in ["candidate_questions"]:
                phase = "candidate_questions"
            elif raw_phase in ["closing"]:
                phase = "closing"
            else:
                phase = "qa"
        else:
            phase = detect_question_phase(q_num, total_questions, question)

        scores = qa.get("scores", {})
        if scores and scores.get("overall"):
            phases[phase]["scores"].append(scores["overall"])
            phases[phase]["qa_count"] += 1
            if qa.get("feedback"):
                phases[phase]["feedback"].append(qa["feedback"][:100])

    # Calculate averages
    result = {}
    for phase, data in phases.items():
        if data["scores"]:
            result[phase] = {
                "score": round(sum(data["scores"]) / len(data["scores"])),
                "feedback": data["feedback"][:3],  # Top 3 feedback items
                "qa_count": data["qa_count"],
            }

    return result


def calculate_benchmark_comparison(
    overall_score: int,
    benchmark_data: dict,
) -> str:
    """Determine how candidate compares to benchmarks.

    Args:
        overall_score: Candidate's overall score
        benchmark_data: Benchmark data with averages

    Returns:
        "above", "at", or "below" average
    """
    benchmarks = benchmark_data.get("benchmarks", {})
    overall_bench = benchmarks.get("overall", {})
    avg = overall_bench.get("average", 70)

    if overall_score >= avg + 10:
        return "above"
    elif overall_score >= avg - 5:
        return "at"
    else:
        return "below"
