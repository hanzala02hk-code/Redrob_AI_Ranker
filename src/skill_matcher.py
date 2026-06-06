"""
skill_matcher.py — Score candidate skills against JD requirements (25% weight).

Evaluates:
  - Must-have skill coverage (embeddings, vector DBs, Python, evaluation frameworks)
  - Nice-to-have skill coverage (LLM fine-tuning, L2R, HR-tech, distributed systems)
  - Skill depth (proficiency, endorsements, duration)
  - Keyword stuffing detection (many skills, no depth)
"""

from typing import Any, Dict, List

from .config import (
    MUST_HAVE_SKILLS,
    NICE_TO_HAVE_SKILLS,
    SKILL_SYNONYMS,
    KEYWORD_STUFFING_EXPERT_THRESHOLD,
    KEYWORD_STUFFING_ZERO_DURATION_THRESHOLD,
)
from .data_loader import safe_get_list, safe_float, safe_int


def score_skills(candidate: Dict[str, Any]) -> float:
    """
    Score how well a candidate's skills match the JD requirements.

    Components (internal weights):
        - Must-have coverage:     0.40
        - Skill depth/quality:    0.25
        - Nice-to-have coverage:  0.20
        - Assessment validation:  0.15

    Args:
        candidate: Full candidate dict.

    Returns:
        Float between 0.0 and 1.0.
    """
    skills = safe_get_list(candidate, "skills")
    if not skills:
        return 0.05  # No skills at all

    # Normalize all candidate skills to canonical names
    canonical_skills = _canonicalize_skills(skills)

    # Sub-scores
    must_have = _score_must_have_coverage(canonical_skills)
    depth = _score_skill_depth(skills, canonical_skills)
    nice_to_have = _score_nice_to_have_coverage(canonical_skills)
    assessment = _score_assessment_validation(candidate, skills)

    # Keyword stuffing penalty
    stuffing_penalty = _detect_keyword_stuffing(skills)

    combined = (
        0.40 * must_have
        + 0.25 * depth
        + 0.20 * nice_to_have
        + 0.15 * assessment
    )

    # Apply stuffing penalty
    combined *= (1.0 - stuffing_penalty)

    return max(0.0, min(1.0, combined))


def _canonicalize_skills(skills: List[Dict]) -> Dict[str, Dict]:
    """
    Map candidate skills to canonical names using the synonym table.

    Returns a dict: canonical_name -> best matching skill entry.
    """
    result = {}

    for skill in skills:
        if not isinstance(skill, dict):
            continue

        name = (skill.get("name") or "").strip()
        if not name:
            continue

        name_lower = name.lower()

        # Check if it's a synonym
        canonical = SKILL_SYNONYMS.get(name_lower, name_lower)

        # Keep the best version (by endorsements/proficiency)
        if canonical not in result:
            result[canonical] = skill
        else:
            existing = result[canonical]
            if (skill.get("endorsements", 0) or 0) > (existing.get("endorsements", 0) or 0):
                result[canonical] = skill

    return result


def _score_must_have_coverage(canonical_skills: Dict[str, Dict]) -> float:
    """
    Score coverage of must-have skills from the JD.

    Must-haves are grouped into categories:
    1. Embeddings/retrieval (sentence-transformers, bge, e5, embeddings)
    2. Vector databases (pinecone, weaviate, qdrant, milvus, faiss, elasticsearch)
    3. Python
    4. Evaluation (ndcg, mrr, map, a/b testing)
    5. Core ML/NLP (nlp, information retrieval, machine learning, deep learning, etc.)
    """
    categories = {
        "embeddings": {"embeddings", "sentence-transformers", "bge", "e5"},
        "vector_db": {"pinecone", "weaviate", "qdrant", "milvus", "faiss", "elasticsearch",
                      "vector database"},
        "python": {"python"},
        "evaluation": {"ndcg", "mrr", "map", "a/b testing"},
        "core_ml": {"nlp", "information retrieval", "machine learning", "deep learning",
                    "pytorch", "tensorflow", "transformers", "ranking", "search",
                    "retrieval", "matching", "recommendation systems"},
    }

    category_weights = {
        "embeddings": 0.25,
        "vector_db": 0.25,
        "python": 0.15,
        "evaluation": 0.15,
        "core_ml": 0.20,
    }

    total_score = 0.0
    skill_names = set(canonical_skills.keys())

    for category, required_skills in categories.items():
        weight = category_weights[category]
        matches = skill_names & required_skills
        if matches:
            # Score based on how many in the category are matched
            coverage = min(1.0, len(matches) / max(1, min(3, len(required_skills))))
            total_score += weight * coverage
        # No match = 0 contribution

    return min(1.0, total_score)


