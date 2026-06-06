"""Baseline Redrob-style candidate ranker with correct synthetic schema mapping.

This is a compact reference implementation for local testing. It reads
`candidates.jsonl`, produces the official top-100 submission CSV, and can also
write a debug CSV containing company and experience fields for UI tables.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from typing import Any


CORE_SKILL_WEIGHTS = {
    "python": 1.2,
    "machine learning": 1.0,
    "nlp": 1.1,
    "information retrieval": 1.3,
    "vector search": 1.3,
    "embeddings": 1.3,
    "faiss": 1.0,
    "elasticsearch": 1.0,
    "ranking": 1.25,
    "recommendation systems": 1.15,
    "llm evaluation": 0.95,
    "a/b testing": 0.85,
}

NICE_SKILL_WEIGHTS = {
    "qdrant": 0.55,
    "pinecone": 0.55,
    "weaviate": 0.55,
    "milvus": 0.55,
    "rag": 0.55,
    "learning to rank": 0.75,
    "xgboost": 0.45,
    "pytorch": 0.45,
    "fastapi": 0.35,
    "docker": 0.25,
    "aws": 0.25,
    "spark": 0.25,
}

STRONG_TITLE_TERMS = [
    "ai engineer",
    "machine learning engineer",
    "applied scientist",
    "search ranking engineer",
    "nlp engineer",
    "recommendation systems engineer",
]

ADJACENT_TITLE_TERMS = [
    "backend engineer",
    "software engineer",
    "data scientist",
    "data engineer",
    "analytics engineer",
]

WEAK_TITLE_TERMS = [
    "hr manager",
    "marketing manager",
    "accountant",
    "graphic designer",
    "customer support",
    "sales manager",
    "civil engineer",
]

PRODUCT_COMPANIES = {
    "redrob labs",
    "flipkart",
    "swiggy",
    "razorpay",
    "freshworks",
    "meesho",
    "zoho",
    "dream11",
    "makemytrip",
    "postman",
}

CONSULTING_COMPANIES = {
    "tcs",
    "infosys",
    "wipro",
    "accenture",
    "cognizant",
    "capgemini",
    "hcltech",
    "tech mahindra",
}


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def norm(text: Any) -> str:
    return str(text or "").strip().lower()


def load_candidates(path: Path) -> list[dict[str, Any]]:
    candidates = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                candidates.append(json.loads(line))
    return candidates


def current_experience(candidate: dict[str, Any]) -> dict[str, Any]:
    experiences = candidate.get("experience") or []
    for item in experiences:
        if item.get("is_current"):
            return item
    return experiences[0] if experiences else {}


def extract_company(candidate: dict[str, Any]) -> str:
    current = current_experience(candidate)
    return current.get("company") or candidate.get("company") or "Unknown"


def extract_experience_years(candidate: dict[str, Any]) -> float:
    if candidate.get("total_experience_years") is not None:
        return float(candidate["total_experience_years"])
    if candidate.get("experience_years") is not None:
        return float(candidate["experience_years"])
    months = sum(float(item.get("duration_months") or 0) for item in candidate.get("experience") or [])
    return round(months / 12, 1) if months else 0.0


def skill_trust(skill: dict[str, Any]) -> float:
    proficiency = norm(skill.get("proficiency"))
    prof_score = {
        "beginner": 0.25,
        "intermediate": 0.55,
        "advanced": 0.85,
        "expert": 1.0,
    }.get(proficiency, 0.45)
    years_score = clamp(float(skill.get("years_used") or 0) / 4.0)
    endorsement_score = clamp(float(skill.get("endorsements") or 0) / 20.0)
    assessment = skill.get("assessment_score")
    assessment_score = 0.55 if assessment is None else clamp(float(assessment) / 100.0)
    return 0.35 * prof_score + 0.25 * years_score + 0.2 * endorsement_score + 0.2 * assessment_score


def detect_honeypot(candidate: dict[str, Any]) -> bool:
    impossible_skills = 0
    for skill in candidate.get("skills") or []:
        if (
            norm(skill.get("proficiency")) == "expert"
            and float(skill.get("years_used") or 0) <= 0.1
            and int(skill.get("endorsements") or 0) == 0
            and float(skill.get("assessment_score") or 100) < 35
        ):
            impossible_skills += 1

    current_year = date.today().year
    impossible_tenure = False
    for item in candidate.get("experience") or []:
        founded = item.get("company_founded_year")
        if founded:
            plausible_months = max(0, (current_year - int(founded) + 1) * 12)
            if int(item.get("duration_months") or 0) > plausible_months:
                impossible_tenure = True

    return impossible_skills >= 4 or impossible_tenure


def title_score(candidate: dict[str, Any]) -> float:
    title = norm(candidate.get("current_title"))
    if any(term in title for term in STRONG_TITLE_TERMS):
        return 1.0
    if any(term in title for term in ADJACENT_TITLE_TERMS):
        return 0.65
    if any(term in title for term in WEAK_TITLE_TERMS):
        return 0.0
    return 0.35


def skill_score(candidate: dict[str, Any]) -> tuple[float, list[str]]:
    total = 0.0
    top = []
    for item in candidate.get("skills") or []:
        name = norm(item.get("name"))
        weight = CORE_SKILL_WEIGHTS.get(name, NICE_SKILL_WEIGHTS.get(name, 0.0))
        if weight <= 0:
            continue
        contribution = weight * skill_trust(item)
        total += contribution
        top.append((contribution, item.get("name") or "Unknown"))
    top.sort(reverse=True)
    max_possible = sum(CORE_SKILL_WEIGHTS.values()) + sum(NICE_SKILL_WEIGHTS.values())
    return clamp(total / (max_possible * 0.45)), [name for _, name in top[:5]]


def career_score(candidate: dict[str, Any]) -> float:
    text = " ".join(
        [
            norm(candidate.get("current_title")),
            " ".join(norm(item.get("title")) for item in candidate.get("experience") or []),
            " ".join(norm(item.get("description")) for item in candidate.get("experience") or []),
        ]
    )
    relevant_terms = [
        "retrieval",
        "ranking",
        "embeddings",
        "evaluation",
        "machine learning",
        "ml",
        "nlp",
        "recommendation",
        "search",
        "rag",
    ]
    relevance = sum(1 for term in relevant_terms if term in text) / len(relevant_terms)
    company = norm(extract_company(candidate))
    product_bonus = 0.2 if company in PRODUCT_COMPANIES else 0.0
    consulting_penalty = 0.15 if company in CONSULTING_COMPANIES and relevance < 0.35 else 0.0
    return clamp(relevance + product_bonus - consulting_penalty)


def experience_score(years: float) -> float:
    if 5 <= years <= 9:
        return 1.0
    if 4 <= years < 5 or 9 < years <= 11:
        return 0.75
    if 3 <= years < 4 or 11 < years <= 13:
        return 0.45
    return 0.2


def logistics_score(candidate: dict[str, Any]) -> float:
    location = norm(candidate.get("location"))
    notice = int(candidate.get("notice_period_days") or 90)
    location_score = 1.0 if "india" in location else 0.35
    if any(city in location for city in ["noida", "pune", "bengaluru", "hyderabad", "gurugram"]):
        location_score = 1.0
    notice_score = clamp((120 - notice) / 105)
    return 0.65 * location_score + 0.35 * notice_score


def behavioral_score(candidate: dict[str, Any]) -> float:
    signals = candidate.get("behavioral_signals") or {}
    response = float(signals.get("recruiter_response_rate") or 0)
    active = clamp((180 - float(signals.get("last_active_days") or 180)) / 180)
    completion = float(signals.get("profile_completeness_score") or 0) / 100
    interview = float(signals.get("interview_completion_rate") or 0)
    github = signals.get("github_activity_score")
    github_score = 0.35 if github is None or float(github) < 0 else clamp(float(github) / 100)
    verified = 0.5 * bool(signals.get("verified_email")) + 0.5 * bool(signals.get("verified_phone"))
    return clamp(0.25 * response + 0.2 * active + 0.2 * completion + 0.15 * interview + 0.1 * github_score + 0.1 * verified)


def score_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    years = extract_experience_years(candidate)
    company = extract_company(candidate)
    skills, top_skills = skill_score(candidate)
    honeypot = detect_honeypot(candidate)
    raw_score = (
        0.22 * title_score(candidate)
        + 0.30 * skills
        + 0.18 * career_score(candidate)
        + 0.12 * experience_score(years)
        + 0.08 * logistics_score(candidate)
        + 0.10 * behavioral_score(candidate)
    )
    if honeypot:
        raw_score *= 0.05
    return {
        "candidate": candidate,
        "candidate_id": candidate["candidate_id"],
        "score": round(raw_score, 6),
        "company": company,
        "experience_years": years,
        "top_skills": top_skills,
        "is_honeypot": honeypot,
    }


def build_reasoning(row: dict[str, Any]) -> str:
    candidate = row["candidate"]
    title = candidate.get("current_title") or "Candidate"
    skills = row["top_skills"]
    skills_text = ", ".join(skills[:4]) if skills else "limited listed AI/search skills"
    notice = candidate.get("notice_period_days")
    location = candidate.get("location") or "unknown location"
    concern = ""
    if row["is_honeypot"]:
        concern = " Profile has contradictory skill evidence, so it is heavily penalized."
    elif row["experience_years"] < 5:
        concern = " Slight concern: total experience is below the ideal 5-9 year band."
    elif row["experience_years"] > 9:
        concern = " Slight concern: total experience is above the ideal band, but skills remain relevant."
    return (
        f"{title} with {row['experience_years']:.1f} years at {row['company']}; "
        f"strongest JD overlap: {skills_text}. "
        f"Location is {location} with {notice}-day notice.{concern}"
    )


def rank(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = [score_candidate(candidate) for candidate in candidates]
    rows.sort(key=lambda row: (-row["score"], row["candidate_id"]))
    for index, row in enumerate(rows, start=1):
        row["rank"] = index
        row["reasoning"] = build_reasoning(row)
    return rows[:100]


def write_submission(rows: list[dict[str, Any]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["candidate_id", "rank", "score", "reasoning"])
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "candidate_id": row["candidate_id"],
                    "rank": row["rank"],
                    "score": row["score"],
                    "reasoning": row["reasoning"],
                }
            )


def write_debug(rows: list[dict[str, Any]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "rank",
                "candidate_id",
                "score",
                "match_pct",
                "title",
                "company",
                "experience_years",
                "top_skills",
                "reasoning",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "rank": row["rank"],
                    "candidate_id": row["candidate_id"],
                    "score": row["score"],
                    "match_pct": round(row["score"] * 100, 1),
                    "title": row["candidate"].get("current_title") or "",
                    "company": row["company"],
                    "experience_years": row["experience_years"],
                    "top_skills": "; ".join(row["top_skills"]),
                    "reasoning": row["reasoning"],
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", default="redrob_test_data/candidates.jsonl")
    parser.add_argument("--out", default="redrob_test_data/baseline_submission.csv")
    parser.add_argument("--debug-out", default="redrob_test_data/baseline_debug.csv")
    args = parser.parse_args()

    rows = rank(load_candidates(Path(args.candidates)))
    write_submission(rows, Path(args.out))
    if args.debug_out:
        write_debug(rows, Path(args.debug_out))
    print(f"Wrote {args.out}")
    if args.debug_out:
        print(f"Wrote {args.debug_out}")


if __name__ == "__main__":
    main()
