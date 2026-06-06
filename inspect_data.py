import json

data_path = r"C:\Users\Lenovo\Downloads\[PUB] India_runs_data_and_ai_challenge\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge\sample_candidates.json"
with open(data_path, "r", encoding="utf-8") as f:
    data = json.load(f)

print(f"Count: {len(data)}")
for c in data[:5]:
    sig = c.get("redrob_signals", {})
    cid = c.get("candidate_id")
    print(f"\n--- {cid} ---")
    print(f"  github_activity_score: {sig.get('github_activity_score')}")
    print(f"  recruiter_response_rate: {sig.get('recruiter_response_rate')}")
    print(f"  profile_completeness: {sig.get('profile_completeness_score')}")
    print(f"  last_active_date: {sig.get('last_active_date')}")
    print(f"  notice_period_days: {sig.get('notice_period_days')}")
    print(f"  open_to_work: {sig.get('open_to_work_flag')}")
    
    # Check title and skills
    profile = c.get("profile", {})
    print(f"  current_title: {profile.get('current_title')}")
    print(f"  years_of_experience: {profile.get('years_of_experience')}")
    skills = c.get("skills", [])
    print(f"  num_skills: {len(skills)}")
    if skills:
        print(f"  first_skills: {[(s['name'], s['proficiency'], s.get('duration_months',0)) for s in skills[:3]]}")
