# 🧠 Encoders — Intelligent Candidate Discovery & Ranking System

> **INDIA RUNS × Redrob AI Hackathon** — Data & AI Challenge  
> Team: **Encoders**

An AI-powered candidate ranking system that goes beyond keyword matching to understand **who genuinely fits a role** — by analyzing career trajectory, skill authenticity, behavioral signals, and semantic fit.

---

## 🎯 What This Does

Given a job description and 100,000 candidate profiles, this system:

1. **Understands the JD deeply** — parses requirements into must-haves, nice-to-haves, and explicit disqualifiers
2. **Detects honeypot/impossible profiles** — flags candidates with subtly impossible career data
3. **Scores candidates across 6 dimensions** — career trajectory, skill authenticity, experience fit, education, logistics, and behavioral signals
4. **Produces a ranked shortlist of 100** — with specific, honest reasoning for each candidate
5. **Runs in 33 seconds on CPU** — no GPU, no API calls, no network required

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- 16 GB RAM (recommended)

### Setup

```bash
git clone https://github.com/YOUR_USERNAME/redrob-ranker.git
cd redrob-ranker
pip install -r requirements.txt
```

### Run the Ranker

```bash
# From candidates.jsonl (uncompressed)
python rank.py --candidates ./candidates.jsonl --out ./submission.csv

# From compressed file
python rank.py --candidates ./candidates.jsonl.gz --out ./submission.csv
```

### Validate Output

```bash
python validate_submission.py submission.csv
```

---

## 🏗️ Architecture

```
                    ┌──────────────────┐
                    │  Job Description  │
                    │   (Parsed Once)   │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  STAGE 0:        │
                    │  Honeypot Filter │ ← Rule-based impossible profile detection
                    └────────┬─────────┘
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
   ┌──────▼──────┐   ┌──────▼──────┐   ┌──────▼──────┐
   │  Career &   │   │   Skills    │   │ Behavioral  │
   │  Trajectory │   │  Matching   │   │  Signals    │
   │   (30%)     │   │   (25%)     │   │   (20%)     │
   └──────┬──────┘   └──────┬──────┘   └──────┬──────┘
          │                  │                  │
   ┌──────▼──────┐   ┌──────▼──────┐   ┌──────▼──────┐
   │ Experience  │   │ Education   │   │ Logistics   │
   │   (15%)     │   │   (5%)      │   │   (5%)      │
   └──────┬──────┘   └──────┬──────┘   └──────┬──────┘
          │                  │                  │
          └──────────────────┼──────────────────┘
                             │
                    ┌────────▼─────────┐
                    │ Composite Score  │ ← Weighted combination
                    │   + Ranking      │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │   Reasoning      │ ← Profile-specific, honest
                    │   Generation     │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  submission.csv   │ ← Top 100, validated
                    └──────────────────┘
```

### Why This Architecture?

| Design Decision | Rationale |
|---|---|
| **Multi-dimensional scoring** | The JD explicitly says "not by matching keywords" — a single embedding similarity would miss career trajectory, behavioral signals, and honeypot detection |
| **Rule-based + heuristic** | Fits CPU-only 5-min constraint; more interpretable than black-box models; easier to defend in interview |
| **Skill trust weighting** | Catches keyword stuffers: a skill listed as "expert" with 0 endorsements, 0 months usage = low trust |
| **Career trajectory analysis** | Reads the *story* of a career — product vs consulting, progression, relevant systems built |
| **Behavioral modifier** | A perfect-on-paper candidate who's unreachable is not actually available |

---

## 📊 Scoring Components

### 1. Career & Trajectory Analysis (30%)
- Title alignment with AI/ML/Search/Ranking roles
- Product company vs consulting-only career
- Career stability and progression
- Relevant system-building evidence in descriptions
- JD disqualifier detection

### 2. Skill Matching (25%)
- Must-have skills: embeddings, vector DBs, Python, evaluation frameworks
- Nice-to-have skills: LoRA, learning-to-rank, distributed systems
- **Trust score** per skill: `f(proficiency, endorsements, duration, assessment)`
- Keyword stuffing penalty

