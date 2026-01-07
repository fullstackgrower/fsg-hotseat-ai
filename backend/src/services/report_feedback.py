"""Feedback generation for performance reports.

Contains feedback generation logic extracted from ReportGenerator for better
modularity and testability.
"""

import logging
from typing import TYPE_CHECKING

from src.services.report_scoring import calculate_overall_score

if TYPE_CHECKING:
    from src.ai.llm import LLMService
    from src.services.jd_analyzer import JDAnalysisResult

logger = logging.getLogger(__name__)

__all__ = [
    "identify_strengths_and_improvements",
    "generate_recommendations",
    "generate_summary",
    "SCORE_LABELS",
    "LOW_SCORE_RECOMMENDATIONS",
]

# Score category labels for user-friendly display
SCORE_LABELS = {
    "clarity": "Clear and structured communication",
    "technical_accuracy": "Technical accuracy and depth",
    "confidence": "Confident delivery",
    "relevance": "Relevant and focused responses",
}

# Recommendations for low scores by category
LOW_SCORE_RECOMMENDATIONS = {
    "clarity": (
        "Practice structuring your responses using the STAR method "
        "(Situation, Task, Action, Result) for clearer answers."
    ),
    "technical_accuracy": (
        "Review fundamental concepts and practice explaining technical "
        "topics in simple terms."
    ),
    "confidence": (
        "Practice answering questions out loud to build confidence. "
        "Record yourself and review your responses."
    ),
    "relevance": (
        "Listen carefully to questions and take a moment to ensure "
        "your answer directly addresses what was asked."
    ),
}


def identify_strengths_and_improvements(
    feedback_items: list[dict],
    scores: dict[str, int],
    jd_analysis: "JDAnalysisResult | None" = None,
) -> tuple[list[str], list[str]]:
    """Identify key strengths and areas for improvement.

    Args:
        feedback_items: List of feedback dictionaries with score and feedback text
        scores: Dictionary of score category -> value
        jd_analysis: Optional JD analysis for alignment assessment

    Returns:
        Tuple of (strengths list, improvements list), each max 5 items
    """
    strengths = []
    improvements = []

    # Analyze scores
    for key, label in SCORE_LABELS.items():
        score = scores.get(key, 70)
        if score >= 80:
            strengths.append(label)
        elif score < 60:
            improvements.append(label)

    # Add JD alignment assessment
    if jd_analysis:
        jd_score = scores.get("jd_alignment", 70)
        if jd_score >= 80:
            strengths.append(
                f"Strong alignment with {jd_analysis.job_title or 'job'} requirements"
            )
        elif jd_score < 60:
            improvements.append(
                f"Better demonstrate skills required for {jd_analysis.job_title or 'the role'}"
            )

    # Analyze feedback patterns
    high_scoring = [f for f in feedback_items if f.get("score", 0) >= 80]
    low_scoring = [f for f in feedback_items if f.get("score", 0) < 60]

    # Add specific strengths from high-scoring responses
    for item in high_scoring[:2]:
        if item.get("feedback"):
            strengths.append(item["feedback"][:100])

    # Add specific improvements from low-scoring responses
    for item in low_scoring[:2]:
        if item.get("suggestion"):
            improvements.append(item["suggestion"][:100])

    return strengths[:5], improvements[:5]


async def generate_recommendations(
    feedback_items: list[dict],
    scores: dict[str, int],
    llm: "LLMService",
    jd_analysis: "JDAnalysisResult | None" = None,
) -> list[str]:
    """Generate actionable recommendations based on feedback.

    Args:
        feedback_items: List of feedback dictionaries
        scores: Dictionary of score category -> value
        llm: LLM service for generating additional recommendations
        jd_analysis: Optional JD analysis for skill-based recommendations

    Returns:
        List of up to 5 recommendations
    """
    recommendations = []

    # Add recommendations based on low scores
    for category, rec_text in LOW_SCORE_RECOMMENDATIONS.items():
        if scores.get(category, 100) < 70:
            recommendations.append(rec_text)

    # Add JD-specific recommendations
    if jd_analysis and scores.get("jd_alignment", 100) < 70:
        missing_skills = jd_analysis.required_skills()[:3]
        if missing_skills:
            recommendations.append(
                f"Focus on demonstrating experience with key technologies: "
                f"{', '.join(missing_skills)}. Prepare specific examples."
            )

    # Generate additional recommendations from LLM
    llm_recommendations = await llm.generate_recommendations(
        feedback_items=feedback_items,
        scores=scores,
        jd_context=(
            {
                "job_title": jd_analysis.job_title if jd_analysis else None,
                "key_skills": jd_analysis.key_technologies[:5] if jd_analysis else [],
            }
            if jd_analysis
            else None
        ),
    )

    if llm_recommendations:
        recommendations.extend(llm_recommendations[:3])

    return recommendations[:5]  # Limit to 5 recommendations


async def generate_summary(
    transcript: str,
    scores: dict[str, int],
    llm: "LLMService",
    jd_analysis: "JDAnalysisResult | None" = None,
) -> str:
    """Generate a summary of the interview performance.

    Args:
        transcript: Full interview transcript text
        scores: Dictionary of score category -> value
        llm: LLM service for generating detailed summary
        jd_analysis: Optional JD analysis for context

    Returns:
        Performance summary string
    """
    overall = calculate_overall_score(scores)

    if overall >= 85:
        performance = "excellent"
    elif overall >= 70:
        performance = "good"
    elif overall >= 55:
        performance = "satisfactory"
    else:
        performance = "needs improvement"

    base_summary = (
        f"Interview performance was {performance} with an overall score of {overall}%."
    )
    if jd_analysis and jd_analysis.job_title:
        base_summary = (
            f"For the {jd_analysis.job_title} position, {base_summary.lower()}"
        )

    # Generate summary using LLM
    try:
        jd_context = ""
        if jd_analysis:
            jd_context = f"\nPosition: {jd_analysis.job_title}\nKey skills: {', '.join(jd_analysis.key_technologies[:5])}"

        prompt = f"""Summarize this interview performance in 2-3 sentences.

Interview Transcript:
{transcript[:2000]}

Scores:
- Clarity: {scores.get('clarity', 0)}%
- Technical Accuracy: {scores.get('technical_accuracy', 0)}%
- Confidence: {scores.get('confidence', 0)}%
- Relevance: {scores.get('relevance', 0)}%
- Overall: {overall}% ({performance}){jd_context}

Write a brief, constructive summary focusing on key strengths and areas for improvement."""

        response = await llm.generate(
            prompt=prompt,
            system_prompt="You are an interview coach providing concise performance summaries.",
        )

        if response and response.text:
            return response.text.strip()
    except Exception as e:
        logger.warning(f"Failed to generate LLM summary: {e}")

    return base_summary
