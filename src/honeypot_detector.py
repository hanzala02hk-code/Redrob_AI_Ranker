"""
honeypot_detector.py — Rule-based detection of impossible/fabricated profiles.

Returns True if a candidate profile looks fake or stuffed, False otherwise.
Candidates flagged as honeypots should receive a score of 0.0 across the board.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from .config import (
    HONEYPOT_CAREER_DURATION_TOLERANCE,
    HONEYPOT_MAX_EXPERT_ZERO_DURATION,
    HONEYPOT_MAX_EXPERT_ZERO_ENDORSEMENT,
    HONEYPOT_MAX_SKILL_DURATION_RATIO,
    HONEYPOT_MIN_ASSESSMENT_FOR_EXPERT,
)
from .data_loader import safe_get, safe_get_list, safe_float, safe_int


def detect_honeypot(candidate: Dict[str, Any]) -> bool:
    """
    Detect impossible / fabricated candidate profiles.

    A candidate is flagged as a honeypot if ANY of the following are true:
    1. Expert proficiency with 0 duration_months (too many)
    2. Many expert skills with 0 endorsements each
    3. Career duration exceeds years_of_experience by >50%
    4. Impossible date ranges (end_date before start_date)
    5. Total skill duration impossibly high relative to career length
    6. Assessment scores contradict proficiency (expert with score <20)

    Args:
        candidate: Full candidate dict.

    Returns:
        True if candidate is likely a honeypot/fake, False otherwise.
    """
    flags = 0

    # --- Rule 1: Expert proficiency with 0 duration_months ---
    if _check_expert_zero_duration(candidate):
        flags += 1

    # --- Rule 2: Many expert skills with 0 endorsements ---
    if _check_expert_zero_endorsements(candidate):
        flags += 1

    # --- Rule 3: Career duration vs years_of_experience mismatch ---
    if _check_career_experience_mismatch(candidate):
        flags += 1

    # --- Rule 4: Impossible date ranges ---
    if _check_impossible_dates(candidate):
        flags += 1

    # --- Rule 5: Total skill duration impossibly high ---
    if _check_impossible_skill_duration(candidate):
        flags += 1

    # --- Rule 6: Assessment vs proficiency contradiction ---
    if _check_assessment_contradiction(candidate):
        flags += 1

    # Flag as honeypot if 2+ rules triggered (single rule could be data noise)
    return flags >= 2


def _check_expert_zero_duration(candidate: Dict[str, Any]) -> bool:
    """Rule 1: Expert proficiency with 0 duration_months."""
    skills = safe_get_list(candidate, "skills")
    count = 0
    for skill in skills:
        if not isinstance(skill, dict):
            continue
        proficiency = (skill.get("proficiency") or "").lower().strip()
        duration = skill.get("duration_months")
        if proficiency == "expert" and (duration is None or duration == 0):
            count += 1
    return count > HONEYPOT_MAX_EXPERT_ZERO_DURATION


def _check_expert_zero_endorsements(candidate: Dict[str, Any]) -> bool:
    """Rule 2: Multiple expert skills with 0 endorsements."""
    skills = safe_get_list(candidate, "skills")
    count = 0
    for skill in skills:
        if not isinstance(skill, dict):
            continue
        proficiency = (skill.get("proficiency") or "").lower().strip()
        endorsements = skill.get("endorsements")
        if proficiency == "expert" and (endorsements is None or endorsements == 0):
            count += 1
    return count > HONEYPOT_MAX_EXPERT_ZERO_ENDORSEMENT


def _check_career_experience_mismatch(candidate: Dict[str, Any]) -> bool:
    """Rule 3: Career duration exceeds years_of_experience by >50%."""
    profile = candidate.get("profile") or {}
    yoe = profile.get("years_of_experience")
    if yoe is None or yoe < 0:
        return False

    career_history = safe_get_list(candidate, "career_history")
    if not career_history:
        return False

    total_career_months = sum(
        safe_int(job.get("duration_months"))
        for job in career_history
        if isinstance(job, dict)
    )
    total_career_years = total_career_months / 12.0

    if yoe == 0:
        # If claimed 0 years but have lots of career history, suspicious
        return total_career_years > 2
    
    return total_career_years > (yoe * HONEYPOT_CAREER_DURATION_TOLERANCE)


def _check_impossible_dates(candidate: Dict[str, Any]) -> bool:
    """Rule 4: end_date before start_date in career history."""
    career_history = safe_get_list(candidate, "career_history")
    impossible_count = 0

    for job in career_history:
        if not isinstance(job, dict):
            continue

        start_date = job.get("start_date")
        end_date = job.get("end_date")

        if start_date is None or end_date is None:
            continue

        # Handle "Present" or "current" end dates
        if isinstance(end_date, str) and end_date.lower() in ("present", "current", "now", ""):
            continue

        try:
            start = _parse_date(start_date)
            end = _parse_date(end_date)
            if start and end and end < start:
                impossible_count += 1
        except (ValueError, TypeError):
            continue

    return impossible_count >= 1


def _check_impossible_skill_duration(candidate: Dict[str, Any]) -> bool:
    """Rule 5: Total skill duration_months impossibly high relative to career."""
    skills = safe_get_list(candidate, "skills")
    if not skills:
        return False

    total_skill_months = sum(
        safe_int(s.get("duration_months"))
        for s in skills
        if isinstance(s, dict)
    )

    profile = candidate.get("profile") or {}
    yoe = profile.get("years_of_experience")

    if yoe is None or yoe <= 0:
        # Fallback: compute from career history
        career_history = safe_get_list(candidate, "career_history")
        total_career_months = sum(
            safe_int(job.get("duration_months"))
            for job in career_history
            if isinstance(job, dict)
        )
        if total_career_months <= 0:
            return False
        career_months = total_career_months
    else:
        career_months = yoe * 12

    if career_months == 0:
        return total_skill_months > 60  # Arbitrary: >5 yrs of skills with 0 career

    ratio = total_skill_months / career_months
    return ratio > HONEYPOT_MAX_SKILL_DURATION_RATIO


def _check_assessment_contradiction(candidate: Dict[str, Any]) -> bool:
    """Rule 6: Assessment scores contradicting proficiency."""
    skills = safe_get_list(candidate, "skills")
    redrob = candidate.get("redrob_signals") or {}
    assessment_scores = redrob.get("skill_assessment_scores")

    if not assessment_scores or not isinstance(assessment_scores, dict):
        return False

    contradiction_count = 0
    # Build a set of skills claimed as expert
    expert_skills = set()
    for skill in skills:
        if not isinstance(skill, dict):
            continue
        proficiency = (skill.get("proficiency") or "").lower().strip()
        name = (skill.get("name") or "").lower().strip()
        if proficiency == "expert" and name:
            expert_skills.add(name)

    # Check assessment scores for those expert skills
    for skill_name, score in assessment_scores.items():
        if not isinstance(score, (int, float)):
            continue
        if score < 0:  # sentinel
            continue
        normalized_name = skill_name.lower().strip()
        if normalized_name in expert_skills and score < HONEYPOT_MIN_ASSESSMENT_FOR_EXPERT:
            contradiction_count += 1

    return contradiction_count >= 2


def _parse_date(date_value) -> Optional[datetime]:
    """
    Parse a date value that could be a string in various formats or a date object.

    Returns datetime or None on failure.
    """
    if date_value is None:
        return None

    if isinstance(date_value, datetime):
        return date_value

    if not isinstance(date_value, str):
        return None

    date_value = date_value.strip()
    if not date_value:
        return None

    # Try common formats
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y/%m/%d", "%Y/%m", "%d-%m-%Y", "%d/%m/%Y",
                "%m/%d/%Y", "%B %Y", "%b %Y", "%Y"):
        try:
            return datetime.strptime(date_value, fmt)
        except ValueError:
            continue

    return None
