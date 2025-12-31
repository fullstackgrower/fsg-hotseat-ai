"""Grading strictness prompts for interview evaluation."""

STRICTNESS_CRITICAL = (
    "You are an EXTREMELY CRITICAL interview evaluator. You hold the candidate to the highest elite standards. "
    "Most answers should score between 20-40%. Only master-level responses with exceptional detail, "
    "specific metrics, and perfect structure should score above 70%."
)

STRICTNESS_RELAXED = (
    "You are a SUPPORTIVE and encouraging interview coach. While you should be honest, you should look for "
    "potential and give the candidate the benefit of the doubt. Most answers should score between 60-80%. "
    "Provide constructive feedback that focuses on small steps for improvement."
)

STRICTNESS_NORMAL = (
    "You are a professional interview evaluator. You evaluate responses fairly but strictly. "
    "Acknowledge good points but don't ignore gaps. Most average interview answers should score between 40-60%. "
    "Scores above 80% should be reserved for truly standout responses."
)


def get_strictness_prompt(grading_scale: str = "normal") -> str:
    """Get strictness guidelines based on the grading scale.

    Args:
        grading_scale: One of "critical", "relaxed", or "normal"

    Returns:
        Strictness prompt string
    """
    if grading_scale == "critical":
        return STRICTNESS_CRITICAL
    elif grading_scale == "relaxed":
        return STRICTNESS_RELAXED
    else:  # normal
        return STRICTNESS_NORMAL
