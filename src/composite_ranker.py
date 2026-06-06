#!/usr/bin/env python3
"""
composite_ranker.py — Combines all scorer outputs into a final ranked list.

Pipeline:
  1. Run honeypot detector on each candidate
  2. Compute individual dimension scores (career, skills, behavioral, experience, education, logistics)
  3. Apply weighted aggregation using SCORING_WEIGHTS
  4. Set honeypot candidates to score = -1
  5. Sort by score descending, tie-break by candidate_id ascending
  6. Return top 100 candidates with their scores and individual dimension breakdowns
"""

import sys
import time
import logging
from typing import Any

from src.honeypot_detector import detect_honeypot
from src.career_analyzer import score_career
from src.skill_matcher import score_skills
from src.experience_scorer import score_experience
from src.education_scorer import score_education
from src.logistics_scorer import score_logistics
from src.behavioral_scorer import score_behavioral
from src.config import SCORING_WEIGHTS

logger = logging.getLogger(__name__)


def compute_composite_score(dimension_scores: dict[str, float]) -> float:
    """
    Compute weighted composite score from individual dimension scores.

    Args:
        dimension_scores: Dict mapping dimension name -> score (0.0 to 1.0)

    Returns:
        Weighted composite score (0.0 to 1.0)
    """
    total = 0.0
    for dimension, weight in SCORING_WEIGHTS.items():
        score = dimension_scores.get(dimension, 0.0)
        # Clamp to [0, 1] for safety
        score = max(0.0, min(1.0, score))
        total += score * weight
    return round(total, 10)


def score_single_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """
    Score a single candidate across all dimensions.

    Args:
        candidate: Candidate dict with full profile data

    Returns:
        Dict with candidate_id, is_honeypot, dimension_scores, composite_score,
        and the original candidate data for reasoning generation.
    """
    cid = candidate.get("candidate_id", "UNKNOWN")

    # Step 1: Honeypot detection
    is_honeypot = False
    try:
        is_honeypot = detect_honeypot(candidate)
    except Exception as e:
        logger.warning("Honeypot detection failed for %s: %s", cid, e)

    # Step 2: Compute dimension scores (even for honeypots — we just won't use them)
    dimension_scores = {}

    scorers = {
        "career": score_career,
        "skills": score_skills,
        "experience": score_experience,
        "education": score_education,
        "logistics": score_logistics,
        "behavioral": score_behavioral,
    }

    for dimension, scorer_fn in scorers.items():
        try:
            raw = scorer_fn(candidate)
            dimension_scores[dimension] = max(0.0, min(1.0, float(raw)))
        except Exception as e:
            logger.warning("Scorer '%s' failed for %s: %s", dimension, cid, e)
            dimension_scores[dimension] = 0.0

    # Step 3: Composite score
    if is_honeypot:
        composite = -1.0
    else:
        composite = compute_composite_score(dimension_scores)

    return {
        "candidate_id": cid,
        "is_honeypot": is_honeypot,
        "dimension_scores": dimension_scores,
        "composite_score": composite,
        "candidate": candidate,  # Keep original data for reasoning
    }


def rank_candidates(
    candidates: list[dict[str, Any]],
    top_n: int = 100,
    progress_interval: int = 10000,
) -> list[dict[str, Any]]:
    """
    Score and rank all candidates, returning the top N.

    Args:
        candidates: List of candidate dicts
        top_n: Number of top candidates to return (default 100)
        progress_interval: Print progress every N candidates

    Returns:
        List of top_n scored candidate dicts, sorted by:
          1. composite_score descending
          2. candidate_id ascending (tie-break)
    """
    total = len(candidates)
    logger.info("Scoring %d candidates...", total)

    scored = []
    honeypot_count = 0
    t_start = time.perf_counter()

    for i, candidate in enumerate(candidates):
        result = score_single_candidate(candidate)
        scored.append(result)

        if result["is_honeypot"]:
            honeypot_count += 1

        # Progress reporting
        if (i + 1) % progress_interval == 0 or (i + 1) == total:
            elapsed = time.perf_counter() - t_start
            rate = (i + 1) / elapsed if elapsed > 0 else 0
            logger.info(
                "  Scored %d/%d (%.0f cand/s) | %d honeypots detected",
                i + 1, total, rate, honeypot_count,
            )

    elapsed_total = time.perf_counter() - t_start
    logger.info(
        "Scoring complete: %d candidates in %.1fs (%.0f cand/s), %d honeypots filtered",
        total, elapsed_total, total / elapsed_total if elapsed_total > 0 else 0,
        honeypot_count,
    )

    # Step 4: Filter out honeypots
    non_honeypots = [s for s in scored if not s["is_honeypot"]]
    logger.info(
        "After honeypot filter: %d candidates remain (removed %d)",
        len(non_honeypots), honeypot_count,
    )

    if len(non_honeypots) < top_n:
        logger.warning(
            "Only %d non-honeypot candidates available (need %d). "
            "Will return all available.",
            len(non_honeypots), top_n,
        )

    # Step 5: Sort — score descending, then candidate_id ascending for tie-break
    non_honeypots.sort(
        key=lambda x: (-x["composite_score"], x["candidate_id"])
    )

    # Step 6: Take top N
    top = non_honeypots[:top_n]

    # Assign ranks 1..N
    for rank, entry in enumerate(top, start=1):
        entry["rank"] = rank

    # Log score distribution for the top N
    if top:
        scores = [e["composite_score"] for e in top]
        logger.info(
            "Top %d score range: %.4f (rank 1) — %.4f (rank %d)",
            len(top), scores[0], scores[-1], len(top),
        )

    return top
