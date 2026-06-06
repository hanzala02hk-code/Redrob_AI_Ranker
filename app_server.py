import os
import json
import time
import sys
from fastapi import FastAPI, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Add the project root to sys.path so we can import src
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.composite_ranker import rank_candidates
from src.reasoning_generator import generate_all_reasoning
from src.honeypot_detector import detect_honeypot

app = FastAPI(title="Redrob Ranker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/rank")
async def api_rank(file: UploadFile = File(...)):
    start_time = time.perf_counter()
    content = await file.read()
    content_str = content.decode("utf-8")
    
    # Parse file
    candidates = []
    if file.filename.endswith(".json"):
        try:
            candidates = json.loads(content_str)
            if isinstance(candidates, dict):
                candidates = [candidates]
        except Exception as e:
            pass
    else:
        # Assume JSONL
        for line in content_str.strip().split("\n"):
            if line.strip():
                try:
                    candidates.append(json.loads(line))
                except:
                    continue

    if not candidates:
        return JSONResponse(content={"error": "No valid candidates found."}, status_code=400)

    # Detect honeypots
    honeypots = sum(1 for c in candidates if detect_honeypot(c))

    # Run ranking
    ranked = rank_candidates(candidates, top_n=min(100, len(candidates)))
    ranked = generate_all_reasoning(ranked)
    
    elapsed = time.perf_counter() - start_time
    
    # Format response for the frontend
    formatted_results = []
    for entry in ranked:
        cand = entry["candidate"]
        
        # Extract Company
        career = cand.get("career_history", [])
        company = "Unknown"
        if isinstance(career, list) and len(career) > 0 and isinstance(career[0], dict):
            company = career[0].get("company", "Unknown")
            
        # Extract Experience
        exp_months = sum(
            int(job.get("duration_months") or 0)
            for job in career if isinstance(job, dict)
        ) if isinstance(career, list) else 0
        exp_years = f"{exp_months / 12:.1f}y" if exp_months > 0 else "N/A"
        
        # Extract Skills
        skills = cand.get("skills", [])
        if isinstance(skills, list) and len(skills) > 0:
            if isinstance(skills[0], dict):
                top_skills = [str(s.get("name", "")) for s in skills[:3]]
            else:
                top_skills = [str(s) for s in skills[:3]]
            skills_str = ", ".join(top_skills)
        else:
            skills_str = "None listed"

        formatted_results.append({
            "candidate_id": entry["candidate_id"],
            "rank": str(entry["rank"]),
            "score": f"{entry['composite_score']:.6f}",
            "company": company,
            "experience": exp_years,
            "skills": skills_str,
            "reasoning": entry["reasoning"]
        })
        
    return JSONResponse(content={
        "results": formatted_results,
        "metrics": {
            "runtime_sec": round(elapsed, 2),
            "candidates_scored": len(candidates),
            "honeypots_caught": honeypots,
            "top_score": f"{ranked[0]['composite_score']:.4f}" if ranked else "N/A"
        }
    })

# Mount the static files
webapp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "webapp")
app.mount("/", StaticFiles(directory=webapp_dir, html=True), name="webapp")

if __name__ == "__main__":
    print("🚀 Starting Redrob Ranker Web API at http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
