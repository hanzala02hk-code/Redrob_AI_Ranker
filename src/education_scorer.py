"""
education_scorer.py — Score candidate education relevance (5% weight).

Evaluates:
  - Field of study relevance (CS/IT/AI/ML/Math > EE/ECE > others)
  - Institution tier
  - Degree level (PhD > MTech/MS > BTech/BE > others)
  - Relevant certifications
"""

from typing import Any, Dict, List

from .config import (
    RELEVANT_EDUCATION_FIELDS,
    RELEVANT_CERTIFICATIONS,
    TIER_SCORES,
)
from .data_loader import safe_get_list


def score_education(candidate: Dict[str, Any]) -> float:
    """
    Score a candidate's education background for JD relevance.

    Components (internal weights):
        - Field of study relevance: 0.35
        - Institution tier:         0.25
        - Degree level:             0.25
        - Certifications:           0.15

    Args:
        candidate: Full candidate dict.

    Returns:
        Float between 0.0 and 1.0.
    """
    education = safe_get_list(candidate, "education")
    certifications = safe_get_list(candidate, "certifications")

    if not education and not certifications:
        return 0.20  # No education info — low baseline

    field_score = _score_field_of_study(education)
    tier_score = _score_institution_tier(education)
    degree_score = _score_degree_level(education)
    cert_score = _score_certifications(certifications)

    combined = (
        0.35 * field_score
        + 0.25 * tier_score
        + 0.25 * degree_score
        + 0.15 * cert_score
    )

    return max(0.0, min(1.0, combined))


def _score_field_of_study(education: List[Dict]) -> float:
    """Score relevance of field(s) of study."""
    if not education:
        return 0.3

    best_score = 0.0

    for edu in education:
        if not isinstance(edu, dict):
            continue

        field = (edu.get("field_of_study") or "").lower().strip()
        if not field:
            continue

        # Check against relevant fields
        for relevant in RELEVANT_EDUCATION_FIELDS:
            if relevant in field or field in relevant:
                # Prioritize exact CS/AI/ML matches
                if any(top in field for top in [
                    "computer science", "artificial intelligence",
                    "machine learning", "data science", "information technology",
                    "software engineering",
                ]):
                    best_score = max(best_score, 1.0)
                elif any(mid in field for mid in [
                    "mathematics", "statistics", "electrical",
                    "electronics", "physics",
                ]):
                    best_score = max(best_score, 0.70)
                else:
                    best_score = max(best_score, 0.50)
                break

        # Generic engineering gets some credit
        if "engineering" in field and best_score < 0.3:
            best_score = max(best_score, 0.30)

    return best_score if best_score > 0 else 0.15


def _score_institution_tier(education: List[Dict]) -> float:
    """Score institution tier (best tier across all education entries)."""
    if not education:
        return 0.3

    best_score = 0.0

    for edu in education:
        if not isinstance(edu, dict):
            continue

        tier = (edu.get("tier") or "unknown").lower().strip()
        tier_val = TIER_SCORES.get(tier, TIER_SCORES.get("unknown", 0.20))
        best_score = max(best_score, tier_val)

    return best_score


def _score_degree_level(education: List[Dict]) -> float:
    """Score highest degree level achieved."""
    if not education:
        return 0.3

    degree_scores = {
        "ph.d": 1.0, "phd": 1.0, "doctorate": 1.0,
        "m.tech": 0.90, "mtech": 0.90, "m.s": 0.85, "ms": 0.85,
        "m.e.": 0.85, "me": 0.85, "m.sc": 0.80, "msc": 0.80,
        "mba": 0.65,
        "b.tech": 0.70, "btech": 0.70, "b.e.": 0.70, "be": 0.70,
        "b.sc": 0.55, "bsc": 0.55, "b.s": 0.55, "bs": 0.55,
        "bca": 0.50, "mca": 0.75,
        "diploma": 0.30,
    }

    best_score = 0.0

    for edu in education:
        if not isinstance(edu, dict):
            continue

        degree = (edu.get("degree") or "").lower().strip().rstrip(".")
        # Clean up common patterns
        degree_clean = degree.replace(".", "").replace(" ", "")

        # Try exact match first
        if degree in degree_scores:
            best_score = max(best_score, degree_scores[degree])
            continue

        if degree_clean in degree_scores:
            best_score = max(best_score, degree_scores[degree_clean])
            continue

        # Partial match
        for key, val in degree_scores.items():
            if key in degree or degree in key:
                best_score = max(best_score, val)
                break

    return best_score if best_score > 0 else 0.30


def _score_certifications(certifications: List[Dict]) -> float:
    """Score relevant certifications."""
    if not certifications:
        return 0.3  # No certs — neutral

    relevant_count = 0
    total_count = len(certifications)

    for cert in certifications:
        if not isinstance(cert, dict):
            continue

        name = (cert.get("name") or "").lower().strip()
        issuer = (cert.get("issuer") or "").lower().strip()

        # Check against known relevant certs
        for rc in RELEVANT_CERTIFICATIONS:
            if rc in name or rc in issuer:
                relevant_count += 1
                break

        # General ML/AI certification keywords
        ml_keywords = ["machine learning", "deep learning", "ai", "nlp",
                       "data science", "tensorflow", "pytorch", "ml"]
        if any(kw in name for kw in ml_keywords):
            relevant_count += 1

    if relevant_count == 0:
        return 0.3  # Has certs but not relevant

    # Score: 1 relevant cert is good, 2+ is great
    return min(1.0, 0.5 + relevant_count * 0.25)
