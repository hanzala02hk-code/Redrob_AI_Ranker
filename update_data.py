import json
from src.composite_ranker import rank_candidates
from src.reasoning_generator import generate_all_reasoning

def main():
    try:
        with open('data/sample_candidates.json', 'r', encoding='utf-8') as f:
            cands = json.load(f)
            if isinstance(cands, dict):
                cands = [cands]
    except json.JSONDecodeError:
        with open('data/sample_candidates.json', 'r', encoding='utf-8') as f:
            cands = [json.loads(line) for line in f if line.strip()]

    ranked = rank_candidates(cands, top_n=100)
    ranked = generate_all_reasoning(ranked)
    
    res = []
    for e in ranked:
        cand = e["candidate"]
        career = cand.get("career_history", [])
        company = career[0].get("company", "Unknown") if career else "Unknown"
        
        exp_months = sum(job.get("duration_months", 0) for job in career if isinstance(job, dict))
        exp_years = f"{exp_months / 12:.1f}y"
        
        skills = cand.get("skills", [])
        if skills and isinstance(skills[0], dict):
            top_skills = [s.get("name", "") for s in skills[:3]]
        else:
            top_skills = skills[:3]
            
        res.append({
            "candidate_id": e["candidate_id"],
            "rank": str(e["rank"]),
            "score": f"{e['composite_score']:.6f}",
            "company": company,
            "experience": exp_years,
            "skills": ", ".join(top_skills),
            "reasoning": e["reasoning"]
        })
        
    with open('webapp/data.js', 'w', encoding='utf-8') as f:
        f.write('const candidatesData = ' + json.dumps(res) + ';')

if __name__ == '__main__':
    main()
