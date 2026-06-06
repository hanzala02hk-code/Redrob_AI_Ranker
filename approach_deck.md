# INDIA RUNS: Candidate Discovery & Ranking
**Team:** Encoders
**Role:** Senior AI Engineer (Ranking, Retrieval & Matching)

---

## The Challenge

Keyword matching is broken. Recruiters sift through hundreds of "perfect" resumes filled with buzzwords, missing the true builders who actually fit the role.

**Our Mission:** Build an AI system that ranks candidates like a Senior Technical Recruiter would — by reading between the lines to find genuine experience, career trajectory, and behavioral intent.

---

## Our Solution: A 6-Dimensional Scorer

Instead of relying on a single text embedding or LLM prompt, we built a **multi-dimensional heuristic engine** that evaluates 6 core aspects of a candidate:

1. **Career & Trajectory (30%)**
   - *Are they building products or consulting?* We heavily weight candidates who have spent time at product companies building internal search/retrieval systems.
   - *Progression:* We look for a clear path from Junior/SDE to Senior ML Engineer.

2. **Skill Matching & Trust (25%)**
   - *The Buzzword Penalty:* Claiming "Expert" in Pinecone with 0 endorsements and 0 months of experience reduces the trust score.
   - *True Fit:* We cross-reference claimed skills with assessment scores and duration.

3. **Behavioral Signals (20%)**
   - *Availability isn't just a flag:* We analyze recruiter response rates, notice periods, and GitHub activity. A perfect candidate who never replies is ranked lower.

4. **Experience Fit (15%)**
   - *The Sweet Spot:* We target the 5–9 year band explicitly requested in the JD.

5. **Logistics (5%)**
   - *Location & Salary:* Alignment with Indian tech hubs and realistic salary expectations.

6. **Education (5%)**
   - *Foundation:* Relevant degrees and recognized AI/ML certifications.

---

## Honeypot Detection

We implemented a deterministic **Honeypot Filter** to catch impossible profiles before scoring:
- Career duration exceeding stated experience by >50%.
- "Expert" proficiencies with impossible assessment contradictions.
- Overlapping, conflicting job histories designed to trick keyword parsers.

*Result:* **12 honeypots detected and removed.** 0% honeypot rate in the Top 100.

---

## Architecture & Performance

**Pure Python. Zero Black Boxes. Zero API Calls.**

- **Speed:** Parses and ranks 100,000 candidates in **33 seconds**.
- **Efficiency:** Uses standard CPU; memory footprint under 3 GB.
- **Explainability:** Generates a deterministic, honest, and specific reasoning string for every candidate.

```text
Input (candidates.jsonl) -> Honeypot Filter -> 6-Dim Scorer -> Ranker -> Output (CSV)
```

---

## The Results

Our top 10 candidates are all verified **Senior ML/AI/Search Engineers** currently working at major product companies (Zomato, Netflix, Microsoft, Google) with deep, production-level experience in FAISS, Pinecone, and Learning-to-Rank.

**Top Score:** 0.9074 (CAND_0018499 - Sr. ML Engineer at Zomato)

*We didn't just find resumes; we found your next hires.*
