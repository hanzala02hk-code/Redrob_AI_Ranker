"""
Streamlit Web App — Redrob Candidate Ranking Demo

Interactive dashboard for the Intelligent Candidate Discovery & Ranking System.
Supports uploading a small candidate sample and running the full ranking pipeline.

Usage:
    streamlit run webapp/app.py
"""

import streamlit as st
import json
import csv
import io
import time
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.composite_ranker import rank_candidates, score_single_candidate
from src.reasoning_generator import generate_all_reasoning
from src.honeypot_detector import detect_honeypot
from src.config import SCORING_WEIGHTS


# ─────────────────────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Encoders — AI Candidate Ranker",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #888;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px;
        padding: 1.2rem;
        border: 1px solid #333;
    }
    .score-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    .score-high { background: #1a472a; color: #4ade80; }
    .score-mid { background: #422006; color: #fbbf24; }
    .score-low { background: #450a0a; color: #f87171; }
    .stDataFrame { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">🧠 Encoders — Candidate Ranker</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Intelligent Candidate Discovery & Ranking for Senior AI Engineer @ Redrob</div>',
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Configuration")

    st.subheader("Scoring Weights")
    w_career = st.slider("Career & Trajectory", 0.0, 1.0, SCORING_WEIGHTS["career"], 0.05)
    w_skills = st.slider("Skill Matching", 0.0, 1.0, SCORING_WEIGHTS["skills"], 0.05)
    w_behavioral = st.slider("Behavioral Signals", 0.0, 1.0, SCORING_WEIGHTS["behavioral"], 0.05)
    w_experience = st.slider("Experience Fit", 0.0, 1.0, SCORING_WEIGHTS["experience"], 0.05)
    w_education = st.slider("Education", 0.0, 1.0, SCORING_WEIGHTS["education"], 0.05)
    w_logistics = st.slider("Logistics", 0.0, 1.0, SCORING_WEIGHTS["logistics"], 0.05)

    total = w_career + w_skills + w_behavioral + w_experience + w_education + w_logistics
    if abs(total - 1.0) > 0.01:
        st.warning(f"Weights sum to {total:.2f} — should be 1.0")

    st.divider()
    st.subheader("📊 About")
    st.markdown("""
    **Team Encoders** — INDIA RUNS Hackathon
    
    Multi-dimensional scoring:
    - 🎯 Career trajectory analysis
    - 🔧 Skill matching with trust
    - 📊 Behavioral signal integration
    - 🎓 Education & credentials
    - 📍 Location & logistics
    - 🕵️ Honeypot detection
    """)


# ─────────────────────────────────────────────────────────────
# Data Upload
# ─────────────────────────────────────────────────────────────
st.header("📤 Upload Candidates")

col1, col2 = st.columns([3, 1])

with col1:
    uploaded_file = st.file_uploader(
        "Upload a JSON or JSONL file with candidate profiles (≤100 candidates)",
        type=["json", "jsonl"],
        help="Upload sample_candidates.json or any JSONL subset of the candidate pool.",
    )

with col2:
    use_sample = st.button("🔄 Use Sample Data", use_container_width=True)

candidates = []

if use_sample:
    sample_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample_candidates.json")
    if os.path.exists(sample_path):
        with open(sample_path, "r", encoding="utf-8") as f:
            candidates = json.load(f)
        st.success(f"✅ Loaded {len(candidates)} sample candidates")
    else:
        st.error("Sample data not found. Please upload a file.")

elif uploaded_file is not None:
    try:
        content = uploaded_file.read().decode("utf-8")
        if uploaded_file.name.endswith(".json"):
            candidates = json.loads(content)
            if isinstance(candidates, dict):
                candidates = [candidates]
        else:
            candidates = [json.loads(line) for line in content.strip().split("\n") if line.strip()]
        st.success(f"✅ Loaded {len(candidates)} candidates from {uploaded_file.name}")
    except Exception as e:
        st.error(f"Error loading file: {e}")


# ─────────────────────────────────────────────────────────────
# Ranking Pipeline
# ─────────────────────────────────────────────────────────────
if candidates:
    st.header("🚀 Run Ranking Pipeline")

    if st.button("▶️ Run Ranker", type="primary", use_container_width=True):
        with st.spinner("Scoring candidates..."):
            t_start = time.perf_counter()

            # Run pipeline
            ranked = rank_candidates(candidates, top_n=min(100, len(candidates)))
            ranked = generate_all_reasoning(ranked)

            elapsed = time.perf_counter() - t_start

        # ── Results Summary ──
        st.header("📊 Results")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("⏱️ Runtime", f"{elapsed:.1f}s")
        with col2:
            st.metric("👥 Candidates Scored", len(candidates))
        with col3:
            honeypots = sum(1 for c in candidates if detect_honeypot(c))
            st.metric("🕵️ Honeypots Detected", honeypots)
        with col4:
            st.metric("🏆 Top Score", f"{ranked[0]['composite_score']:.4f}" if ranked else "N/A")

        # ── Top Candidates Table ──
        st.subheader("🏆 Ranked Candidates")

        table_data = []
        for r in ranked:
            cand = r["candidate"]
            profile = cand.get("profile", {})
            signals = cand.get("redrob_signals", {})
            scores = r.get("dimension_scores", {})

            table_data.append({
                "Rank": r["rank"],
                "ID": r["candidate_id"],
                "Title": profile.get("current_title", "Unknown"),
                "Company": profile.get("current_company", "Unknown"),
                "YoE": profile.get("years_of_experience", 0),
                "Score": round(r["composite_score"], 4),
                "Career": round(scores.get("career", 0), 3),
                "Skills": round(scores.get("skills", 0), 3),
                "Behavioral": round(scores.get("behavioral", 0), 3),
                "Experience": round(scores.get("experience", 0), 3),
                "Response Rate": round(signals.get("recruiter_response_rate", 0), 2),
                "Notice (days)": signals.get("notice_period_days", "?"),
                "Reasoning": r.get("reasoning", ""),
            })

        st.dataframe(
            table_data,
            use_container_width=True,
            height=600,
            column_config={
                "Score": st.column_config.ProgressColumn(
                    "Score", min_value=0, max_value=1, format="%.4f",
                ),
                "Career": st.column_config.ProgressColumn(
                    "Career", min_value=0, max_value=1, format="%.3f",
                ),
                "Skills": st.column_config.ProgressColumn(
                    "Skills", min_value=0, max_value=1, format="%.3f",
                ),
                "Behavioral": st.column_config.ProgressColumn(
                    "Behavioral", min_value=0, max_value=1, format="%.3f",
                ),
            },
        )

        # ── Individual Candidate Drilldown ──
        st.subheader("🔍 Candidate Drilldown")

        selected_rank = st.selectbox(
            "Select a candidate to inspect",
            options=list(range(1, len(ranked) + 1)),
            format_func=lambda r: f"Rank {r}: {ranked[r-1]['candidate_id']} — {ranked[r-1]['candidate'].get('profile', {}).get('current_title', 'Unknown')}",
        )

        if selected_rank:
            entry = ranked[selected_rank - 1]
            cand = entry["candidate"]
            profile = cand.get("profile", {})
            signals = cand.get("redrob_signals", {})
            scores = entry.get("dimension_scores", {})

            col1, col2, col3 = st.columns(3)

            with col1:
                st.markdown("#### 👤 Profile")
                st.write(f"**Title:** {profile.get('current_title', 'N/A')}")
                st.write(f"**Company:** {profile.get('current_company', 'N/A')}")
                st.write(f"**Industry:** {profile.get('current_industry', 'N/A')}")
                st.write(f"**Location:** {profile.get('location', 'N/A')}")
                st.write(f"**Experience:** {profile.get('years_of_experience', 'N/A')} years")

            with col2:
                st.markdown("#### 📊 Dimension Scores")
                for dim, score in sorted(scores.items(), key=lambda x: -x[1]):
                    bar_color = "🟢" if score >= 0.7 else ("🟡" if score >= 0.4 else "🔴")
                    st.write(f"{bar_color} **{dim.title()}**: {score:.3f}")

            with col3:
                st.markdown("#### 📡 Behavioral Signals")
                st.write(f"**Response Rate:** {signals.get('recruiter_response_rate', 'N/A')}")
                st.write(f"**Notice Period:** {signals.get('notice_period_days', 'N/A')} days")
                st.write(f"**Open to Work:** {signals.get('open_to_work_flag', 'N/A')}")
                st.write(f"**GitHub Score:** {signals.get('github_activity_score', 'N/A')}")
                st.write(f"**Profile Complete:** {signals.get('profile_completeness_score', 'N/A')}%")
                st.write(f"**Interview Rate:** {signals.get('interview_completion_rate', 'N/A')}")

            # Skills
            st.markdown("#### 🔧 Skills")
            skills = cand.get("skills", [])
            if skills:
                skill_data = [
                    {
                        "Skill": s.get("name", "?"),
                        "Proficiency": s.get("proficiency", "?"),
                        "Endorsements": s.get("endorsements", 0),
                        "Duration (mo)": s.get("duration_months", 0),
                    }
                    for s in skills[:20]
                ]
                st.dataframe(skill_data, use_container_width=True, height=300)

            # Reasoning
            st.markdown("#### 💬 Reasoning")
            st.info(entry.get("reasoning", "No reasoning generated."))

            # Honeypot check
            is_hp = detect_honeypot(cand)
            if is_hp:
                st.error("⚠️ This candidate was flagged as a HONEYPOT (impossible profile).")
            else:
                st.success("✅ Profile passed honeypot detection.")

        # ── Download CSV ──
        st.subheader("📥 Download Submission CSV")

        csv_buffer = io.StringIO()
        writer = csv.writer(csv_buffer)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for entry in ranked:
            writer.writerow([
                entry["candidate_id"],
                entry["rank"],
                f"{entry['composite_score']:.4f}",
                entry.get("reasoning", ""),
            ])

        st.download_button(
            label="⬇️ Download submission.csv",
            data=csv_buffer.getvalue(),
            file_name="encoders_submission.csv",
            mime="text/csv",
            use_container_width=True,
        )

else:
    st.info("👆 Upload a candidate file or click 'Use Sample Data' to get started.")

    # Architecture Overview
    st.header("🏗️ How It Works")

    st.markdown("""
    This system ranks candidates for a **Senior AI Engineer** role using a 6-dimension scoring pipeline:

    | Dimension | Weight | What it measures |
    |-----------|--------|------------------|
    | 🎯 **Career & Trajectory** | 30% | Title relevance, product vs consulting, career progression |
    | 🔧 **Skill Matching** | 25% | Must-have & nice-to-have skills with trust weighting |
    | 📊 **Behavioral Signals** | 20% | Platform engagement, response rate, GitHub activity |
    | ⏳ **Experience Fit** | 15% | Years in ideal range (5-9y), production ML experience |
    | 🎓 **Education** | 5% | Relevant field, institution tier, certifications |
    | 📍 **Logistics** | 5% | Location, notice period, work mode preference |

    **Key features:**
    - 🕵️ **Honeypot detection** — Flags impossible profiles with subtly fabricated data
    - 🎯 **Skill trust scoring** — Validates skills against endorsements, duration, and assessments
    - 💬 **Honest reasoning** — Each candidate gets specific, data-backed reasoning
    - ⚡ **33-second runtime** — Ranks 100K candidates on CPU within the 5-minute budget
    """)


# ─────────────────────────────────────────────────────────────
# Footer
# ─────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<center style='color: #666;'>Team Encoders — INDIA RUNS × Redrob AI Hackathon 2026</center>",
    unsafe_allow_html=True,
)
