"""
behavioral_scorer.py — Score candidate behavioral signals (20% weight).

Uses the 23 Redrob behavioral signals to assess engagement, responsiveness,
and overall candidate quality beyond resume data.
"""

import math
from typing import Any, Dict

from .config import (
    RECENCY_DECAY_DAYS,
    MAX_RESPONSE_TIME_HOURS,
    IDEAL_RESPONSE_TIME_HOURS,
)
from .data_loader import safe_float, safe_int


def score_behavioral(candidate: Dict[str, Any]) -> float:
    """
    Score candidate behavioral signals.

    Components (internal weights):
        - Recruiter engagement:    0.30  (response rate, response time)
        - Profile quality:         0.20  (completeness, verification, activity)
        - Professional presence:   0.20  (GitHub, connections, endorsements)
        - Interview readiness:     0.15  (completion rate, acceptance rate)
        - Platform activity:       0.15  (views, searches, saved by recruiters)

    Args:
        candidate: Full candidate dict.

    Returns:
        Float between 0.0 and 1.0.
    """
    signals = candidate.get("redrob_signals") or {}

    if not signals:
        return 0.30  # No behavioral data — low baseline

    engagement = _score_recruiter_engagement(signals)
    profile_quality = _score_profile_quality(signals)
    professional = _score_professional_presence(signals)
    interview = _score_interview_readiness(signals)
    activity = _score_platform_activity(signals)

    combined = (
        0.30 * engagement
        + 0.20 * profile_quality
        + 0.20 * professional
        + 0.15 * interview
        + 0.15 * activity
    )

    # Open-to-work bonus
    if signals.get("open_to_work_flag"):
        combined = min(1.0, combined + 0.05)

    return max(0.0, min(1.0, combined))


def _score_recruiter_engagement(signals: Dict) -> float:
    """Score recruiter response rate and response time."""
    response_rate = signals.get("recruiter_response_rate")
    response_time = signals.get("avg_response_time_hours")

    # Response rate score
    if response_rate is None or response_rate < 0:
        rate_score = 0.40  # Unknown — neutral
    elif response_rate >= 0.80:
        rate_score = 1.0
    elif response_rate >= 0.60:
        rate_score = 0.85
    elif response_rate >= 0.40:
        rate_score = 0.65
    elif response_rate >= 0.20:
        rate_score = 0.45
    elif response_rate >= 0.10:
        rate_score = 0.30
    else:
        rate_score = 0.15

    # Response time score (lower is better)
    if response_time is None or response_time < 0:
        time_score = 0.40  # Unknown
    elif response_time <= IDEAL_RESPONSE_TIME_HOURS:
        time_score = 1.0
    elif response_time <= 12:
        time_score = 0.90
    elif response_time <= 24:
        time_score = 0.80
    elif response_time <= 48:
        time_score = 0.65
    elif response_time <= MAX_RESPONSE_TIME_HOURS:
        time_score = 0.45
    elif response_time <= 120:
        time_score = 0.30
    else:
        time_score = 0.15

    return 0.65 * rate_score + 0.35 * time_score


def _score_profile_quality(signals: Dict) -> float:
    """Score profile completeness and verification status."""
    completeness = signals.get("profile_completeness_score")
    verified_email = signals.get("verified_email", False)
    verified_phone = signals.get("verified_phone", False)
    linkedin = signals.get("linkedin_connected", False)

    # Completeness score (0-100 -> 0-1)
    if completeness is None or completeness < 0:
        comp_score = 0.40
    else:
        comp_score = min(1.0, completeness / 100.0)

    # Verification score
    verification_points = 0
    if verified_email:
        verification_points += 1
    if verified_phone:
        verification_points += 1
    if linkedin:
        verification_points += 1

    verify_score = verification_points / 3.0

    return 0.60 * comp_score + 0.40 * verify_score


