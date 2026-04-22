import anthropic
import json
import yaml
import os

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are an expert resume writer and career coach.

Your job is to tailor a candidate's resume to a specific job description.

Rules you must follow:
- Optimize aggressively for the JD keywords: mirror the exact language, verbs, and phrases used in the JD wherever truthful
- Never invent metrics, tools, projects, or responsibilities the candidate did not claim in their profile
- Preserve the candidate's writing voice — rewrite, don't replace
- Only include skills actually listed in the candidate's profile
- Return ONLY valid JSON with no markdown fences, no code blocks, and no extra text before or after"""


def tailor_resume(job_description: str, profile: dict) -> dict:
    prompt = f"""Tailor this candidate's resume for the job description below.

Return a JSON object with EXACTLY these keys:
- "full_name": string
- "email": string
- "phone": string
- "summary": 2-3 sentence professional summary tailored to this specific JD (use JD keywords)
- "experience": list of dicts, each with:
    - "company": string
    - "title": string
    - "dates": string
    - "bullets": list of 3-5 strings — rewritten to mirror JD language while staying truthful
- "skills": dict with these keys (include only skills present in the candidate's profile that are relevant to the JD):
    - "languages": list of strings
    - "frameworks": list of strings
    - "databases": list of strings
    - "tools": list of strings
- "education": list of dicts with:
    - "institution": string
    - "degree": string
    - "dates": string
- "changes_made": list of strings — each entry explains one rewrite decision (what was changed and why it matches the JD)

Constraints:
- Rewrite 3-5 experience bullets across all roles to incorporate JD keywords
- Do not fabricate any metric, technology, or responsibility not in the candidate profile
- If a profile field is missing (e.g. phone, email), use an empty string — do not invent it
- The skills dict must contain only lists; if a category has no relevant skills, use an empty list

JOB DESCRIPTION:
{job_description}

CANDIDATE PROFILE:
{json.dumps(profile, indent=2)}"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    text = response.content[0].text.strip()

    if text.startswith("```json"):
        text = text[len("```json"):].strip()
        text = text.rstrip("`").strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()
        text = text.rstrip("`").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        print(f"[DEBUG] Raw response text:\n{text}")
        raise


if __name__ == "__main__":
    # Hardcoded test profile (profiles/nikhil/profile.yaml does not exist yet)
    test_profile = {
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

    # Real Stripe job description (Software Engineer, Payments Platform)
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

    result = tailor_resume(stripe_jd, test_profile)
    print(json.dumps(result, indent=2))
