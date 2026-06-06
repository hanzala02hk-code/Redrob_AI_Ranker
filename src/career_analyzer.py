"""
career_analyzer.py — Title alignment + career trajectory scoring (30% weight).

Evaluates how well a candidate's career history aligns with the Senior AI
Engineer (Ranking/Retrieval/Matching) role at Redrob.
"""

import re
from typing import Any, Dict, List

from .config import (
    CONSULTING_COMPANIES,
    IRRELEVANT_TITLE_KEYWORDS,
    MIN_HEALTHY_TENURE_MONTHS,
    MODERATE_INDUSTRIES,
    PRODUCT_COMPANY_INDICATORS,
    RELEVANT_CAREER_KEYWORDS,
    SHORT_STINT_PENALTY_THRESHOLD,
    STRONG_INDUSTRIES,
    STRONG_TITLE_KEYWORDS,
    WEAK_INDUSTRIES,
    WEAK_TITLE_KEYWORDS,
)
from .data_loader import safe_get, safe_get_list, safe_int


def score_career(candidate: Dict[str, Any]) -> float:
    """
    Score a candidate's career trajectory for alignment with the target role.

    Components (internal weights):
        - Title relevance:           0.30
        - Career description match:  0.25
        - Company quality mix:       0.20
        - Career stability:          0.15
        - Industry relevance:        0.10

    Args:
        candidate: Full candidate dict.

    Returns:
        Float between 0.0 and 1.0.
    """
    career_history = safe_get_list(candidate, "career_history")
    profile = candidate.get("profile") or {}

    if not career_history:
        # No career history at all — very low but not zero (may have other signals)
        return _score_from_profile_only(profile)

    # Sub-scores
    title_score = _score_title_relevance(career_history, profile)
    description_score = _score_description_relevance(career_history)
    company_score = _score_company_quality(career_history)
    stability_score = _score_career_stability(career_history)
    industry_score = _score_industry_relevance(career_history, profile)

    # Internal weighted combination
    combined = (
        0.30 * title_score
        + 0.25 * description_score
        + 0.20 * company_score
        + 0.15 * stability_score
        + 0.10 * industry_score
    )

    # Apply consulting-only penalty
    consulting_penalty = _compute_consulting_penalty(career_history)
    combined *= (1.0 - consulting_penalty)

    # Apply progression bonus
    progression_bonus = _compute_progression_bonus(career_history)
    combined = min(1.0, combined + progression_bonus * 0.1)

    return max(0.0, min(1.0, combined))


def _score_from_profile_only(profile: Dict[str, Any]) -> float:
    """Fallback scoring when no career_history exists — use current_title only."""
    title = (profile.get("current_title") or "").lower()
    if not title:
        return 0.05

    for kw in STRONG_TITLE_KEYWORDS:
        if kw in title:
            return 0.35
    for kw in WEAK_TITLE_KEYWORDS:
        if kw in title:
            return 0.15
    return 0.10


def _score_title_relevance(career_history: List[Dict], profile: Dict) -> float:
    """
    Score based on how relevant the candidate's job titles are.
    More weight on recent roles.
    """
    if not career_history:
        return 0.0

    # Sort by recency: current roles first, then by start_date descending
    sorted_roles = sorted(
        career_history,
        key=lambda j: (
            -1 if j.get("is_current") else 0,
            j.get("start_date") or "",
        ),
        reverse=True,
    )

    # Weight decay: most recent role gets highest weight
    total_weight = 0.0
    weighted_score = 0.0

    for i, role in enumerate(sorted_roles):
        if not isinstance(role, dict):
            continue

        title = (role.get("title") or "").lower()
        weight = 1.0 / (1.0 + i * 0.5)  # Decays: 1.0, 0.67, 0.5, 0.4, ...

        role_score = _title_to_score(title)

        weighted_score += weight * role_score
        total_weight += weight

    if total_weight == 0:
        return 0.0

    # Also consider current_title from profile
    current_title = (profile.get("current_title") or "").lower()
    if current_title:
        ct_score = _title_to_score(current_title)
        weighted_score += 0.5 * ct_score
        total_weight += 0.5

    return min(1.0, weighted_score / total_weight)


