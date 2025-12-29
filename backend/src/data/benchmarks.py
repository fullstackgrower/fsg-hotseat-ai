"""
Industry benchmark data for interview performance comparison.

This module contains static benchmark data representing typical interview
performance scores across different roles and seniority levels. These are
used to provide context for a candidate's performance relative to industry
standards.

Benchmark Structure:
- Each metric has an "average" (50th percentile) and "top_quartile" (75th percentile)
- All scores are on a 0-100 scale
- Data is organized by role_type -> seniority_level -> metrics
"""

from typing import Optional


# Benchmark metrics: average = 50th percentile, top_quartile = 75th percentile
INDUSTRY_BENCHMARKS = {
    "software_engineer": {
        "entry": {
            "overall": {"average": 62, "top_quartile": 76},
            "clarity": {"average": 60, "top_quartile": 74},
            "technical_accuracy": {"average": 58, "top_quartile": 75},
            "confidence": {"average": 55, "top_quartile": 70},
            "relevance": {"average": 65, "top_quartile": 78},
            "communication": {"average": 58, "top_quartile": 72},
            "problem_solving": {"average": 60, "top_quartile": 76},
            "leadership": {"average": 45, "top_quartile": 60},
        },
        "mid": {
            "overall": {"average": 68, "top_quartile": 82},
            "clarity": {"average": 68, "top_quartile": 80},
            "technical_accuracy": {"average": 70, "top_quartile": 85},
            "confidence": {"average": 65, "top_quartile": 78},
            "relevance": {"average": 70, "top_quartile": 82},
            "communication": {"average": 66, "top_quartile": 78},
            "problem_solving": {"average": 70, "top_quartile": 84},
            "leadership": {"average": 55, "top_quartile": 70},
        },
        "senior": {
            "overall": {"average": 75, "top_quartile": 88},
            "clarity": {"average": 76, "top_quartile": 88},
            "technical_accuracy": {"average": 78, "top_quartile": 92},
            "confidence": {"average": 75, "top_quartile": 86},
            "relevance": {"average": 78, "top_quartile": 88},
            "communication": {"average": 74, "top_quartile": 85},
            "problem_solving": {"average": 78, "top_quartile": 90},
            "leadership": {"average": 68, "top_quartile": 82},
        },
        "lead": {
            "overall": {"average": 80, "top_quartile": 92},
            "clarity": {"average": 82, "top_quartile": 92},
            "technical_accuracy": {"average": 80, "top_quartile": 92},
            "confidence": {"average": 82, "top_quartile": 90},
            "relevance": {"average": 82, "top_quartile": 92},
            "communication": {"average": 80, "top_quartile": 90},
            "problem_solving": {"average": 82, "top_quartile": 92},
            "leadership": {"average": 78, "top_quartile": 90},
        },
    },
    "product_manager": {
        "entry": {
            "overall": {"average": 60, "top_quartile": 74},
            "clarity": {"average": 65, "top_quartile": 78},
            "technical_accuracy": {"average": 50, "top_quartile": 65},
            "confidence": {"average": 58, "top_quartile": 72},
            "relevance": {"average": 65, "top_quartile": 78},
            "communication": {"average": 68, "top_quartile": 80},
            "problem_solving": {"average": 62, "top_quartile": 76},
            "leadership": {"average": 55, "top_quartile": 70},
        },
        "mid": {
            "overall": {"average": 68, "top_quartile": 82},
            "clarity": {"average": 72, "top_quartile": 85},
            "technical_accuracy": {"average": 58, "top_quartile": 72},
            "confidence": {"average": 68, "top_quartile": 80},
            "relevance": {"average": 72, "top_quartile": 84},
            "communication": {"average": 75, "top_quartile": 86},
            "problem_solving": {"average": 70, "top_quartile": 82},
            "leadership": {"average": 65, "top_quartile": 78},
        },
        "senior": {
            "overall": {"average": 76, "top_quartile": 88},
            "clarity": {"average": 80, "top_quartile": 90},
            "technical_accuracy": {"average": 65, "top_quartile": 78},
            "confidence": {"average": 78, "top_quartile": 88},
            "relevance": {"average": 80, "top_quartile": 90},
            "communication": {"average": 82, "top_quartile": 92},
            "problem_solving": {"average": 78, "top_quartile": 88},
            "leadership": {"average": 75, "top_quartile": 86},
        },
        "lead": {
            "overall": {"average": 82, "top_quartile": 92},
            "clarity": {"average": 85, "top_quartile": 94},
            "technical_accuracy": {"average": 70, "top_quartile": 82},
            "confidence": {"average": 84, "top_quartile": 92},
            "relevance": {"average": 85, "top_quartile": 94},
            "communication": {"average": 86, "top_quartile": 94},
            "problem_solving": {"average": 82, "top_quartile": 92},
            "leadership": {"average": 82, "top_quartile": 92},
        },
    },
    "data_scientist": {
        "entry": {
            "overall": {"average": 60, "top_quartile": 74},
            "clarity": {"average": 58, "top_quartile": 72},
            "technical_accuracy": {"average": 62, "top_quartile": 78},
            "confidence": {"average": 54, "top_quartile": 68},
            "relevance": {"average": 62, "top_quartile": 76},
            "communication": {"average": 56, "top_quartile": 70},
            "problem_solving": {"average": 65, "top_quartile": 80},
            "leadership": {"average": 42, "top_quartile": 58},
        },
        "mid": {
            "overall": {"average": 68, "top_quartile": 82},
            "clarity": {"average": 66, "top_quartile": 80},
            "technical_accuracy": {"average": 72, "top_quartile": 86},
            "confidence": {"average": 64, "top_quartile": 78},
            "relevance": {"average": 70, "top_quartile": 82},
            "communication": {"average": 64, "top_quartile": 78},
            "problem_solving": {"average": 74, "top_quartile": 88},
            "leadership": {"average": 52, "top_quartile": 68},
        },
        "senior": {
            "overall": {"average": 76, "top_quartile": 88},
            "clarity": {"average": 74, "top_quartile": 86},
            "technical_accuracy": {"average": 80, "top_quartile": 92},
            "confidence": {"average": 74, "top_quartile": 86},
            "relevance": {"average": 78, "top_quartile": 88},
            "communication": {"average": 72, "top_quartile": 84},
            "problem_solving": {"average": 82, "top_quartile": 94},
            "leadership": {"average": 65, "top_quartile": 78},
        },
        "lead": {
            "overall": {"average": 82, "top_quartile": 92},
            "clarity": {"average": 80, "top_quartile": 90},
            "technical_accuracy": {"average": 82, "top_quartile": 94},
            "confidence": {"average": 80, "top_quartile": 90},
            "relevance": {"average": 82, "top_quartile": 92},
            "communication": {"average": 78, "top_quartile": 88},
            "problem_solving": {"average": 85, "top_quartile": 95},
            "leadership": {"average": 76, "top_quartile": 88},
        },
    },
    "designer": {
        "entry": {
            "overall": {"average": 58, "top_quartile": 72},
            "clarity": {"average": 62, "top_quartile": 76},
            "technical_accuracy": {"average": 55, "top_quartile": 70},
            "confidence": {"average": 56, "top_quartile": 70},
            "relevance": {"average": 60, "top_quartile": 74},
            "communication": {"average": 65, "top_quartile": 78},
            "problem_solving": {"average": 58, "top_quartile": 72},
            "leadership": {"average": 45, "top_quartile": 60},
        },
        "mid": {
            "overall": {"average": 66, "top_quartile": 80},
            "clarity": {"average": 70, "top_quartile": 82},
            "technical_accuracy": {"average": 64, "top_quartile": 78},
            "confidence": {"average": 66, "top_quartile": 78},
            "relevance": {"average": 68, "top_quartile": 80},
            "communication": {"average": 72, "top_quartile": 84},
            "problem_solving": {"average": 66, "top_quartile": 80},
            "leadership": {"average": 56, "top_quartile": 70},
        },
        "senior": {
            "overall": {"average": 74, "top_quartile": 86},
            "clarity": {"average": 78, "top_quartile": 88},
            "technical_accuracy": {"average": 72, "top_quartile": 84},
            "confidence": {"average": 76, "top_quartile": 86},
            "relevance": {"average": 76, "top_quartile": 86},
            "communication": {"average": 80, "top_quartile": 90},
            "problem_solving": {"average": 74, "top_quartile": 86},
            "leadership": {"average": 68, "top_quartile": 80},
        },
        "lead": {
            "overall": {"average": 80, "top_quartile": 90},
            "clarity": {"average": 84, "top_quartile": 92},
            "technical_accuracy": {"average": 76, "top_quartile": 88},
            "confidence": {"average": 82, "top_quartile": 90},
            "relevance": {"average": 82, "top_quartile": 90},
            "communication": {"average": 85, "top_quartile": 94},
            "problem_solving": {"average": 80, "top_quartile": 90},
            "leadership": {"average": 78, "top_quartile": 88},
        },
    },
    # Default fallback for unknown roles
    "default": {
        "entry": {
            "overall": {"average": 60, "top_quartile": 74},
            "clarity": {"average": 60, "top_quartile": 74},
            "technical_accuracy": {"average": 58, "top_quartile": 72},
            "confidence": {"average": 56, "top_quartile": 70},
            "relevance": {"average": 62, "top_quartile": 76},
            "communication": {"average": 60, "top_quartile": 74},
            "problem_solving": {"average": 60, "top_quartile": 74},
            "leadership": {"average": 48, "top_quartile": 62},
        },
        "mid": {
            "overall": {"average": 68, "top_quartile": 82},
            "clarity": {"average": 68, "top_quartile": 80},
            "technical_accuracy": {"average": 66, "top_quartile": 80},
            "confidence": {"average": 65, "top_quartile": 78},
            "relevance": {"average": 70, "top_quartile": 82},
            "communication": {"average": 68, "top_quartile": 80},
            "problem_solving": {"average": 68, "top_quartile": 82},
            "leadership": {"average": 58, "top_quartile": 72},
        },
        "senior": {
            "overall": {"average": 75, "top_quartile": 88},
            "clarity": {"average": 76, "top_quartile": 86},
            "technical_accuracy": {"average": 74, "top_quartile": 86},
            "confidence": {"average": 74, "top_quartile": 85},
            "relevance": {"average": 78, "top_quartile": 88},
            "communication": {"average": 75, "top_quartile": 86},
            "problem_solving": {"average": 76, "top_quartile": 88},
            "leadership": {"average": 68, "top_quartile": 80},
        },
        "lead": {
            "overall": {"average": 80, "top_quartile": 92},
            "clarity": {"average": 82, "top_quartile": 90},
            "technical_accuracy": {"average": 78, "top_quartile": 90},
            "confidence": {"average": 80, "top_quartile": 90},
            "relevance": {"average": 82, "top_quartile": 92},
            "communication": {"average": 80, "top_quartile": 90},
            "problem_solving": {"average": 80, "top_quartile": 92},
            "leadership": {"average": 78, "top_quartile": 88},
        },
    },
}