### 3. Behavioral Signals (20%)
- **Availability**: open_to_work, last_active recency, response rate
- **Engagement**: profile completeness, GitHub activity, verifications
- **Reliability**: interview completion, offer acceptance rates

### 4. Experience Fit (15%)
- Ideal band: 5-9 years (peak at 6-8)
- Production ML/AI years estimation
- Recent code-writing evidence

### 5. Education & Credentials (5%)
- Relevant field of study (CS, ML, Data Science, Mathematics)
- Institution tier
- Relevant certifications

### 6. Logistics (5%)
- India location preference
- Notice period (sub-30 days ideal)
- Work mode alignment
- Salary range plausibility

---

## 🛡️ Honeypot Detection

The system detects impossible profiles using rule-based heuristics:

- Expert proficiency with 0 months usage
- Career duration exceeding stated experience by >50%
- Impossible date ranges
- Contradictory assessment scores vs proficiency
- Unrealistic skill accumulation rates

Target: **0% honeypot rate** in top 100.

---

## 📁 Project Structure

```
redrob-ranker/
├── rank.py                      # Main CLI entry point
├── requirements.txt             # Python dependencies
├── validate_submission.py       # Official hackathon validator
├── submission_metadata.yaml     # Team metadata
├── README.md                    # This file
├── src/
│   ├── __init__.py
│   ├── config.py                # Constants, weights, taxonomy
│   ├── data_loader.py           # JSONL loading
│   ├── honeypot_detector.py     # Impossible profile detection
│   ├── career_analyzer.py       # Career trajectory scoring
│   ├── skill_matcher.py         # Skill matching + trust
│   ├── experience_scorer.py     # Experience band fit
│   ├── education_scorer.py      # Education scoring
│   ├── logistics_scorer.py      # Location/logistics scoring
│   ├── behavioral_scorer.py     # Behavioral signal scoring
│   ├── composite_ranker.py      # Score combination + ranking
│   └── reasoning_generator.py   # Reasoning generation
├── data/
│   └── job_description.txt      # Parsed JD text
├── output/
│   └── submission.csv           # Generated ranking
├── webapp/
│   └── app.py                   # Streamlit demo UI
└── tests/
    └── test_pipeline.py         # Pipeline tests
```

---

## ⏱️ Performance

| Metric | Value |
|---|---|
| Candidates processed | 100,000 |
| Total runtime | **33 seconds** |
| Data loading | 4.9 seconds |
| Scoring (3,586 cand/s) | 27.9 seconds |
| Reasoning + CSV write | 0.1 seconds |
| Honeypots detected | 12 |
| Top score (Rank 1) | 0.9074 |
| Peak memory | ~3 GB |
| GPU required | No |
| Network required | No |

---

## 🧪 Testing

```bash
# Run pipeline tests
pytest tests/ -v

# Test on sample data first
python rank.py --candidates ./sample_candidates.json --out ./test_output.csv

# Validate output format
python validate_submission.py submission.csv
```

---

## 📝 Methodology Summary

Rule-based + heuristic ranker with multi-dimensional scoring. Six scoring components (career trajectory, skill matching with trust weighting, behavioral signals, experience band fit, education, logistics) combined with weighted aggregation. Career trajectory analysis (30% weight) is the primary signal — it detects whether candidates have actually built relevant systems at product companies vs keyword-stuffing their profiles. Skill trust multiplier catches lazy keyword stuffing by cross-referencing proficiency claims against endorsements, duration, and assessment scores. Behavioral modifier (20% weight) ensures top candidates are actually reachable and engaged on the platform. Honeypot detection uses rule-based heuristics to identify impossible profiles. Runtime is 33 seconds for 100K candidates on CPU.

---

## 🌐 Streamlit Web App

Run the interactive web dashboard:

```bash
pip install streamlit
streamlit run webapp/app.py
```

Features:
- Upload candidate files and run ranking live
- Interactive scoring weight adjustment
- Individual candidate drilldown with skill details
- Download submission CSV
- Architecture overview with scoring methodology

---

## 📄 License

MIT — Built for the Redrob INDIA RUNS Hackathon 2026.