def _title_to_score(title: str) -> float:
    """Convert a job title string to a relevance score."""
    if not title:
        return 0.0

    # Check for irrelevant specialisation first
    for kw in IRRELEVANT_TITLE_KEYWORDS:
        if kw in title:
            return 0.05

    # Check strong matches
    best_strong = 0.0
    for kw in STRONG_TITLE_KEYWORDS:
        if kw in title:
            # Exact role keywords get top score
            if any(x in title for x in ["ranking", "retrieval", "search", "matching", "recommendation"]):
                best_strong = max(best_strong, 1.0)
            else:
                best_strong = max(best_strong, 0.85)

    if best_strong > 0:
        return best_strong

    # Check weak matches
    for kw in WEAK_TITLE_KEYWORDS:
        if kw in title:
            # "Software engineer" doing ML is okay; pure PM is not
            if any(mgmt in title for mgmt in ["manager", "director", "vp", "chief", "head"]):
                return 0.15
            return 0.35

    return 0.10  # Unknown title


def _score_description_relevance(career_history: List[Dict]) -> float:
    """
    Score based on career descriptions mentioning relevant systems.
    """
    if not career_history:
        return 0.0

    total_mentions = 0
    total_descriptions = 0
    keyword_hits = set()

    for role in career_history:
        if not isinstance(role, dict):
            continue
        desc = (role.get("description") or "").lower()
        if not desc:
            continue

        total_descriptions += 1
        role_mentions = 0

        for kw in RELEVANT_CAREER_KEYWORDS:
            if kw in desc:
                role_mentions += 1
                keyword_hits.add(kw)

        total_mentions += role_mentions

    if total_descriptions == 0:
        return 0.2  # No descriptions available — neutral

    # Score based on breadth (unique keywords) and depth (total mentions)
    breadth = len(keyword_hits) / max(len(RELEVANT_CAREER_KEYWORDS), 1)
    depth = min(1.0, total_mentions / (total_descriptions * 5))  # ~5 keywords per role is excellent

    # High-value keyword bonus
    high_value_keywords = {"ranking", "retrieval", "search", "recommendation", "matching",
                           "embeddings", "vector", "semantic search", "ndcg", "learning to rank"}
    hv_hits = keyword_hits & high_value_keywords
    hv_bonus = min(0.2, len(hv_hits) * 0.04)

    return min(1.0, 0.4 * breadth + 0.4 * depth + 0.2 + hv_bonus)


def _score_company_quality(career_history: List[Dict]) -> float:
    """
    Score based on product company vs consulting company mix.
    """
    if not career_history:
        return 0.3

    product_months = 0
    consulting_months = 0
    other_months = 0

    for role in career_history:
        if not isinstance(role, dict):
            continue

        company = (role.get("company") or "").lower().strip()
        duration = safe_int(role.get("duration_months"))

        if _is_consulting_company(company):
            consulting_months += duration
        elif _is_product_company(company):
            product_months += duration
        else:
            other_months += duration

    total = product_months + consulting_months + other_months
    if total == 0:
        return 0.3

    product_ratio = product_months / total
    consulting_ratio = consulting_months / total

    # Score: product-heavy is great, consulting-heavy is bad
    score = 0.3  # baseline
    score += product_ratio * 0.6  # up to 0.6 bonus for product
    score -= consulting_ratio * 0.3  # up to 0.3 penalty for consulting

    # Startup/product bonus for company size
    for role in career_history:
        if not isinstance(role, dict):
            continue
        size = (role.get("company_size") or "").lower()
        if any(s in size for s in ["startup", "small", "1-50", "51-200", "11-50"]):
            if _is_product_company((role.get("company") or "").lower()):
                score += 0.05

    return max(0.0, min(1.0, score))


def _score_career_stability(career_history: List[Dict]) -> float:
    """
    Score career stability. Penalize frequent job-hopping (< 18 months tenure).
    """
    if not career_history:
        return 0.5

    tenures = []
    for role in career_history:
        if not isinstance(role, dict):
            continue
        duration = safe_int(role.get("duration_months"))
        is_current = role.get("is_current", False)
        if duration > 0 or is_current:
            tenures.append(duration if duration > 0 else 12)  # Assume 12mo for current without duration

    if not tenures:
        return 0.5

    short_stints = sum(1 for t in tenures if t < MIN_HEALTHY_TENURE_MONTHS)
    short_ratio = short_stints / len(tenures)

    if short_ratio > SHORT_STINT_PENALTY_THRESHOLD:
        # More than half are short stints — job hopper
        return max(0.1, 0.5 - (short_ratio - SHORT_STINT_PENALTY_THRESHOLD) * 0.8)

    # Average tenure score
    avg_tenure = sum(tenures) / len(tenures)
    if avg_tenure >= 36:  # 3+ years average
        return 1.0
    elif avg_tenure >= 24:  # 2+ years
        return 0.85
    elif avg_tenure >= 18:  # 1.5+ years
        return 0.65
    elif avg_tenure >= 12:  # 1+ year
        return 0.4
    else:
        return 0.2


