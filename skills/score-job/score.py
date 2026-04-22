import anthropic
import os
import json
import yaml

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def score_job(job_description: str, profile: dict) -> dict:
    prompt = f"""You are a career advisor analyzing job fit. Analyze the match between this job description and candidate profile.

Return ONLY a valid JSON object with these exact keys:
- "score": integer 0-100
- "category": one of "high_match", "medium_match", "skill_gap", "skip"
- "reasoning": one sentence string explaining the score
- "skill_gaps": list of 2-3 strings (requirements in the JD that are missing or weak in the profile)

Scoring rules — apply strictly in this priority order:

1. WORK AUTHORIZATION (most critical, evaluate first):
   - If the JD says "no sponsorship", "must be authorized to work in the US", "US citizen or permanent resident only",
     or any equivalent, AND the candidate is on F1 visa without active OPT or CPT: deduct 45 points immediately.
   - If the JD explicitly states it sponsors visas (H-1B, OPT, etc.): no penalty.
   - If the JD is silent on authorization: assume neutral, no penalty.

2. SKILLS MATCH (second priority):
   - Identify required technical skills, tools, and languages from the JD.
   - For each critical skill clearly required by the JD that is absent from the candidate's skills: deduct 8-12 points.
   - Partial overlap (related but not exact): deduct 4-6 points.

3. EXPERIENCE LEVEL (third priority):
   - Clear seniority mismatch (e.g., 5+ years required, candidate has 1): deduct 10-20 points.
   - Minor mismatch (e.g., 3 years required, candidate has 2): deduct 5 points.

4. LOCATION / REMOTE (least critical):
   - Role is remote or candidate is flexible: no penalty.
   - Role requires on-site in a city far from candidate with no relocation mentioned: deduct 5 points.

Categories based on final score:
- "high_match":   score >= 70
- "medium_match": score 55-69
- "skill_gap":    score 40-54
- "skip":         score < 40

Important: if score < 40, the skill_gaps list must explain the primary disqualifying reasons (e.g., visa mismatch, missing core skills).

JOB DESCRIPTION:
{job_description}

CANDIDATE PROFILE:
{json.dumps(profile, indent=2)}

Return only the JSON object. No markdown fences, no explanation text."""

    response = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=512,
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

    result = score_job(stripe_jd, test_profile)
    print(json.dumps(result, indent=2))