def _score_skill_depth(raw_skills: List[Dict], canonical_skills: Dict[str, Dict]) -> float:
    """
    Score skill depth: proficiency level, endorsements, duration.
    Higher scores for advanced/expert skills with endorsements and long duration.
    """
    if not raw_skills:
        return 0.0

    proficiency_scores = {"expert": 1.0, "advanced": 0.8, "intermediate": 0.5, "beginner": 0.2}

    # Only score JD-relevant skills
    jd_relevant = set(MUST_HAVE_SKILLS) | set(NICE_TO_HAVE_SKILLS)
    relevant_skills = {k: v for k, v in canonical_skills.items() if k in jd_relevant}

    if not relevant_skills:
        # No JD-relevant skills — check general depth
        return _score_general_depth(raw_skills)

    total_depth = 0.0
    count = 0

    for canonical, skill in relevant_skills.items():
        prof = (skill.get("proficiency") or "beginner").lower().strip()
        endorsements = safe_int(skill.get("endorsements"))
        duration = safe_int(skill.get("duration_months"))

        # Proficiency score
        prof_score = proficiency_scores.get(prof, 0.2)

        # Endorsement score (0-1): log scale
        if endorsements >= 30:
            endorse_score = 1.0
        elif endorsements >= 15:
            endorse_score = 0.8
        elif endorsements >= 5:
            endorse_score = 0.5
        elif endorsements > 0:
            endorse_score = 0.3
        else:
            endorse_score = 0.1

        # Duration score (0-1): how long they've used it
        if duration >= 36:
            duration_score = 1.0
        elif duration >= 24:
            duration_score = 0.8
        elif duration >= 12:
            duration_score = 0.6
        elif duration >= 6:
            duration_score = 0.4
        else:
            duration_score = 0.2

        # Combined depth for this skill
        skill_depth = 0.4 * prof_score + 0.3 * endorse_score + 0.3 * duration_score
        total_depth += skill_depth
        count += 1

    if count == 0:
        return 0.0

    avg_depth = total_depth / count

    # Bonus for breadth (having many relevant skills)
    breadth_bonus = min(0.2, count * 0.03)

    return min(1.0, avg_depth + breadth_bonus)


def _score_general_depth(skills: List[Dict]) -> float:
    """Fallback depth scoring when no JD-relevant skills found."""
    if not skills:
        return 0.0

    proficiency_scores = {"expert": 1.0, "advanced": 0.8, "intermediate": 0.5, "beginner": 0.2}
    total = 0.0

    for s in skills:
        if not isinstance(s, dict):
            continue
        prof = (s.get("proficiency") or "beginner").lower().strip()
        total += proficiency_scores.get(prof, 0.2)

    avg = total / max(len(skills), 1)
    return avg * 0.5  # Discount because not JD-relevant


def _score_nice_to_have_coverage(canonical_skills: Dict[str, Dict]) -> float:
    """Score coverage of nice-to-have skills."""
    nice_set = set(NICE_TO_HAVE_SKILLS)
    skill_names = set(canonical_skills.keys())
    matches = skill_names & nice_set

    if not matches:
        return 0.0

    # Coverage: having 3+ nice-to-haves is excellent
    coverage = min(1.0, len(matches) / 3.0)
    return coverage


def _score_assessment_validation(candidate: Dict[str, Any], skills: List[Dict]) -> float:
    """
    Score based on Redrob skill assessment scores validating claimed proficiency.
    Higher score when assessments exist and are consistent with proficiency.
    """
    signals = candidate.get("redrob_signals") or {}
    assessments = signals.get("skill_assessment_scores")

    if not assessments or not isinstance(assessments, dict):
        return 0.5  # No assessment data — neutral

    valid_assessments = {k: v for k, v in assessments.items()
                        if isinstance(v, (int, float)) and v >= 0}

    if not valid_assessments:
        return 0.5  # No valid scores

    # Build proficiency map from skills
    prof_map = {}
    for s in skills:
        if isinstance(s, dict):
            name = (s.get("name") or "").strip()
            if name:
                prof_map[name.lower()] = (s.get("proficiency") or "").lower()

    consistent = 0
    total = 0

    for skill_name, score in valid_assessments.items():
        total += 1
        prof = prof_map.get(skill_name.lower(), "unknown")

        # Check consistency
        if prof in ("expert", "advanced") and score >= 50:
            consistent += 1
        elif prof == "intermediate" and score >= 30:
            consistent += 1
        elif prof == "beginner" and score >= 0:
            consistent += 1
        elif score >= 50:
            consistent += 1  # Good score regardless of claimed proficiency

    if total == 0:
        return 0.5

    consistency = consistent / total

    # Bonus for high average assessment score
    avg_score = sum(valid_assessments.values()) / total
    score_bonus = min(0.2, avg_score / 500)  # normalize (max ~100)

    return min(1.0, consistency * 0.8 + score_bonus)


def _detect_keyword_stuffing(skills: List[Dict]) -> float:
    """
    Detect keyword stuffing patterns. Returns penalty 0.0-0.8.

    Patterns:
    - Many expert/advanced skills with 0 endorsements
    - Many skills with 0 duration
    - Extremely high skill count with low average endorsements
    """
    if not skills:
        return 0.0

    expert_zero_endorse = 0
    zero_duration = 0
    total = len(skills)

    for s in skills:
        if not isinstance(s, dict):
            continue
        prof = (s.get("proficiency") or "").lower()
        endorsements = s.get("endorsements", 0) or 0
        duration = s.get("duration_months", 0) or 0

        if prof in ("expert", "advanced") and endorsements == 0:
            expert_zero_endorse += 1
        if duration == 0:
            zero_duration += 1

    penalty = 0.0

    # Pattern 1: Many expert skills with 0 endorsements
    if expert_zero_endorse > KEYWORD_STUFFING_EXPERT_THRESHOLD:
        penalty += 0.4

    # Pattern 2: Many skills with 0 duration
    if zero_duration > KEYWORD_STUFFING_ZERO_DURATION_THRESHOLD:
        penalty += 0.3

    # Pattern 3: Unusually high skill count (> 20)
    if total > 20:
        penalty += 0.1

    return min(0.8, penalty)