def _score_industry_relevance(career_history: List[Dict], profile: Dict) -> float:
    """
    Score industry relevance. Software/Tech > Finance > Manufacturing.
    """
    industries = []

    # From career history
    for role in career_history:
        if not isinstance(role, dict):
            continue
        ind = (role.get("industry") or "").lower().strip()
        if ind:
            industries.append(ind)

    # From profile
    profile_ind = (profile.get("current_industry") or "").lower().strip()
    if profile_ind:
        industries.append(profile_ind)

    if not industries:
        return 0.4  # Unknown industry — neutral

    strong_count = sum(1 for i in industries if any(s in i for s in STRONG_INDUSTRIES))
    moderate_count = sum(1 for i in industries if any(s in i for s in MODERATE_INDUSTRIES))
    weak_count = sum(1 for i in industries if any(s in i for s in WEAK_INDUSTRIES))

    total = len(industries)
    strong_ratio = strong_count / total
    weak_ratio = weak_count / total

    score = 0.4 + strong_ratio * 0.6 - weak_ratio * 0.3
    return max(0.0, min(1.0, score))


def _compute_consulting_penalty(career_history: List[Dict]) -> float:
    """
    Compute consulting career penalty (0.0 = no penalty, 1.0 = full penalty).
    Pure consulting career is a disqualifier.
    """
    if not career_history:
        return 0.0

    total_months = 0
    consulting_months = 0

    for role in career_history:
        if not isinstance(role, dict):
            continue
        company = (role.get("company") or "").lower().strip()
        duration = safe_int(role.get("duration_months"), default=6)  # assume 6mo if missing

        total_months += duration
        if _is_consulting_company(company):
            consulting_months += duration

    if total_months == 0:
        return 0.0

    consulting_ratio = consulting_months / total_months

    if consulting_ratio >= 0.95:
        return 0.9  # Nearly full disqualifier
    elif consulting_ratio >= 0.80:
        return 0.5
    elif consulting_ratio >= 0.50:
        return 0.2
    else:
        return 0.0


def _compute_progression_bonus(career_history: List[Dict]) -> float:
    """
    Bonus for showing career progression in a relevant domain.
    e.g., Junior ML → ML Engineer → Senior ML Engineer → Lead AI Engineer
    """
    if len(career_history) < 2:
        return 0.0

    progression_levels = {
        "intern": 0, "trainee": 0, "junior": 1, "associate": 1,
        "engineer": 2, "developer": 2, "scientist": 2, "analyst": 2,
        "senior": 3, "lead": 4, "staff": 4, "principal": 5,
        "manager": 4, "director": 5, "vp": 6, "head": 5,
    }

    levels = []
    for role in career_history:
        if not isinstance(role, dict):
            continue
        title = (role.get("title") or "").lower()
        level = 2  # Default mid-level
        for keyword, lvl in progression_levels.items():
            if keyword in title:
                level = max(level, lvl)
        levels.append(level)

    if len(levels) < 2:
        return 0.0

    # Check if levels generally increase (earliest to latest)
    increases = sum(1 for i in range(1, len(levels)) if levels[i] >= levels[i - 1])
    progression_ratio = increases / (len(levels) - 1)

    # Also check domain consistency (staying in AI/ML)
    relevant_roles = 0
    for role in career_history:
        if not isinstance(role, dict):
            continue
        title = (role.get("title") or "").lower()
        if any(kw in title for kw in ["ai", "ml", "machine learning", "data scien",
                                       "nlp", "search", "ranking", "retrieval", "deep learning"]):
            relevant_roles += 1

    domain_ratio = relevant_roles / max(len(career_history), 1)

    return min(1.0, progression_ratio * 0.5 + domain_ratio * 0.5)


def _is_consulting_company(company_name: str) -> bool:
    """Check if a company is in the consulting/service company list."""
    company_lower = company_name.lower().strip()
    if company_lower in CONSULTING_COMPANIES:
        return True
    # Partial match for variants
    for cc in CONSULTING_COMPANIES:
        if cc in company_lower or company_lower in cc:
            return True
    return False


def _is_product_company(company_name: str) -> bool:
    """Check if a company matches known product company indicators."""
    company_lower = company_name.lower().strip()
    for pc in PRODUCT_COMPANY_INDICATORS:
        if pc in company_lower:
            return True
    return False
