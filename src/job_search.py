import re
import httpx
from concurrent.futures import ThreadPoolExecutor, as_completed

GREENHOUSE_COMPANIES = [
    "stripe", "airbnb", "databricks", "figma", "ramp", "mercury",
    "vercel", "openai", "canva", "plaid", "instacart", "doordash",
    "affirm", "coinbase", "twilio", "hashicorp", "mongodb", "elastic",
    "confluent", "snowflake",
]

LEVER_COMPANIES = [
    "anthropic", "airtable", "retool", "brex", "checkr",
    "gusto", "lattice", "carta", "benchling", "anduril",
]

NO_SPONSORSHIP_PHRASES = [
    "no sponsorship",
    "not sponsor",
    "not able to sponsor",
    "unable to sponsor",
    "cannot sponsor",
    "without sponsorship",
    "not provide sponsorship",
    "sponsorship is not available",
    "visa sponsorship is not",
    "does not offer sponsorship",
    "not offer visa",
]

CITIZENSHIP_PHRASES = [
    "must be a us citizen",
    "must be a u.s. citizen",
    "us citizens only",
    "u.s. citizens only",
    "active secret clearance",
    "active top secret",
    "ts/sci",
    "security clearance required",
    "citizenship is required",
    "requires us citizenship",
]


def _strip_html(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"&[a-zA-Z]+;", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _matches_role(title: str, target_roles: list) -> bool:
    title_lower = title.lower()
    for role in target_roles:
        for word in role.lower().split():
            if len(word) > 3 and word in title_lower:
                return True
    return False


def _matches_location(job_location: str, target_locations: list) -> bool:
    loc_lower = (job_location or "").lower()
    for loc in target_locations:
        loc_key = loc.lower()
        if loc_key == "remote":
            if "remote" in loc_lower or not loc_lower.strip():
                return True
        elif loc_key == "united states":
            if any(kw in loc_lower for kw in ["united states", "remote", "u.s.", " us,", "(us)"]):
                return True
        else:
            if loc_key in loc_lower:
                return True
    return False


def _fetch_greenhouse_listing(company: str) -> list[dict]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
    try:
        r = httpx.get(url, timeout=10, follow_redirects=True)
        r.raise_for_status()
        return [
            {
                "_id": j.get("id"),
                "_slug": company,
                "company": company.replace("-", " ").title(),
                "title": j.get("title", ""),
                "location": (j.get("location") or {}).get("name", ""),
                "url": j.get("absolute_url", ""),
                "description": "",
                "source": "greenhouse",
                "posted_date": j.get("updated_at", ""),
            }
            for j in r.json().get("jobs", [])
        ]
    except Exception:
        return []


def _fetch_greenhouse_description(slug: str, job_id: int) -> str:
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{job_id}"
    try:
        r = httpx.get(url, timeout=10, follow_redirects=True)
        r.raise_for_status()
        content = r.json().get("content", "")
        return _strip_html(content)[:3000]
    except Exception:
        return ""


def _fetch_lever_listing(company: str) -> list[dict]:
    url = f"https://api.lever.co/v0/postings/{company}"
    try:
        r = httpx.get(url, timeout=10, follow_redirects=True)
        r.raise_for_status()
        results = []
        for j in r.json():
            plain = j.get("descriptionPlain", "") or ""
            html = j.get("description", "") or ""
            description = plain if plain else _strip_html(html)
            for block in (j.get("additionalPlain") or []):
                description += "\n" + block
            results.append({
                "company": company.replace("-", " ").title(),
                "title": j.get("text", ""),
                "location": (j.get("categories") or {}).get("location", ""),
                "url": j.get("hostedUrl", ""),
                "description": description[:3000],
                "source": "lever",
                "posted_date": "",
            })
        return results
    except Exception:
        return []


def search_jobs(profile: dict) -> list[dict]:
    target_roles = profile.get("target_roles") or []
    target_locations = profile.get("locations") or []
    filter_no_sponsorship = profile.get("filter_no_sponsorship", True)
    filter_citizenship_only = profile.get("filter_citizenship_only", False)

    # Fetch all listings in parallel
    all_listings: list[dict] = []
    with ThreadPoolExecutor(max_workers=15) as ex:
        futs = (
            [ex.submit(_fetch_greenhouse_listing, c) for c in GREENHOUSE_COMPANIES]
            + [ex.submit(_fetch_lever_listing, c) for c in LEVER_COMPANIES]
        )
        for fut in as_completed(futs):
            all_listings.extend(fut.result())

    print(f"[job_search] Fetched {len(all_listings)} total listings from {len(GREENHOUSE_COMPANIES) + len(LEVER_COMPANIES)} companies")

    # Filter by role and location
    if target_roles:
        all_listings = [j for j in all_listings if _matches_role(j["title"], target_roles)]
    if target_locations:
        all_listings = [j for j in all_listings if _matches_location(j["location"], target_locations)]

    print(f"[job_search] {len(all_listings)} listings after role/location filter")

    # Fetch descriptions for Greenhouse jobs in parallel
    greenhouse_jobs = [j for j in all_listings if j["source"] == "greenhouse" and j.get("_id")]
    if greenhouse_jobs:
        with ThreadPoolExecutor(max_workers=10) as ex:
            fut_map = {
                ex.submit(_fetch_greenhouse_description, j["_slug"], j["_id"]): j
                for j in greenhouse_jobs
            }
            for fut, job in fut_map.items():
                try:
                    job["description"] = fut.result()
                except Exception:
                    job["description"] = ""

    # Apply sponsorship text filters
    if filter_no_sponsorship:
        before = len(all_listings)
        all_listings = [
            j for j in all_listings
            if not any(phrase in (j.get("description") or "").lower() for phrase in NO_SPONSORSHIP_PHRASES)
        ]
        print(f"[job_search] Sponsorship filter removed {before - len(all_listings)} listings")

    if filter_citizenship_only:
        before = len(all_listings)
        all_listings = [
            j for j in all_listings
            if not any(phrase in (j.get("description") or "").lower() for phrase in CITIZENSHIP_PHRASES)
        ]
        print(f"[job_search] Citizenship filter removed {before - len(all_listings)} listings")

    # Clean internal fields
    for j in all_listings:
        j.pop("_id", None)
        j.pop("_slug", None)

    return all_listings
