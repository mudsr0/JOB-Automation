import config
from playwright.sync_api import sync_playwright
from tracker import load_json, save_json

SUBMIT_SELECTORS = [
    "button[type='submit']",
    "button:has-text('Submit application')",
    "button:has-text('Submit Application')",
    "button:has-text('Submit')",
    "input[type='submit']",
]


def fill_greenhouse_or_lever(page, profile, resume_path):
    if page.locator("input#first_name").count():
        page.fill("input#first_name", profile.get("first_name", ""))
    if page.locator("input#last_name").count():
        page.fill("input#last_name", profile.get("last_name", ""))
    if page.locator("input#email").count():
        page.fill("input#email", profile.get("email", ""))
    if page.locator("input#phone").count():
        page.fill("input#phone", profile.get("phone", ""))

    if resume_path:
        file_input = page.locator("input[type='file']").first
        if file_input.count():
            try:
                file_input.set_input_files(resume_path)
            except Exception as e:
                print(f"[apply] resume upload failed: {e}")


def try_submit(page):
    """Click a submit button if a recognizable one exists. Returns True if clicked."""
    for selector in SUBMIT_SELECTORS:
        locator = page.locator(selector).first
        if locator.count() and locator.is_visible():
            locator.click()
            page.wait_for_timeout(2000)
            return True
    return False


def run_apply():
    queue = load_json(config.JOBS_QUEUE_PATH, default={})
    profile = load_json(config.PROFILE_PATH, default={})

    to_apply = [(jid, job) for jid, job in queue.items() if job.get("status") == "tailored"]
    total = len(to_apply)

    if total == 0:
        print("No tailored jobs ready to apply. Run `python cli.py tailor` first.")
        return

    print(
        "LIVE SUBMIT MODE: Greenhouse/Lever applications WILL be submitted automatically. "
        "Everything else stays manual_review_only.\n"
    )

    submitted_count = 0
    manual_count = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for i, (jid, job) in enumerate(to_apply, 1):
            title = job.get("title") or "Unknown title"
            company = job.get("company") or "Unknown company"
            print(f"[{i}/{total}] Applying: {title} @ {company} ...", flush=True)

            site = (job.get("site") or "").lower()
            job_dir = config.OUTPUT_DIR / jid
            job_dir.mkdir(parents=True, exist_ok=True)

            if "linkedin" in site:
                job["status"] = "manual_review_only"
                job["note"] = "LinkedIn is discovery-only - apply manually via job_url."
                manual_count += 1
                print("    -> LinkedIn, manual review only", flush=True)
                save_json(config.JOBS_QUEUE_PATH, queue)
                continue

            resume_path = job.get("tailored_resume_pdf") or profile.get("resume_file_path", "")

            try:
                page.goto(job.get("job_url", ""), timeout=30000)

                if "greenhouse" in page.url or "lever.co" in page.url:
                    fill_greenhouse_or_lever(page, profile, resume_path)
                    page.screenshot(path=str(job_dir / "pre_submit_screenshot.png"))

                    if try_submit(page):
                        page.screenshot(path=str(job_dir / "post_submit_screenshot.png"))
                        job["status"] = "submitted"
                        submitted_count += 1
                        print("    -> submitted", flush=True)
                    else:
                        job["status"] = "ready_for_review"
                        job["note"] = "Form filled but no submit button found - review manually."
                        manual_count += 1
                        print("    -> filled, no submit button found, needs manual review", flush=True)
                else:
                    job["status"] = "manual_review_only"
                    job["note"] = "Unrecognized ATS - no generic filler yet."
                    manual_count += 1
                    print("    -> unrecognized ATS, manual review only", flush=True)

            except Exception as e:
                job["status"] = "manual_review_only"
                job["note"] = f"Couldn't auto-fill: {e}"
                manual_count += 1
                print(f"    -> error, manual review only ({e})", flush=True)

            save_json(config.JOBS_QUEUE_PATH, queue)

        browser.close()

    print(f"\nDone. Submitted: {submitted_count}, needs manual review: {manual_count}.")