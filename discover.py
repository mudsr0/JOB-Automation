import hashlib
from jobspy import scrape_jobs
import config
from tracker import load_json, save_json

PLATFORM_MAP = {
    "Indeed": "indeed",
    "Glassdoor": "glassdoor",
    "ZipRecruiter": "zip_recruiter",
    "Google Jobs": "google",
    "LinkedIn (discovery + scoring only — no auto-apply, by design)": "linkedin",
}


def job_id(row) -> str:
    raw = f"{row.get('site')}|{row.get('job_url')}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def run_scan():
    profile = load_json(config.PROFILE_PATH, default={})
    if not profile:
        print("No profile found. Run `python cli.py onboard` first.")
        return

    queue = load_json(config.JOBS_QUEUE_PATH, default={})
    sites = [PLATFORM_MAP[p] for p in profile.get("platforms", []) if p in PLATFORM_MAP]
    location = profile.get("countries") or "Remote"

    new_count = 0
    for role in profile.get("target_roles", []):
        try:
            df = scrape_jobs(
                site_name=sites,
                search_term=role,
                location=location,
                is_remote=profile.get("location_preference") == "Remote only",
                results_wanted=25,
                hours_old=72,
                country_indeed=config.INDEED_COUNTRY,
            )
        except Exception as e:
            print(f"[discover] scrape failed for '{role}': {e}")
            continue

        for _, row in df.iterrows():
            jid = job_id(row)
            if jid in queue:
                continue
            queue[jid] = {
                "id": jid,
                "site": row.get("site"),
                "title": row.get("title"),
                "company": row.get("company"),
                "location": row.get("location"),
                "job_url": row.get("job_url"),
                "description": row.get("description"),
                "status": "new",
            }
            new_count += 1

    save_json(config.JOBS_QUEUE_PATH, queue)
    print(f"Scan done. {new_count} new jobs added.")