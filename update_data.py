import json
from src.composite_ranker import rank_candidates
from src.reasoning_generator import generate_all_reasoning

def main():
    try:
        with open(r'C:\Users\Lenovo\Documents\New project\redrob_test_data\candidates.jsonl', 'r', encoding='utf-8') as f:
            cands = json.load(f)
            if isinstance(cands, dict):
                cands = [cands]
    except json.JSONDecodeError:
        with open(r'C:\Users\Lenovo\Documents\New project\redrob_test_data\candidates.jsonl', 'r', encoding='utf-8') as f:
            cands = [json.loads(line) for line in f if line.strip()]

    ranked = rank_candidates(cands, top_n=100)
    ranked = generate_all_reasoning(ranked)
    
    res = []
    for e in ranked:
        cand = e["candidate"]
        experiences = cand.get("experience") or []
        current = next((e for e in experiences if e.get("is_current")), None)
        current = current or experiences[0] if experiences else {}
        company = current.get("company", "Unknown")
        
        exp_years_val = cand.get("total_experience_years", "N/A")
        exp_years = f"{exp_years_val}y" if exp_years_val != "N/A" else "N/A"
        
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
