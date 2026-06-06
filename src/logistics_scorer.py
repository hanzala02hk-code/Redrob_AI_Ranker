"""
logistics_scorer.py — Score logistics compatibility (5% weight).

Evaluates:
  - Location (Noida/Pune preferred, India preferred, international acceptable)
  - Notice period (sub-30 days ideal)
  - Work mode preference (onsite > hybrid > remote)
  - Salary expectations (plausibility)
  - Willingness to relocate
"""

from typing import Any, Dict

from .config import (
    PREFERRED_CITIES,
    GOOD_CITIES,
    INDIA_CITIES,
    INDIA_COUNTRY_VARIANTS,
    NOTICE_PERIOD_BANDS,
    NOTICE_PERIOD_DEFAULT_SCORE,
    WORK_MODE_SCORES,
    SALARY_MIN_PLAUSIBLE,
    SALARY_MAX_PLAUSIBLE,
    SALARY_IDEAL_MIN,
    SALARY_IDEAL_MAX,
)
from .data_loader import safe_float


def score_logistics(candidate: Dict[str, Any]) -> float:
    """
    Score logistical compatibility with the role.

    Components (internal weights):
        - Location match:        0.35
        - Notice period:         0.30
        - Work mode:             0.15
        - Salary fit:            0.10
        - Relocation:            0.10

    Args:
        candidate: Full candidate dict.

    Returns:
        Float between 0.0 and 1.0.
    """
    profile = candidate.get("profile") or {}
    signals = candidate.get("redrob_signals") or {}

    location_score = _score_location(profile, signals)
    notice_score = _score_notice_period(signals)
    work_mode_score = _score_work_mode(signals)
    salary_score = _score_salary(signals, profile)
    relocation_score = _score_relocation(signals, profile)

    combined = (
        0.35 * location_score
        + 0.30 * notice_score
        + 0.15 * work_mode_score
        + 0.10 * salary_score
        + 0.10 * relocation_score
    )

    return max(0.0, min(1.0, combined))


def _score_location(profile: Dict, signals: Dict) -> float:
    """Score location match against JD preferences."""
    location = (profile.get("location") or "").lower().strip()
    country = (profile.get("country") or "").lower().strip()
    willing_to_relocate = signals.get("willing_to_relocate", False)

    # Check preferred cities (Noida/Pune/Delhi NCR)
    for city in PREFERRED_CITIES:
        if city in location:
            return 1.0

    # Check good cities (Bangalore, Hyderabad, Mumbai, Chennai)
    for city in GOOD_CITIES:
        if city in location:
            return 0.80

    # Check other Indian cities
    for city in INDIA_CITIES:
        if city in location:
            if willing_to_relocate:
                return 0.75
            return 0.60

    # Check if country is India
    if country in INDIA_COUNTRY_VARIANTS:
        if willing_to_relocate:
            return 0.70
        return 0.55

    # International candidates
    if willing_to_relocate:
        return 0.40
    return 0.25


def _score_notice_period(signals: Dict) -> float:
    """Score notice period against JD preference (sub-30 days ideal)."""
    notice_days = signals.get("notice_period_days")

    if notice_days is None or notice_days < 0:
        return 0.50  # Unknown — neutral

    for max_days, score in NOTICE_PERIOD_BANDS:
        if notice_days <= max_days:
            return score

    return NOTICE_PERIOD_DEFAULT_SCORE


def _score_work_mode(signals: Dict) -> float:
    """Score work mode preference."""
    mode = (signals.get("preferred_work_mode") or "unknown").lower().strip()
    return WORK_MODE_SCORES.get(mode, WORK_MODE_SCORES.get("unknown", 0.50))


def _score_salary(signals: Dict, profile: Dict) -> float:
    """Score salary expectations for plausibility and fit."""
    salary_range = signals.get("expected_salary_range_inr_lpa")

    if not salary_range or not isinstance(salary_range, dict):
        return 0.50  # Unknown — neutral

    min_salary = salary_range.get("min")
    max_salary = salary_range.get("max")

    if min_salary is None or max_salary is None:
        return 0.50

    try:
        min_sal = float(min_salary)
        max_sal = float(max_salary)
    except (ValueError, TypeError):
        return 0.50

    # Plausibility check
    if min_sal < 0 or max_sal < 0:
        return 0.50
    if max_sal < min_sal:
        return 0.30  # Inverted range — suspicious

    # Score based on overlap with ideal salary range
    if min_sal > SALARY_MAX_PLAUSIBLE:
        return 0.15  # Way too high
    if max_sal < SALARY_MIN_PLAUSIBLE:
        return 0.40  # Very low expectations — might be junior

    # Check overlap with ideal band
    overlap_min = max(min_sal, SALARY_IDEAL_MIN)
    overlap_max = min(max_sal, SALARY_IDEAL_MAX)

    if overlap_min <= overlap_max:
        # There is overlap
        overlap = overlap_max - overlap_min
        ideal_range = SALARY_IDEAL_MAX - SALARY_IDEAL_MIN
        return min(1.0, 0.6 + 0.4 * (overlap / ideal_range))

    # No overlap but close
    if min_sal > SALARY_IDEAL_MAX:
        distance = min_sal - SALARY_IDEAL_MAX
        return max(0.2, 0.6 - distance * 0.02)
    else:
        distance = SALARY_IDEAL_MIN - max_sal
        return max(0.3, 0.6 - distance * 0.02)


def _score_relocation(signals: Dict, profile: Dict) -> float:
    """Score willingness to relocate (relevant for non-preferred locations)."""
    willing = signals.get("willing_to_relocate", False)
    location = (profile.get("location") or "").lower()

    # If already in preferred city, relocation doesn't matter
    for city in PREFERRED_CITIES:
        if city in location:
            return 1.0

    # Not in preferred city — willing to relocate is a plus
    if willing:
        return 0.85
    return 0.40
