import json
import os
import urllib.parse
import urllib.request
from datetime import datetime

SEEN_FILE = "seen_jobs.json"

# Keywords tailored to his background (case-insensitive)
REQUIRED_TECH = ["java", "sql"]
ROLE_KEYWORDS = [
    "integration",
    "etl",
    "api",
    "middleware",
    "data engineer",
    "backend",
    "mulesoft",
    "boomi",
    "kafka",
    "edi",
    "hl7",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PersonalJobSearchHelper/1.0)"
}


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()


def save_seen(seen_ids):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen_ids), f, indent=2)


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def matches_profile(title, description):
    blob = f"{title} {description}".lower()
    has_tech = any(tech in blob for tech in REQUIRED_TECH)
    has_role = any(role in blob for role in ROLE_KEYWORDS)
    # Require at least one core tech (Java or SQL) AND an integration/backend signal
    return has_tech and has_role


def check_remotive():
    url = "https://remotive.com"
    data = fetch_json(url)
    results = []
    for job in data.get("jobs", []):
        title = job.get("title", "")
        desc = job.get("description", "")
        if matches_profile(title, desc):
            results.append({
                "id": f"remotive-{job.get('id')}",
                "source": "Remotive",
                "title": title,
                "company": job.get("company_name", "Unknown"),
                "location": job.get("candidate_required_location", "Remote"),
                "salary": job.get("salary") or "Not listed",
                "url": job.get("url", ""),
            })
    return results


def check_jobicy():
    url = "https://jobicy.com"
    data = fetch_json(url)
    results = []
    for job in data.get("jobs", []):
        title = job.get("jobTitle", "")
        desc = f"{job.get('jobExcerpt', '')} {job.get('jobDescription', '')}"
        if matches_profile(title, desc):
            results.append({
                "id": f"jobicy-{job.get('id')}",
                "source": "Jobicy",
                "title": title,
                "company": job.get("companyName", "Unknown"),
                "location": job.get("jobGeo", "Remote"),
                "salary": (
                    f"{job.get('annualSalaryMin')}-{job.get('annualSalaryMax')} {job.get('salaryCurrency', '')}".strip()
                    if job.get("annualSalaryMin")
                    else "Not listed"
                ),
                "url": job.get("url", ""),
            })
    return results


def print_daily_search_links():
    queries = [
        ("Indeed (24h Remote Integration Java SQL)", "https://indeed.com"),
        ("Indeed (24h Remote SQL Integration)", "https://indeed.com"),
        ("Dice (24h Remote Java SQL)", "https://dice.com"),
        ("LinkedIn (24h Remote Integration Engineer)", "https://linkedin.com"),
    ]
    print("\n--- 1-CLICK 24-HOUR BOARD SEARCHES (OPEN IN BROWSER) ---")
    for label, link in queries:
        print(f"• {label}:\n  {link}")


def main():
    print(f"=== Daily Remote Integration Job Check ({datetime.now().strftime('%Y-%m-%d %H:%M')}) ===\n")
    seen = load_seen()
    all_jobs = []

    for fetcher in (check_remotive, check_jobicy):
        try:
            all_jobs.extend(fetcher())
        except Exception as e:
            print(f"[Warning] Feed error in {fetcher.__name__}: {e}")

    new_jobs = [j for j in all_jobs if j["id"] not in seen]

    if not new_jobs:
        print("No brand-new API feed matches since your last run.")
    else:
        print(f"Found {len(new_jobs)} NEW matching remote role(s):\n")
        for job in new_jobs:
            print(f"[{job['source']}] {job['title']} — {job['company']}")
            print(f"   Location: {job['location']} | Salary: {job['salary']}")
            print(f"   Link:     {job['url']}\n")
            seen.add(job["id"])

    save_seen(seen)
    print_daily_search_links()


if __name__ == "__main__":
    main()
