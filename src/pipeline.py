import sys
import os
import json
import yaml
import importlib.util

# Add project root to sys.path for any future direct imports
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

    # Hardcoded fallback profile used when profiles/test_user/profile.yaml doesn't exist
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

    # Monkey-patch load_profile for the test_user fallback so the rest of
    # run_pipeline works unchanged
    profile_path = os.path.join(PROJECT_ROOT, "profiles", username, "profile.yaml")
    if not os.path.exists(profile_path):
        print(f"[pipeline] profiles/{username}/profile.yaml not found — using hardcoded fallback profile")

        # Temporarily override load_profile in this module's scope
        def load_profile(u):  # noqa: F811
            return FALLBACK_PROFILE

    result = run_pipeline(stripe_jd, username)
    print("\n--- Final result ---")
    print(json.dumps(result, indent=2))
