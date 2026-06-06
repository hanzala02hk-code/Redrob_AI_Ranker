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

from src.baseline_ranker import rank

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

    # Detect honeypots and run ranking via baseline ranker
    ranked = rank(candidates)
    honeypots = sum(1 for c in candidates if c.get("is_honeypot"))
    
    elapsed = time.perf_counter() - start_time
    
    formatted_results = []
    for entry in ranked:
        formatted_results.append({
            "candidate_id": entry["candidate_id"],
            "rank": str(entry["rank"]),
            "score": f"{entry['score']:.6f}",
            "company": entry["company"],
            "experience": f"{entry['experience_years']}y",
            "skills": ", ".join(entry["top_skills"]),
            "reasoning": entry["reasoning"]
        })
        
    return JSONResponse(content={
        "results": formatted_results,
        "metrics": {
            "runtime_sec": round(elapsed, 2),
            "candidates_scored": len(candidates),
            "honeypots_caught": honeypots,
            "top_score": f"{ranked[0]['score']:.4f}" if ranked else "N/A"
        }
    })

# Mount the static files
webapp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "webapp")
app.mount("/", StaticFiles(directory=webapp_dir, html=True), name="webapp")

if __name__ == "__main__":
    print("🚀 Starting Redrob Ranker Web API at http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