# Role type detection keywords
ROLE_TYPE_KEYWORDS = {
    "software_engineer": [
        "software engineer", "software developer", "backend developer",
        "frontend developer", "full stack", "fullstack", "web developer",
        "mobile developer", "ios developer", "android developer",
        "devops engineer", "sre", "platform engineer", "systems engineer",
        "embedded engineer", "firmware engineer", "game developer",
    ],
    "product_manager": [
        "product manager", "product owner", "pm", "program manager",
        "technical program manager", "tpm", "project manager",
        "product lead", "product director",
    ],
    "data_scientist": [
        "data scientist", "data analyst", "data engineer",
        "machine learning engineer", "ml engineer", "ai engineer",
        "research scientist", "applied scientist", "analytics engineer",
        "business analyst", "bi analyst",
    ],
    "designer": [
        "designer", "ux designer", "ui designer", "product designer",
        "visual designer", "graphic designer", "interaction designer",
        "design lead", "creative director", "ux researcher",
    ],
}


# Seniority detection keywords
SENIORITY_KEYWORDS = {
    "entry": ["entry", "junior", "associate", "intern", "graduate", "i", "1"],
    "mid": ["mid", "intermediate", "ii", "2", "3"],
    "senior": ["senior", "iii", "iv", "3", "4", "5", "staff", "principal"],
    "lead": ["lead", "manager", "director", "head", "chief", "vp", "executive"],
}


