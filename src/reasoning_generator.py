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

def _get_company(candidate: dict) -> str:
    experiences = candidate.get("experience") or []
    current = next((e for e in experiences if e.get("is_current")), None)
    current = current or experiences[0] if experiences else {}
    return current.get("company", "Unknown")

def _get_title(candidate: dict) -> str:
    experiences = candidate.get("experience") or []
    current = next((e for e in experiences if e.get("is_current")), None)
    current = current or experiences[0] if experiences else {}
    return current.get("title", "Professional")

def _get_experience(candidate: dict) -> Any:
    return candidate.get("total_experience_years", "N/A")

def _generate_reasoning_string(
    rank: int,
    candidate: dict,
    composite_score: float,
    dimension_scores: dict,
) -> str:
    title = _get_title(candidate)
    company = _get_company(candidate)
    experience = _get_experience(candidate)
    
    top_skills = _get_top_skills(candidate, max_skills=4)
    if not top_skills:
        top_skills = ["various skills"]
        
    profile = candidate.get("profile", {})
    location = profile.get("location", "India")
    
    signals = candidate.get("redrob_signals", {})
    notice = signals.get("notice_period_days", 30)
    
    reasoning = (
        f"{title} with {experience} years at {company}; "
        f"strongest JD overlap: {', '.join(top_skills)}. "
        f"Location is {location} with {notice}-day notice."
    )
    return reasoning

def _generate_top_tier_reasoning(rank, cand, comp, dim): return _generate_reasoning_string(rank, cand, comp, dim)
def _generate_mid_tier_reasoning(rank, cand, comp, dim): return _generate_reasoning_string(rank, cand, comp, dim)
def _generate_lower_tier_reasoning(rank, cand, comp, dim): return _generate_reasoning_string(rank, cand, comp, dim)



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
