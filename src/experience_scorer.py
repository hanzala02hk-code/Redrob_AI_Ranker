"""
experience_scorer.py — Score candidate experience fit (15% weight).

Evaluates:
  - Years of experience vs ideal band (5-9 years, sweet spot 6-8)
  - Applied ML/AI experience within total experience
  - Recency of relevant experience
"""

from typing import Any, Dict, List

from .config import (
    IDEAL_EXPERIENCE_MIN,
    IDEAL_EXPERIENCE_MAX,
    PEAK_EXPERIENCE_MIN,
    PEAK_EXPERIENCE_MAX,
    STRONG_TITLE_KEYWORDS,
)
from .data_loader import safe_get, safe_get_list, safe_float, safe_int


def score_experience(candidate: Dict[str, Any]) -> float:
    """
    Score how well a candidate's experience fits the JD requirements.

    Components (internal weights):
        - Experience band fit:      0.40
        - ML/AI experience ratio:   0.35
        - Recency of ML work:       0.25

    Args:
        candidate: Full candidate dict.

    Returns:
        Float between 0.0 and 1.0.
    """
    profile = candidate.get("profile") or {}
    career_history = safe_get_list(candidate, "career_history")

    yoe = profile.get("years_of_experience")
    if yoe is None:
        # Try to estimate from career history
        yoe = _estimate_yoe(career_history)

    band_score = _score_experience_band(yoe)
    ml_ratio = _score_ml_experience_ratio(career_history, yoe)
    recency = _score_recency(career_history)

    combined = (
        0.40 * band_score
        + 0.35 * ml_ratio
        + 0.25 * recency
    )

    return max(0.0, min(1.0, combined))


def _estimate_yoe(career_history: List[Dict]) -> float:
    """Estimate years of experience from career history."""
    if not career_history:
        return 0.0

    total_months = sum(
        safe_int(job.get("duration_months"))
        for job in career_history
        if isinstance(job, dict)
    )
    return total_months / 12.0


def _score_experience_band(yoe: float) -> float:
    """
    Score experience years against the ideal band.

    Peak: 6-8 years → 1.0
    Ideal: 5-9 years → 0.85+
    Acceptable: 4-10 → 0.5+
    Outside: tapered penalty
    """
    if yoe is None or yoe < 0:
        return 0.1

    # Peak band (6-8 years)
    if PEAK_EXPERIENCE_MIN <= yoe <= PEAK_EXPERIENCE_MAX:
        return 1.0

    # Ideal band (5-9 years)
    if IDEAL_EXPERIENCE_MIN <= yoe <= IDEAL_EXPERIENCE_MAX:
        return 0.90

    # Under-experienced
    if yoe < IDEAL_EXPERIENCE_MIN:
        if yoe >= 4:
            return 0.70
        elif yoe >= 3:
            return 0.45
        elif yoe >= 2:
            return 0.25
        elif yoe >= 1:
            return 0.15
        else:
            return 0.05

    # Over-experienced
    if yoe > IDEAL_EXPERIENCE_MAX:
        if yoe <= 10:
            return 0.80
        elif yoe <= 12:
            return 0.60
        elif yoe <= 15:
            return 0.40
        else:
            return 0.25


def _score_ml_experience_ratio(career_history: List[Dict], total_yoe: float) -> float:
    """
    Score the ratio of ML/AI experience within total experience.

    JD wants: 4-5 years in applied ML/AI at product companies out of 6-8 total.
    """
    if not career_history:
        return 0.1

    ml_months = 0
    total_months = 0

    ml_title_indicators = {
        "ml", "machine learning", "ai", "artificial intelligence",
        "data scien", "deep learning", "nlp", "natural language",
        "search", "ranking", "retrieval", "recommendation",
        "research scien", "applied scien",
    }

    for job in career_history:
        if not isinstance(job, dict):
            continue

        duration = safe_int(job.get("duration_months"))
        total_months += duration

        title = (job.get("title") or "").lower()
        desc = (job.get("description") or "").lower()

        # Check if this role is ML/AI relevant
        is_ml_role = False

        # Title match
        for kw in ml_title_indicators:
            if kw in title:
                is_ml_role = True
                break

        # Description match (backup)
        if not is_ml_role:
            ml_desc_keywords = [
                "machine learning", "deep learning", "neural",
                "embedding", "vector", "nlp", "ranking",
                "model training", "ml pipeline", "feature engineering",
                "transformers", "pytorch", "tensorflow",
            ]
            ml_desc_count = sum(1 for kw in ml_desc_keywords if kw in desc)
            if ml_desc_count >= 3:
                is_ml_role = True

        if is_ml_role:
            ml_months += duration

    if total_months == 0:
        return 0.1

    ml_years = ml_months / 12.0
    ml_ratio = ml_months / total_months

    # Score based on absolute ML years
    if ml_years >= 5:
        years_score = 1.0
    elif ml_years >= 4:
        years_score = 0.90
    elif ml_years >= 3:
        years_score = 0.75
    elif ml_years >= 2:
        years_score = 0.55
    elif ml_years >= 1:
        years_score = 0.35
    else:
        years_score = 0.10

    # Ratio bonus: higher ratio of ML work is better
    ratio_score = min(1.0, ml_ratio * 1.2)

    return 0.6 * years_score + 0.4 * ratio_score


def _score_recency(career_history: List[Dict]) -> float:
    """
    Score recency of ML/AI experience. Current ML role is best.
    """
    if not career_history:
        return 0.1

    ml_keywords = {
        "ml", "machine learning", "ai", "artificial intelligence",
        "data scien", "deep learning", "nlp", "search",
        "ranking", "retrieval", "recommendation",
    }

    # Check current role first
    for job in career_history:
        if not isinstance(job, dict):
            continue
        if job.get("is_current"):
            title = (job.get("title") or "").lower()
            desc = (job.get("description") or "").lower()
            for kw in ml_keywords:
                if kw in title:
                    return 1.0
            # Check description
            ml_desc_count = sum(1 for kw in ml_keywords if kw in desc)
            if ml_desc_count >= 2:
                return 0.85

    # Check most recent non-current role
    sorted_jobs = sorted(
        [j for j in career_history if isinstance(j, dict) and not j.get("is_current")],
        key=lambda j: j.get("end_date") or "",
        reverse=True,
    )

    for i, job in enumerate(sorted_jobs):
        title = (job.get("title") or "").lower()
        for kw in ml_keywords:
            if kw in title:
                # Decay by position (recency)
                return max(0.3, 0.8 - i * 0.15)

    return 0.15  # No ML role found
