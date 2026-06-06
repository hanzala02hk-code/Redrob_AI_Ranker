"""
Tests for the Redrob candidate ranking pipeline.
Run with: pytest tests/test_pipeline.py -v
"""
import json
import os
import sys
import csv
import re
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def load_sample_candidates():
    """Load sample candidates for testing."""
    sample_path = Path(__file__).parent.parent / "data" / "sample_candidates.json"
    if not sample_path.exists():
        # Try the download location
        sample_path = Path(
            r"C:\Users\Lenovo\Downloads\[PUB] India_runs_data_and_ai_challenge"
            r"\[PUB] India_runs_data_and_ai_challenge"
            r"\India_runs_data_and_ai_challenge\sample_candidates.json"
        )
    if not sample_path.exists():
        return []
    with open(sample_path, "r", encoding="utf-8") as f:
        return json.load(f)


class TestHoneypotDetector:
    """Test honeypot detection logic."""

    def test_normal_candidate_not_flagged(self):
        from src.honeypot_detector import detect_honeypot

        candidate = {
            "candidate_id": "CAND_0000001",
            "profile": {
                "years_of_experience": 6.9,
                "current_title": "Backend Engineer",
            },
            "career_history": [
                {
                    "company": "Mindtree",
                    "title": "Backend Engineer",
                    "start_date": "2024-03-08",
                    "end_date": None,
                    "duration_months": 27,
                    "is_current": True,
                },
                {
                    "company": "Dunder Mifflin",
                    "title": "Analytics Engineer",
                    "start_date": "2019-07-03",
                    "end_date": "2024-01-08",
                    "duration_months": 55,
                    "is_current": False,
                },
            ],
            "skills": [
                {"name": "NLP", "proficiency": "advanced", "endorsements": 37, "duration_months": 26},
                {"name": "Python", "proficiency": "advanced", "endorsements": 20, "duration_months": 60},
            ],
            "education": [],
            "redrob_signals": {
                "skill_assessment_scores": {"NLP": 38.8},
            },
        }
        assert detect_honeypot(candidate) is False

    def test_expert_zero_duration_flagged(self):
        from src.honeypot_detector import detect_honeypot

        candidate = {
            "candidate_id": "CAND_9999999",
            "profile": {"years_of_experience": 5.0, "current_title": "Engineer"},
            "career_history": [
                {
                    "company": "TestCo",
                    "title": "Engineer",
                    "start_date": "2021-01-01",
                    "end_date": None,
                    "duration_months": 60,
                    "is_current": True,
                }
            ],
            "skills": [
                {"name": "Python", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
                {"name": "Java", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
                {"name": "Go", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
                {"name": "Rust", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
                {"name": "C++", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
                {"name": "Ruby", "proficiency": "expert", "endorsements": 0, "duration_months": 0},
            ],
            "education": [],
            "redrob_signals": {"skill_assessment_scores": {}},
        }
        assert detect_honeypot(candidate) is True


class TestCareerAnalyzer:
    """Test career trajectory scoring."""

    def test_ai_engineer_scores_high(self):
        from src.career_analyzer import score_career

        candidate = {
            "profile": {
                "current_title": "Senior AI Engineer",
                "current_company": "Google",
                "current_company_size": "10001+",
                "current_industry": "Technology",
                "years_of_experience": 7.0,
            },
            "career_history": [
                {
                    "company": "Google",
                    "title": "Senior AI Engineer",
                    "start_date": "2021-01-01",
                    "end_date": None,
                    "duration_months": 60,
                    "is_current": True,
                    "industry": "Technology",
                    "company_size": "10001+",
                    "description": "Built ranking and recommendation systems using embeddings and vector search.",
                }
            ],
        }
        score = score_career(candidate)
        assert score > 0.7, f"AI Engineer at Google should score >0.7, got {score}"

    def test_marketing_manager_scores_low(self):
        from src.career_analyzer import score_career

        candidate = {
            "profile": {
                "current_title": "Marketing Manager",
                "current_company": "Dunder Mifflin",
                "current_company_size": "201-500",
                "current_industry": "Paper Products",
                "years_of_experience": 8.0,
            },
            "career_history": [
                {
                    "company": "Dunder Mifflin",
                    "title": "Marketing Manager",
                    "start_date": "2018-01-01",
                    "end_date": None,
                    "duration_months": 96,
                    "is_current": True,
                    "industry": "Paper Products",
                    "company_size": "201-500",
                    "description": "Managed marketing campaigns and brand strategy.",
                }
            ],
        }
        score = score_career(candidate)
        assert score < 0.3, f"Marketing Manager should score <0.3, got {score}"

    def test_pure_consulting_penalized(self):
        from src.career_analyzer import score_career

        candidate = {
            "profile": {
                "current_title": "Software Engineer",
                "current_company": "TCS",
                "current_company_size": "10001+",
                "current_industry": "IT Services",
                "years_of_experience": 7.0,
            },
            "career_history": [
                {
                    "company": "TCS",
                    "title": "Software Engineer",
                    "start_date": "2019-01-01",
                    "end_date": None,
                    "duration_months": 84,
                    "is_current": True,
                    "industry": "IT Services",
                    "company_size": "10001+",
                    "description": "Worked on ML projects for clients.",
                }
            ],
        }
        score = score_career(candidate)
        assert score < 0.5, f"Pure TCS career should score <0.5, got {score}"


class TestSkillMatcher:
    """Test skill matching logic."""

    def test_relevant_skills_score_high(self):
        from src.skill_matcher import score_skills

        candidate = {
            "skills": [
                {"name": "Python", "proficiency": "expert", "endorsements": 50, "duration_months": 72},
                {"name": "FAISS", "proficiency": "advanced", "endorsements": 20, "duration_months": 36},
                {"name": "NLP", "proficiency": "advanced", "endorsements": 30, "duration_months": 48},
                {"name": "Elasticsearch", "proficiency": "advanced", "endorsements": 15, "duration_months": 30},
            ],
            "redrob_signals": {
                "skill_assessment_scores": {"Python": 85, "NLP": 78},
            },
        }
        score = score_skills(candidate)
        assert score > 0.6, f"Candidate with core AI skills should score >0.6, got {score}"

    def test_irrelevant_skills_score_low(self):
        from src.skill_matcher import score_skills

        candidate = {
            "skills": [
                {"name": "Photoshop", "proficiency": "advanced", "endorsements": 10, "duration_months": 36},
                {"name": "Excel", "proficiency": "expert", "endorsements": 20, "duration_months": 60},
                {"name": "PowerPoint", "proficiency": "intermediate", "endorsements": 5, "duration_months": 24},
            ],
            "redrob_signals": {"skill_assessment_scores": {}},
        }
        score = score_skills(candidate)
        assert score < 0.2, f"Candidate with no relevant skills should score <0.2, got {score}"


class TestBehavioralScorer:
    """Test behavioral signal scoring."""

    def test_active_responsive_candidate(self):
        from src.behavioral_scorer import score_behavioral

        candidate = {
            "redrob_signals": {
                "profile_completeness_score": 95.0,
                "last_active_date": "2026-06-01",
                "open_to_work_flag": True,
                "recruiter_response_rate": 0.85,
                "avg_response_time_hours": 4.0,
                "profile_views_received_30d": 50,
                "applications_submitted_30d": 3,
                "search_appearance_30d": 200,
                "saved_by_recruiters_30d": 15,
                "connection_count": 500,
                "endorsements_received": 100,
                "github_activity_score": 75,
                "interview_completion_rate": 0.95,
                "offer_acceptance_rate": 0.8,
                "verified_email": True,
                "verified_phone": True,
                "linkedin_connected": True,
                "notice_period_days": 15,
                "signup_date": "2024-01-01",
                "expected_salary_range_inr_lpa": {"min": 20, "max": 35},
                "preferred_work_mode": "hybrid",
                "willing_to_relocate": True,
                "skill_assessment_scores": {},
            }
        }
        score = score_behavioral(candidate)
        assert score > 0.7, f"Active responsive candidate should score >0.7, got {score}"

    def test_inactive_unresponsive_candidate(self):
        from src.behavioral_scorer import score_behavioral

        candidate = {
            "redrob_signals": {
                "profile_completeness_score": 25.0,
                "last_active_date": "2024-06-01",
                "open_to_work_flag": False,
                "recruiter_response_rate": 0.05,
                "avg_response_time_hours": 300.0,
                "profile_views_received_30d": 0,
                "applications_submitted_30d": 0,
                "search_appearance_30d": 2,
                "saved_by_recruiters_30d": 0,
                "connection_count": 5,
                "endorsements_received": 0,
                "github_activity_score": -1,
                "interview_completion_rate": 0.1,
                "offer_acceptance_rate": -1,
                "verified_email": False,
                "verified_phone": False,
                "linkedin_connected": False,
                "notice_period_days": 150,
                "signup_date": "2025-01-01",
                "expected_salary_range_inr_lpa": {"min": 5, "max": 8},
                "preferred_work_mode": "remote",
                "willing_to_relocate": False,
                "skill_assessment_scores": {},
            }
        }
        score = score_behavioral(candidate)
        assert score < 0.3, f"Inactive unresponsive candidate should score <0.3, got {score}"


class TestSubmissionFormat:
    """Test that output meets submission spec."""

    def test_csv_format(self):
        """Verify CSV output meets all format requirements."""
        output_path = Path(__file__).parent.parent / "output" / "submission.csv"
        if not output_path.exists():
            return  # Skip if no output yet

        with open(output_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            assert header == ["candidate_id", "rank", "score", "reasoning"]

            rows = list(reader)
            assert len(rows) == 100, f"Expected 100 data rows, got {len(rows)}"

            ranks = set()
            ids = set()
            prev_score = float("inf")

            for row in rows:
                cid, rank_s, score_s, reasoning = row
                assert re.match(r"^CAND_\d{7}$", cid), f"Invalid candidate_id: {cid}"
                
                rank = int(rank_s)
                assert 1 <= rank <= 100
                assert rank not in ranks
                ranks.add(rank)

                assert cid not in ids
                ids.add(cid)

                score = float(score_s)
                assert score <= prev_score, f"Scores not non-increasing: {prev_score} -> {score}"
                prev_score = score

            assert ranks == set(range(1, 101))


class TestEndToEnd:
    """End-to-end pipeline tests on sample data."""

    def test_sample_candidates_pipeline(self):
        """Run full pipeline on sample candidates."""
        candidates = load_sample_candidates()
        if not candidates:
            return  # Skip if no sample data

        from src.composite_ranker import rank_candidates

        results = rank_candidates(candidates)
        assert len(results) <= min(100, len(candidates))
        
        # Check structure
        for r in results:
            assert "candidate_id" in r
            assert "rank" in r
            assert "score" in r
            assert r["score"] >= 0.0
            assert r["score"] <= 1.0

    def test_no_honeypots_in_top_results(self):
        """Verify honeypots don't appear in top results."""
        candidates = load_sample_candidates()
        if not candidates:
            return

        from src.honeypot_detector import detect_honeypot
        from src.composite_ranker import rank_candidates

        results = rank_candidates(candidates)
        for r in results[:10]:
            cand = next(c for c in candidates if c["candidate_id"] == r["candidate_id"])
            assert not detect_honeypot(cand), (
                f"Honeypot {r['candidate_id']} found in top 10!"
            )