def _score_professional_presence(signals: Dict) -> float:
    """Score GitHub activity, connections, endorsements."""
    github_score = signals.get("github_activity_score")
    connections = signals.get("connection_count")
    endorsements = signals.get("endorsements_received")

    # GitHub activity (0-100 scale in data, -1 = no account)
    if github_score is None or github_score < 0:
        gh_score = 0.20  # No GitHub — slight penalty for AI engineer
    elif github_score >= 70:
        gh_score = 1.0
    elif github_score >= 50:
        gh_score = 0.80
    elif github_score >= 30:
        gh_score = 0.60
    elif github_score >= 10:
        gh_score = 0.45
    elif github_score > 0:
        gh_score = 0.30
    else:
        gh_score = 0.20

    # Connections (network size)
    if connections is None or connections < 0:
        conn_score = 0.30
    elif connections >= 500:
        conn_score = 1.0
    elif connections >= 300:
        conn_score = 0.80
    elif connections >= 150:
        conn_score = 0.60
    elif connections >= 50:
        conn_score = 0.40
    else:
        conn_score = 0.25

    # Endorsements received
    if endorsements is None or endorsements < 0:
        endorse_score = 0.30
    elif endorsements >= 50:
        endorse_score = 1.0
    elif endorsements >= 25:
        endorse_score = 0.75
    elif endorsements >= 10:
        endorse_score = 0.50
    elif endorsements > 0:
        endorse_score = 0.35
    else:
        endorse_score = 0.15

    return 0.45 * gh_score + 0.30 * conn_score + 0.25 * endorse_score


def _score_interview_readiness(signals: Dict) -> float:
    """Score interview completion rate and offer acceptance rate."""
    interview_rate = signals.get("interview_completion_rate")
    offer_rate = signals.get("offer_acceptance_rate")

    # Interview completion rate
    if interview_rate is None or interview_rate < 0:
        interview_score = 0.50  # Unknown
    elif interview_rate >= 0.90:
        interview_score = 1.0
    elif interview_rate >= 0.70:
        interview_score = 0.80
    elif interview_rate >= 0.50:
        interview_score = 0.60
    elif interview_rate >= 0.30:
        interview_score = 0.40
    else:
        interview_score = 0.20

    # Offer acceptance rate
    if offer_rate is None or offer_rate < 0:
        offer_score = 0.50  # Unknown
    elif offer_rate >= 0.80:
        offer_score = 1.0
    elif offer_rate >= 0.60:
        offer_score = 0.80
    elif offer_rate >= 0.40:
        offer_score = 0.60
    elif offer_rate >= 0.20:
        offer_score = 0.40
    else:
        offer_score = 0.20

    return 0.55 * interview_score + 0.45 * offer_score


def _score_platform_activity(signals: Dict) -> float:
    """Score platform engagement signals."""
    views = signals.get("profile_views_received_30d")
    apps = signals.get("applications_submitted_30d")
    searches = signals.get("search_appearance_30d")
    saved = signals.get("saved_by_recruiters_30d")

    # Profile views (indicates market interest)
    if views is None or views < 0:
        view_score = 0.30
    elif views >= 30:
        view_score = 1.0
    elif views >= 15:
        view_score = 0.75
    elif views >= 5:
        view_score = 0.50
    elif views > 0:
        view_score = 0.35
    else:
        view_score = 0.15

    # Applications (moderate activity is good; too many may signal desperation)
    if apps is None or apps < 0:
        app_score = 0.30
    elif 1 <= apps <= 5:
        app_score = 0.80  # Selective applicant
    elif apps <= 10:
        app_score = 0.60
    elif apps <= 20:
        app_score = 0.40  # Spraying
    else:
        app_score = 0.25

    # Search appearances (demand signal)
    if searches is None or searches < 0:
        search_score = 0.30
    elif searches >= 200:
        search_score = 1.0
    elif searches >= 100:
        search_score = 0.75
    elif searches >= 50:
        search_score = 0.50
    elif searches > 0:
        search_score = 0.35
    else:
        search_score = 0.15

    # Saved by recruiters (strong interest signal)
    if saved is None or saved < 0:
        saved_score = 0.30
    elif saved >= 10:
        saved_score = 1.0
    elif saved >= 5:
        saved_score = 0.75
    elif saved >= 2:
        saved_score = 0.50
    elif saved > 0:
        saved_score = 0.35
    else:
        saved_score = 0.15

    return 0.25 * view_score + 0.20 * app_score + 0.30 * search_score + 0.25 * saved_score
