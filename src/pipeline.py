import sys
import os
import json
import yaml
import importlib.util
from concurrent.futures import ThreadPoolExecutor, as_completed

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# skills/score-job and skills/tailor-resume use hyphens, which Python can't
# import via dot notation. Load them by file path instead.
def _load_module(name: str, rel_path: str):
    abs_path = os.path.join(PROJECT_ROOT, rel_path)
    spec = importlib.util.spec_from_file_location(name, abs_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

_score_mod = _load_module("score", os.path.join("skills", "score-job", "score.py"))
_tailor_mod = _load_module("tailor", os.path.join("skills", "tailor-resume", "tailor.py"))

score_job = _score_mod.score_job
tailor_resume = _tailor_mod.tailor_resume


def load_profile(username: str) -> dict:
    profile_path = os.path.join(PROJECT_ROOT, "profiles", username, "profile.yaml")
    if not os.path.exists(profile_path):
        raise FileNotFoundError(
            f"Profile not found for user '{username}': {profile_path}"
        )
    with open(profile_path, "r") as f:
        return yaml.safe_load(f)


def run_pipeline(job_description: str, username: str) -> dict:
    profile = load_profile(username)

    print(f"[pipeline] Loaded profile for '{username}'")
    print("[pipeline] Scoring job match...")

    score_result = score_job(job_description, profile)

    print(f"[pipeline] Score: {score_result.get('score')} "
          f"({score_result.get('category')}) — {score_result.get('reasoning')}")

    score = score_result.get("score", 0)

    if score >= 55:
        print("[pipeline] Score >= 55 — tailoring resume...")
        tailor_result = tailor_resume(job_description, profile)
        status = "tailored"
    else:
        tailor_result = None
        status = "Score too low to tailor"
        print(f"[pipeline] {status} (score={score})")

    return {
        "score_result": score_result,
        "tailor_result": tailor_result,
        "status": status,
    }


def find_and_match_jobs(username: str) -> dict:
    from src.job_search import search_jobs

    profile = load_profile(username)
    print(f"[pipeline] Loaded profile for '{username}'")

    jobs = search_jobs(profile)
    total_searched = len(jobs)
    print(f"[pipeline] Scoring {total_searched} jobs...")

    def score_one(job):
        try:
            description = job.get("description") or f"{job['title']} at {job['company']} ({job['location']})"
            result = score_job(description, profile)
            return job, result
        except Exception as e:
            print(f"[pipeline] Score failed: {job.get('title')} at {job.get('company')}: {e}")
            return job, None

    scored = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(score_one, job) for job in jobs]
        for fut in as_completed(futs):
            job, score_result = fut.result()
            if score_result and score_result.get("score", 0) >= 55:
                scored.append({
                    "job": job,
                    "score": score_result["score"],
                    "category": score_result.get("category", ""),
                    "reasoning": score_result.get("reasoning", ""),
                    "skill_gaps": score_result.get("skill_gaps", []),
                    "tailored_resume": None,
                })

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[:10]
    jobs_above_threshold = len(scored)

    print(f"[pipeline] {jobs_above_threshold} jobs above threshold — tailoring top {len(top)}")

    def tailor_one(entry):
        job = entry["job"]
        try:
            description = job.get("description") or f"{job['title']} at {job['company']} ({job['location']})"
            entry["tailored_resume"] = tailor_resume(description, profile)
        except Exception as e:
            print(f"[pipeline] Tailor failed: {job.get('title')} at {job.get('company')}: {e}")
        return entry

    with ThreadPoolExecutor(max_workers=5) as ex:
        top = list(ex.map(tailor_one, top))

    return {
        "total_jobs_searched": total_searched,
        "jobs_above_threshold": jobs_above_threshold,
        "matches": top,
    }


if __name__ == "__main__":
    stripe_jd = """
Software Engineer, Payments Platform
Stripe — San Francisco, CA (Hybrid) | Full-time

About the role:
Stripe's Payments Platform team builds the core infrastructure that processes hundreds of billions of dollars annually across our global payment network. We're looking for a software engineer to help us scale our distributed systems and improve reliability, latency, and developer experience for Stripe's payments APIs.

What you'll do:
- Design, build, and operate large-scale distributed systems that handle millions of transactions per second
- Collaborate with product, design, and data teams to build features used by millions of businesses
- Improve the reliability, scalability, and observability of our payments infrastructure
- Write clear, well-tested code primarily in Ruby and Java; contribute to platform-wide tooling in Go
- Participate in on-call rotations and drive incident postmortems

Who you are:
- 3+ years of professional software engineering experience
- Strong proficiency in at least one of: Java, Go, or Ruby (production experience preferred)
- Experience designing and operating distributed systems at scale
- Solid understanding of databases — schema design, query optimization, transactions
- Excellent communication skills; able to drive technical decisions across teams
- BS/MS in Computer Science or equivalent practical experience

Nice to have:
- Experience with payments, financial systems, or high-compliance environments
- Familiarity with Kafka, Kubernetes, or large-scale data pipelines
- Prior experience at a high-growth fintech or infrastructure company

Compensation: $170,000 – $220,000 base salary + equity + benefits

Work authorization: We are unable to sponsor or take over sponsorship of an employment visa at this time. Applicants must be authorized to work in the United States.
"""

    FALLBACK_PROFILE = {
        "name": "Nikhil Gudladona",
        "visa_status": "F1 (no OPT active)",
        "location": "Austin, TX",
        "experience_years": 2,
        "education": "MS Computer Science, UT Austin (in progress)",
        "skills": [
            "Python", "FastAPI", "SQL", "PostgreSQL", "REST APIs",
            "Docker", "Git", "pandas", "scikit-learn", "LLM APIs"
        ],
        "preferred_roles": ["Backend Engineer", "ML Engineer", "Data Engineer"],
        "remote_ok": True,
        "email": "nikhil@example.com",
        "phone": "512-555-0100",
        "experience": [
            {
                "company": "UT Austin Research Lab",
                "title": "Graduate Research Assistant",
                "dates": "Jan 2024 – Present",
                "bullets": [
                    "Built a FastAPI service to serve ML model predictions with sub-100ms p99 latency",
                    "Designed PostgreSQL schema for storing experiment metadata across 10k+ runs",
                    "Containerized the pipeline with Docker, reducing environment setup time by 80%",
                    "Integrated LLM APIs (OpenAI, Anthropic) to automate literature review workflows",
                ]
            },
            {
                "company": "Infosys",
                "title": "Software Engineer",
                "dates": "Jul 2022 – Jul 2023",
                "bullets": [
                    "Developed REST APIs in Python (FastAPI) for an internal reporting platform serving 500+ users",
                    "Optimized slow SQL queries on PostgreSQL, reducing dashboard load time from 8s to 1.2s",
                    "Wrote unit and integration tests achieving 90% code coverage",
                    "Collaborated with cross-functional teams to deliver features on a 2-week sprint cycle",
                ]
            }
        ]
    }

    username = "test_user"

    profile_path = os.path.join(PROJECT_ROOT, "profiles", username, "profile.yaml")
    if not os.path.exists(profile_path):
        print(f"[pipeline] profiles/{username}/profile.yaml not found — using hardcoded fallback profile")

        def load_profile(u):  # noqa: F811
            return FALLBACK_PROFILE

    result = run_pipeline(stripe_jd, username)
    print("\n--- Final result ---")
    print(json.dumps(result, indent=2))
