#!/usr/bin/env python3
"""
reasoning_generator.py — Generates specific, honest, varied reasoning for each ranked candidate.

Key principles:
  - Reference ACTUAL data from candidate profile (title, years, skills, companies, signals)
  - NEVER mention skills/experience not in the candidate's profile
  - Vary structure by rank tier: top-10 (strengths-focused), mid-tier 11-50 (balanced),
    lower-tier 51-100 (acknowledge gaps with why still included)
  - Each reasoning is 1-2 sentences, substantively different
  - Tone matches rank (positive for top, measured/critical for bottom)
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# JD-relevant skill categories — used to count and reference matching skills
# ---------------------------------------------------------------------------
MUST_HAVE_SKILLS = {
    # Embeddings-based retrieval
    "sentence-transformers", "sentence transformers", "bge", "e5",
    "embeddings", "embedding", "word2vec", "fasttext", "glove",
    "bert", "transformers", "huggingface", "hugging face",
    # Vector databases
    "pinecone", "weaviate", "qdrant", "milvus", "faiss",
    "elasticsearch", "elastic search", "opensearch", "vector database",
    "vector db", "vector search", "annoy", "scann",
    # Python production
    "python", "fastapi", "flask", "django",
    # Ranking evaluation
    "ndcg", "mrr", "map", "a/b testing", "ab testing",
    "ranking", "information retrieval", "ir", "search",
    "evaluation", "metrics",
}

NICE_TO_HAVE_SKILLS = {
    # LLM fine-tuning
    "lora", "qlora", "peft", "fine-tuning", "fine tuning",
    "fine-tuning llms", "llm", "llms", "gpt", "large language model",
    # Learning to rank
    "xgboost", "lightgbm", "learning to rank", "l2r", "lambdamart",
    "catboost", "gradient boosting",
    # HR-tech
    "hr-tech", "hrtech", "recruiting", "recruitment", "ats",
    "talent", "marketplace",
    # Distributed / inference
    "distributed systems", "kubernetes", "k8s", "docker",
    "ray", "dask", "spark", "inference", "serving",
    "triton", "onnx", "tensorrt",
    # Open source
    "open source", "open-source", "github", "contributor",
}

AI_CORE_SKILLS = {
    # ML / AI fundamentals
    "machine learning", "deep learning", "neural network", "neural networks",
    "nlp", "natural language processing", "computer vision",
    "reinforcement learning", "supervised learning", "unsupervised learning",
    "tensorflow", "pytorch", "keras", "scikit-learn", "sklearn",
    "transformers", "huggingface", "hugging face",
    # Specific ML areas
    "embeddings", "embedding", "vector search", "faiss", "milvus",
    "pinecone", "weaviate", "qdrant", "elasticsearch",
    "sentence-transformers", "sentence transformers", "bge", "e5",
    "bert", "gpt", "llm", "llms", "fine-tuning", "fine tuning",
    "lora", "qlora", "peft", "rag", "retrieval augmented generation",
    "information retrieval", "ranking", "search",
    "xgboost", "lightgbm", "catboost", "gradient boosting",
    "feature engineering", "model evaluation", "mlops",
    "python", "data science", "statistical modeling", "statistics",
    "a/b testing", "ndcg", "mrr",
    # Related
    "gans", "generative ai", "diffusion", "stable diffusion",
    "image classification", "object detection", "speech recognition",
    "tts", "text to speech", "ocr",
    "recommendation", "recommendation system", "collaborative filtering",
    "nlu", "ner", "named entity recognition", "sentiment analysis",
    "topic modeling", "text classification",
    "apache beam", "apache spark", "pyspark",
    "bentoml", "mlflow", "wandb", "weights & biases", "weights and biases",
}

# Companies that count as product companies (positive signal for this JD)
CONSULTING_COMPANIES = {
    "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini",
    "hcl", "tech mahindra", "mindtree", "mphasis", "ltimindtree",
    "l&t infotech", "hexaware", "cyient", "persistent",
}

# Preferred locations from JD
PREFERRED_LOCATIONS = {"noida", "pune", "delhi", "gurgaon", "gurugram", "ghaziabad"}
INDIA_INDICATORS = {"india"}


def _get_skill_names(candidate: dict) -> list[str]:
    """Extract lowercase skill names from candidate."""
    skills = candidate.get("skills", [])
    return [s.get("name", "").strip() for s in skills if s.get("name")]


def _get_skill_names_lower(candidate: dict) -> set[str]:
    """Extract lowercase skill names for matching."""
    return {name.lower() for name in _get_skill_names(candidate)}


def _count_matching_skills(candidate_skills_lower: set[str], reference: set[str]) -> int:
    """Count how many candidate skills match a reference set."""
    return len(candidate_skills_lower & reference)


def _get_top_skills(candidate: dict, max_skills: int = 4) -> list[str]:
    """Get top skills by endorsement count, preserving original casing."""
    skills = candidate.get("skills", [])
    # Sort by endorsements descending, then by proficiency level
    prof_order = {"advanced": 0, "intermediate": 1, "beginner": 2}
    sorted_skills = sorted(
        skills,
        key=lambda s: (-s.get("endorsements", 0), prof_order.get(s.get("proficiency", "beginner"), 2)),
    )
    return [s["name"] for s in sorted_skills[:max_skills] if s.get("name")]


def _get_jd_relevant_skills(candidate: dict) -> list[str]:
    """Get skill names that are relevant to the JD (must-have or nice-to-have), original casing."""
    all_jd = MUST_HAVE_SKILLS | NICE_TO_HAVE_SKILLS
    result = []
    for s in candidate.get("skills", []):
        name = s.get("name", "").strip()
        if name.lower() in all_jd:
            result.append(name)
    return result


def _get_ai_skills(candidate: dict) -> list[str]:
    """Get skill names that are AI/ML core, original casing."""
    result = []
    for s in candidate.get("skills", []):
        name = s.get("name", "").strip()
        if name.lower() in AI_CORE_SKILLS:
            result.append(name)
    return result


def _is_product_company(company: str) -> bool:
    """Check if a company is NOT a typical consulting company."""
    if not company:
        return False
    return company.strip().lower() not in CONSULTING_COMPANIES


def _get_profile(candidate: dict) -> dict:
    """Safely get profile dict."""
    return candidate.get("profile", {})


def _get_signals(candidate: dict) -> dict:
    """Safely get redrob_signals dict."""
    return candidate.get("redrob_signals", {})


def _fmt_years(years: float) -> str:
    """Format years of experience."""
    if years is None:
        return "N/A"
    return f"{years:.1f}y"


def _get_notice_str(signals: dict) -> str:
    """Get notice period as string."""
    days = signals.get("notice_period_days")
    if days is None or days < 0:
        return ""
    return f"{days}-day notice"


def _get_career_companies(candidate: dict) -> list[str]:
    """Get unique company names from career history."""
    seen = set()
    result = []
    for job in candidate.get("career_history", []):
        company = job.get("company", "").strip()
        if company and company.lower() not in seen:
            seen.add(company.lower())
            result.append(company)
    return result


def _count_product_companies(candidate: dict) -> int:
    """Count how many career companies are product companies (non-consulting)."""
    companies = _get_career_companies(candidate)
    return sum(1 for c in companies if _is_product_company(c))


def _avg_tenure_months(candidate: dict) -> float:
    """Average tenure in months across career history."""
    jobs = candidate.get("career_history", [])
    if not jobs:
        return 0.0
    durations = [j.get("duration_months", 0) for j in jobs if j.get("duration_months", 0) > 0]
    if not durations:
        return 0.0
    return sum(durations) / len(durations)


def _location_match(candidate: dict) -> str:
    """Check location relevance. Returns description or empty string."""
    profile = _get_profile(candidate)
    location = (profile.get("location") or "").lower()
    country = (profile.get("country") or "").lower()

    for pref in PREFERRED_LOCATIONS:
        if pref in location:
            return f"based in {profile.get('location', 'India')}"

    if country == "india" or "india" in location:
        return "India-based"

    return f"based in {profile.get('location', 'unknown')}"


# ---------------------------------------------------------------------------
# Reasoning generators by tier
# ---------------------------------------------------------------------------

def _generate_top_tier_reasoning(
    rank: int,
    candidate: dict,
    composite_score: float,
    dimension_scores: dict,
) -> str:
    """Generate reasoning for ranks 1-10: highlight strengths with specific evidence."""
    profile = _get_profile(candidate)
    signals = _get_signals(candidate)

    title = profile.get("current_title", "Professional")
    years = profile.get("years_of_experience")
    company = profile.get("current_company", "")

    jd_skills = _get_jd_relevant_skills(candidate)
    ai_skills = _get_ai_skills(candidate)
    top_skills = _get_top_skills(candidate, max_skills=3)

    response_rate = signals.get("recruiter_response_rate")
    notice_days = signals.get("notice_period_days")
    github_score = signals.get("github_activity_score", -1)

    # Build strengths
    parts = []

    # Title + experience
    exp_str = _fmt_years(years) if years else ""
    company_note = ""
    if company:
        if _is_product_company(company):
            company_note = f" at {company}"
        else:
            company_note = f" at {company}"
    parts.append(f"{title} with {exp_str} exp{company_note}")

    # Skills match
    if jd_skills:
        skill_str = ", ".join(jd_skills[:4])
        parts.append(f"production experience with {skill_str}")
    elif ai_skills:
        skill_str = ", ".join(ai_skills[:3])
        parts.append(f"strong {skill_str} skills")
    elif top_skills:
        skill_str = ", ".join(top_skills[:3])
        parts.append(f"proficient in {skill_str}")

    # Behavioral highlights
    extras = []
    if response_rate is not None and response_rate >= 0:
        extras.append(f"{response_rate:.2f} recruiter response rate")
    if notice_days is not None and notice_days >= 0 and notice_days <= 30:
        extras.append(f"{notice_days}-day notice")
    if github_score is not None and github_score > 5:
        extras.append(f"active GitHub (score {github_score:.1f})")

    # Product company count
    prod_count = _count_product_companies(candidate)
    if prod_count >= 2:
        extras.append(f"{prod_count} product-company stints")

    if extras:
        parts.append("; ".join(extras))

    # Location
    loc = _location_match(candidate)
    if "noida" in loc.lower() or "pune" in loc.lower():
        parts.append(loc)

    # Minor gaps (even top candidates — honesty)
    gaps = []
    if years and years > 9:
        gaps.append("slightly overexperienced for the 5-9y band")
    elif years and years < 5:
        gaps.append("below the 5y floor")

    avg_tenure = _avg_tenure_months(candidate)
    if avg_tenure > 0 and avg_tenure < 18:
        gaps.append("short average tenure")

    result = "; ".join(parts)
    if gaps:
        gap_str = "; ".join(gaps)
        result += f". Minor: {gap_str}"

    return result + "."


def _generate_mid_tier_reasoning(
    rank: int,
    candidate: dict,
    composite_score: float,
    dimension_scores: dict,
) -> str:
    """Generate reasoning for ranks 11-50: balanced strengths and concerns."""
    profile = _get_profile(candidate)
    signals = _get_signals(candidate)

    title = profile.get("current_title", "Professional")
    years = profile.get("years_of_experience")
    company = profile.get("current_company", "")

    jd_skills = _get_jd_relevant_skills(candidate)
    ai_skills = _get_ai_skills(candidate)
    top_skills = _get_top_skills(candidate, max_skills=3)
    career_companies = _get_career_companies(candidate)

    response_rate = signals.get("recruiter_response_rate")
    notice_days = signals.get("notice_period_days")

    parts = []

    # Title + experience at company
    exp_str = _fmt_years(years) if years else ""
    career_str = ""
    if career_companies:
        career_str = f" across {', '.join(career_companies[:2])}"
    parts.append(f"{title} with {exp_str}{career_str}")

    # Skills — what matches and what doesn't
    if jd_skills:
        parts.append(f"relevant skills: {', '.join(jd_skills[:3])}")
    elif ai_skills:
        parts.append(f"AI skills: {', '.join(ai_skills[:3])}")
    else:
        parts.append(f"skills: {', '.join(top_skills[:3])}" if top_skills else "limited skill profile")

    # Identify whether career is primarily non-ML
    is_ml_title = any(kw in title.lower() for kw in [
        "ml", "machine learning", "ai", "data scien", "nlp", "deep learning",
        "research", "engineer",
    ])

    if not is_ml_title:
        parts.append(f"primarily {title.lower()} career")

    # Concerns
    concerns = []
    if response_rate is not None and response_rate >= 0 and response_rate < 0.4:
        concerns.append(f"{response_rate:.2f} response rate is a concern")
    if notice_days is not None and notice_days > 60:
        concerns.append(f"{notice_days}-day notice period")
    if years and (years < 5 or years > 9):
        band = "below" if years < 5 else "above"
        concerns.append(f"experience {band} the ideal 5-9y band")

    # Check for consulting-heavy career
    consulting_count = sum(1 for c in career_companies if not _is_product_company(c))
    if consulting_count > 0 and consulting_count == len(career_companies):
        concerns.append("entirely consulting-company background")
    elif consulting_count > len(career_companies) / 2:
        concerns.append("mostly consulting-company background")

    avg_tenure = _avg_tenure_months(candidate)
    if avg_tenure > 0 and avg_tenure < 18:
        concerns.append(f"avg tenure only {avg_tenure:.0f}mo")

    if concerns:
        parts.append("; ".join(concerns))

    return "; ".join(parts) + "."


def _generate_lower_tier_reasoning(
    rank: int,
    candidate: dict,
    composite_score: float,
    dimension_scores: dict,
) -> str:
    """Generate reasoning for ranks 51-100: note why included despite gaps."""
    profile = _get_profile(candidate)
    signals = _get_signals(candidate)

    title = profile.get("current_title", "Professional")
    years = profile.get("years_of_experience")
    company = profile.get("current_company", "")

    ai_skills = _get_ai_skills(candidate)
    jd_skills = _get_jd_relevant_skills(candidate)
    top_skills = _get_top_skills(candidate, max_skills=3)
    career_companies = _get_career_companies(candidate)

    response_rate = signals.get("recruiter_response_rate")
    notice_days = signals.get("notice_period_days")
    github_score = signals.get("github_activity_score", -1)

    parts = []

    # What got them here
    exp_str = _fmt_years(years) if years else ""
    parts.append(f"{title} with {exp_str} at {company}" if company else f"{title} with {exp_str}")

    # Any relevant skills
    if jd_skills:
        parts.append(f"some JD-aligned skills ({', '.join(jd_skills[:2])})")
    elif ai_skills:
        parts.append(f"limited AI overlap ({', '.join(ai_skills[:2])})")
    else:
        skill_names = [s["name"] for s in candidate.get("skills", [])[:3] if s.get("name")]
        if skill_names:
            parts.append(f"skills ({', '.join(skill_names)}) not well-aligned to JD")
        else:
            parts.append("minimal skill profile")

    # Why ranked lower
    gaps = []

    is_ml_title = any(kw in title.lower() for kw in [
        "ml", "machine learning", "ai", "data scien", "nlp", "deep learning",
    ])
    if not is_ml_title:
        gaps.append(f"non-ML career path ({title})")

    if years and years < 5:
        gaps.append(f"only {exp_str} experience")
    elif years and years > 9:
        gaps.append(f"{exp_str} exceeds ideal range")

    consulting_count = sum(1 for c in career_companies if not _is_product_company(c))
    if consulting_count > 0 and consulting_count == len(career_companies) and len(career_companies) > 0:
        gaps.append("all-consulting background")

    if response_rate is not None and response_rate >= 0 and response_rate < 0.3:
        gaps.append(f"low {response_rate:.2f} response rate")

    if notice_days is not None and notice_days > 90:
        gaps.append(f"long {notice_days}-day notice")

    # Redeeming quality (why still in top 100)
    redeeming = []
    if response_rate is not None and response_rate > 0.6:
        redeeming.append(f"strong {response_rate:.2f} recruiter response rate")
    if github_score is not None and github_score > 5:
        redeeming.append("active GitHub presence")
    if ai_skills:
        redeeming.append(f"some AI exposure ({', '.join(ai_skills[:2])})")

    loc = _location_match(candidate)
    if "noida" in loc.lower() or "pune" in loc.lower() or "india" in loc.lower():
        redeeming.append(loc)

    if gaps:
        parts.append("gaps: " + ", ".join(gaps))
    if redeeming:
        parts.append("but " + ", ".join(redeeming))

    return "; ".join(parts) + "."


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_reasoning(
    rank: int,
    candidate: dict,
    composite_score: float,
    dimension_scores: dict,
) -> str:
    """
    Generate specific, honest reasoning for a ranked candidate.

    Args:
        rank: The candidate's rank (1-100)
        candidate: Full candidate dict with profile, skills, career, signals
        composite_score: The composite score (0-1)
        dimension_scores: Dict of dimension -> score

    Returns:
        1-2 sentence reasoning string referencing actual profile data
    """
    try:
        if rank <= 10:
            reasoning = _generate_top_tier_reasoning(rank, candidate, composite_score, dimension_scores)
        elif rank <= 50:
            reasoning = _generate_mid_tier_reasoning(rank, candidate, composite_score, dimension_scores)
        else:
            reasoning = _generate_lower_tier_reasoning(rank, candidate, composite_score, dimension_scores)
    except Exception as e:
        logger.error("Reasoning generation failed for rank %d: %s", rank, e)
        profile = _get_profile(candidate)
        title = profile.get("current_title", "Professional")
        years = profile.get("years_of_experience", 0)
        reasoning = f"{title} with {years:.1f}y experience; ranked #{rank} by composite score {composite_score:.4f}."

    # Sanitize: remove any commas that could break CSV (replace with semicolons)
    # Actually, CSV quoting handles commas, but let's ensure no unescaped quotes
    reasoning = reasoning.replace('"', "'")

    # Ensure reasonable length (trim if over ~300 chars)
    if len(reasoning) > 350:
        reasoning = reasoning[:347] + "..."

    return reasoning


def generate_all_reasoning(
    ranked_candidates: list[dict],
) -> list[dict]:
    """
    Generate reasoning for all ranked candidates.

    Args:
        ranked_candidates: List of dicts from composite_ranker.rank_candidates(),
                          each having rank, candidate, composite_score, dimension_scores

    Returns:
        Same list with 'reasoning' field added to each entry
    """
    for entry in ranked_candidates:
        entry["reasoning"] = generate_reasoning(
            rank=entry["rank"],
            candidate=entry["candidate"],
            composite_score=entry["composite_score"],
            dimension_scores=entry["dimension_scores"],
        )

    return ranked_candidates
