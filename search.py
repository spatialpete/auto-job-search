import json
import os
import ssl
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime

SEEN_FILE = "seen_jobs.json"
AUTO_OPEN_BROWSER_LINKS = False  # Set to True if he wants the 24h searches to open in Safari/Chrome

# Keywords tailored to his background (case-insensitive)
REQUIRED_TECH = ["java", "sql"]
ROLE_KEYWORDS = [
    "integration",
    "etl",
    "api",
    "middleware",
    "data engineer",
    "backend",
    "back-end",
    "mulesoft",
    "boomi",
    "kafka",
    "edi",
    "hl7",
    "database",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
}

# Prevents macOS Python SSL certificate verification errors on public feeds
SSL_CONTEXT = ssl._create_unverified_context()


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
    with urllib.request.urlopen(req, timeout=20, context=SSL_CONTEXT) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def matches_profile(title, description):
    blob = f"{title} {description}".lower()
    has_tech = any(tech in blob for tech in REQUIRED_TECH)
    has_role = any(role in blob for role in ROLE_KEYWORDS)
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
            sal_min = job.get("annualSalaryMin")
            sal_max = job.get("annualSalaryMax")
            curr = job.get("salaryCurrency", "")
            salary = f"{sal_min}-{sal_max} {curr}".strip() if sal_min else "Not listed"
            results.append({
                "id": f"jobicy-{job.get('id')}",
                "source": "Jobicy",
                "title": title,
                "company": job.get("companyName", "Unknown"),
                "location": job.get("jobGeo", "Remote"),
                "salary": salary,
                "url": job.get("url", ""),
            })
    return results


def check_himalayas():
    url = "https://himalayas.app"
    data = fetch_json(url)
    results = []
    for job in data.get("jobs", []):
        title = job.get("title", "")
        desc = f"{job.get('excerpt', '')} {job.get('description', '')}"
        if matches_profile(title, desc):
            locs = job.get("locationRestrictions") or ["Worldwide / Remote"]
            results.append({
                "id": f"himalayas-{job.get('guid') or title}",
                "source": "Himalayas",
                "title": title,
                "company": job.get("companyName", "Unknown"),
                "location": ", ".join(locs),
                "salary": "Not listed",
                "url": job.get("applicationLink") or job.get("guid") or "",
            })
    return results


def build_search_links():
    return [
        (
            "Indeed (Last 24h - Remote Integration Java SQL)",
            "https://indeed.com?" + urllib.parse.urlencode({
                "q": "integration engineer java sql",
                "l": "Remote",
                "fromage": "1",
            }),
        ),
        (
            "Indeed (Last 24h - Remote SQL Integration)",
            "https://indeed.com?" + urllib.parse.urlencode({
                "q": "sql integration",
                "l": "Remote",
                "fromage": "1",
            }),
        ),
        (
            "Dice (Last 24h - Remote Java SQL Integration)",
            "https://dice.com?" + urllib.parse.urlencode({
                "q": "integration java sql",
                "filters.workplaceTypes": "Remote",
                "filters.postedDate": "ONE",
            }),
        ),
        (
            "LinkedIn (Last 24h - Remote Integration Engineer)",
            "https://linkedin.com?" + urllib.parse.urlencode({
                "keywords": "integration engineer java sql",
                "f_WT": "2",
                "f_TPR": "r86400",
            }),
        ),
    ]


def main():
    print(f"=== Daily Remote Integration Job Check ({datetime.now().strftime('%Y-%m-%d %H:%M')}) ===\n")
    seen = load_seen()
    all_jobs = []

    for fetcher in (check_remotive, check_jobicy, check_himalayas):
        try:
            found = fetcher()
            all_jobs.extend(found)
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

    links = build_search_links()
    print("\n--- 1-CLICK 24-HOUR BOARD SEARCHES ---")
    for label, link in links:
        print(f"• {label}:\n  {link}")
        if AUTO_OPEN_BROWSER_LINKS:
            webbrowser.open_new_tab(link)


if __name__ == "__main__":
    main()