def categorize_role(job_title: Optional[str]) -> str:
    """
    Categorize a job title into a role type.

    Args:
        job_title: The job title to categorize

    Returns:
        Role type string (e.g., "software_engineer", "default")
    """
    if not job_title:
        return "default"

    title_lower = job_title.lower()

    for role_type, keywords in ROLE_TYPE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in title_lower:
                return role_type

    return "default"


def detect_seniority(job_title: Optional[str]) -> str:
    """
    Detect seniority level from a job title.

    Args:
        job_title: The job title to analyze

    Returns:
        Seniority level string (e.g., "mid", "senior")
    """
    if not job_title:
        return "mid"  # Default to mid-level

    title_lower = job_title.lower()

    # Check in reverse order (lead > senior > mid > entry) for precedence
    for seniority in ["lead", "senior", "mid", "entry"]:
        for keyword in SENIORITY_KEYWORDS[seniority]:
            if keyword in title_lower:
                return seniority

    return "mid"  # Default to mid-level


def get_benchmarks_for_role(
    job_title: Optional[str] = None,
    role_type: Optional[str] = None,
    seniority: Optional[str] = None,
) -> dict:
    """
    Get benchmark data for a specific role and seniority.

    Args:
        job_title: Job title to auto-detect role and seniority
        role_type: Override role type (e.g., "software_engineer")
        seniority: Override seniority level (e.g., "senior")

    Returns:
        Dictionary containing role_type, seniority, and benchmarks dict
    """
    # Auto-detect from job title if not explicitly provided
    if not role_type:
        role_type = categorize_role(job_title)
    if not seniority:
        seniority = detect_seniority(job_title)

    # Get benchmarks, falling back to default if not found
    role_benchmarks = INDUSTRY_BENCHMARKS.get(role_type, INDUSTRY_BENCHMARKS["default"])
    level_benchmarks = role_benchmarks.get(seniority, role_benchmarks.get("mid", {}))

    return {
        "role_type": role_type,
        "seniority": seniority,
        "benchmarks": level_benchmarks,
    }


def calculate_percentile(score: int, benchmark: dict) -> int:
    """
    Estimate what percentile a score falls into.

    Uses a linear interpolation between known points:
    - 0 = 0th percentile
    - average = 50th percentile
    - top_quartile = 75th percentile
    - 100 = 99th percentile

    Args:
        score: The candidate's score (0-100)
        benchmark: Dict with "average" and "top_quartile" values

    Returns:
        Estimated percentile (0-99)
    """
    avg = benchmark.get("average", 70)
    top_q = benchmark.get("top_quartile", 85)

    if score <= 0:
        return 0
    elif score < avg:
        # Linear interpolation from 0 to 50th percentile
        return int((score / avg) * 50)
    elif score < top_q:
        # Linear interpolation from 50th to 75th percentile
        return int(50 + ((score - avg) / (top_q - avg)) * 25)
    elif score < 100:
        # Linear interpolation from 75th to 99th percentile
        return int(75 + ((score - top_q) / (100 - top_q)) * 24)
    else:
        return 99
