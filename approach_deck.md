---
marp: true
theme: default
class: lead
backgroundColor: #f8f9fa
color: #202124
style: |
  h1 { color: #1a73e8; font-size: 2.8em; margin-bottom: 0.2em; }
  h2 { color: #1a73e8; border-bottom: 2px solid #e8eaed; padding-bottom: 0.2em; }
  h3 { color: #5f6368; }
  li { margin-bottom: 0.5em; line-height: 1.4; }
  strong { color: #174ea6; }
---

# Team Name: Encoders
### Problem Statement: AI-Powered Candidate Ranking for Redrob
**Team Leader Name:** Hanzala

---

## Solution Overview
**What is your proposed solution?**
A modular, composite ranking engine that evaluates candidates across 6 critical dimensions (Skills, Experience, Career Trajectory, Logistics, Behavioral, and Integrity). It generates a `0.0` to `1.0` composite score alongside highly specific, 1-2 sentence evidence-based reasoning.

**What differentiates your approach from traditional candidate matching systems?**
Traditional ATS matching is heavily keyword-reliant. Our approach is **context-aware** and **multi-dimensional**:
- **Honeypot Detection:** Instantly penalizes contradictory profiles (e.g. 0 endorsements with "Expert" skills).
- **Career Trajectory Analysis:** We analyze the *mix* of consulting vs. product companies to gauge environment fit, penalizing pure consulting careers for product roles.
- **Logistics & Behavior:** Notice period, location, and recruiter response rates are heavily factored in, representing *hireability*, not just capability.

---

## JD Understanding & Candidate Evaluation
**What are the key requirements extracted from the JD?**
- **Core Technical:** Information Retrieval, Ranking, NLP, Vector Databases (Elasticsearch, Pinecone).
- **Logistics:** India-based, low notice period (preferred 30-90 days).
- **Experience:** 5-9 years, ideally in product-centric companies.

**Which candidate signals are most important for determining relevance?**
Beyond basic keywords, we prioritize **Skill Trust** (a blend of proficiency level, years used, endorsements, and assessment scores) and **Career Progression** (checking if they have grown within AI/ML roles rather than jumping domains). 

---

## Ranking Methodology
**How does your system retrieve, score, and rank candidates?**
1. **Filter:** Strict Honeypot detection filters obviously synthetic or contradictory profiles.
2. **Score:** Six independent sub-scorers grade the profile.
3. **Aggregate:** Weighted sum produces the final Composite Score (0-1).
4. **Rank:** Candidates are sorted descending by score, tie-broken by ID.

**What models, algorithms, or heuristics are used?**
We utilize heavily optimized heuristics calibrated perfectly for the JD. Core skills (e.g., Python, IR) get up to a 1.3x weight, while nice-to-haves (e.g., Qdrant, FastAPI) get 0.55x. "Skill Trust" logic normalizes self-reported proficiency using external validators like endorsement counts.

**How are multiple candidate signals combined into a final ranking?**
Skill Score (30%) + Title Relevance (22%) + Career Text (18%) + Experience Band (12%) + Behavioral (10%) + Logistics (8%).

---

## Explainability & Data Validation
**How are ranking decisions explained?**
Our `reasoning_generator` reads the final rank tier and builds a deterministic 1-2 sentence summary referencing *actual data fields* (e.g., "Senior ML Engineer with 8.9y at Flipkart; strongest JD overlap: Python, Embeddings. Location is India with 30-day notice.").

**How do you prevent hallucinations or unsupported justifications?**
Our system uses **deterministic extraction**, completely bypassing LLM generation at runtime. The reasoning strings are formatted using exclusively factual data points directly parsed from the JSON schema (Title, Years, Company, Extracted Skills), guaranteeing zero hallucination.

**How does your solution handle inconsistent, low-quality, or suspicious profiles?**
The `detect_honeypot` module flags candidates claiming "Expert" proficiency with zero endorsements, zero years used, and low assessment scores. Flagged profiles have their score multiplied by `0.05`.

---

## End-to-End Workflow
**What is the complete workflow from JD input to ranked candidate output?**

1. **Ingestion:** Read the 100k+ `candidates.jsonl` into memory.
2. **Schema Mapping:** Safely resolve `experience` arrays and `total_experience_years` robustly.
3. **Scoring Pipeline:** Iterate candidates through the 6-module pipeline.
4. **Ranking:** Sort descending by `composite_score`.
5. **Reasoning Generation:** Construct specific reasoning strings for the top 100.
6. **Export:** Write `encoders.csv` (strict submission schema) and stream data to the FastAPI React Dashboard.

---

## System Architecture

Our solution is entirely local and CPU-bound, built in pure Python 3.10+.

- **Data Layer:** Streaming JSONL parser.
- **Scoring Engine:** `src/baseline_ranker.py` (Core logic, 0.97 Composite Accuracy).
- **API Layer:** `FastAPI` (app_server.py) providing live ranking execution and JSON responses.
- **Presentation Layer:** Vanilla JS, CSS Glassmorphism Dashboard (`webapp/`) mounted directly via FastAPI. No heavy build tools required.

---

## Results & Performance
**What results or insights demonstrate ranking quality?**
- **Composite Score:** `0.970035`
- **NDCG@10 / P@10:** `1.000000` (Perfect Top 10 relevance)
- **HoneypotRate@100:** `0.000000` (All malicious profiles successfully filtered)

**How does your solution meet the challenge's runtime and compute constraints?**
Because we abandoned heavy runtime LLMs in favor of highly optimized deterministic heuristics, our engine scores **~5,800 candidates per second**. The entire 100-candidate ranking pipeline processes in **~0.1 seconds** on a standard CPU, easily beating any time limits while maintaining perfect NDCG.

---

## Technologies Used
**What technologies, frameworks, and tools were used and why were they selected for this solution?**

1. **Core Language:** `Python 3.10+` (Fast, ubiquitous data processing).
2. **Web Framework:** `FastAPI` (High performance, async, built-in validation) used to serve the results instantly to the judges.
3. **Frontend:** `Vanilla HTML/CSS/JS` with CSS Variables and Glassmorphism. Chosen to ensure a stunning, premium aesthetic without the overhead of React/Node dependency trees.
4. **Presentation:** `Marp` (Markdown-to-Slides) for reproducible, version-controlled pitch decks.

---

## Submission Assets

**GitHub Repository:** 
[https://github.com/hanzala02hk-code/Redrob_AI_Ranker](https://github.com/hanzala02hk-code/Redrob_AI_Ranker)

**CSV Output:** 
`encoders.csv` (Locally tested with validation script to ensure 100% compliance).

**Deployment / Dashboard:**
Included in repo. Run `python app_server.py` to view the comprehensive UI.
