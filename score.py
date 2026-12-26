import config
from tracker import load_json, save_json
from groq_client import chat_json

SYSTEM = (
    "You are an expert recruiter evaluating fit between a candidate's CV and a job description. "
    "Respond ONLY with valid JSON in this exact format: "
    '{"score": <integer 1-10>, "reason": "<one sentence explanation>"}'
)


def run_score():
    queue = load_json(config.JOBS_QUEUE_PATH, default={})
    cv_text = ""
    try:
        with open(config.CV_RAW_PATH, "r", encoding="utf-8") as f:
            cv_text = f.read()
    except FileNotFoundError:
        print("[score] CV text not found — run `python cli.py onboard` first.")
        return

    new_jobs = [(job_id, job) for job_id, job in queue.items() if job.get("status") == "new"]
    total = len(new_jobs)

    if total == 0:
        print("No new jobs to score. Run `python cli.py scan` first.")
        return

    scored_count = 0
    skipped_count = 0
    failed_count = 0

    for i, (job_id, job) in enumerate(new_jobs, 1):
        title = job.get("title") or "Unknown title"
        print(f"[{i}/{total}] Scoring: {title} ...", flush=True)

        try:
            user_prompt = (
                f"CANDIDATE CV:\n{cv_text[:4000]}\n\n"
                f"JOB TITLE: {title}\n"
                f"JOB DESCRIPTION:\n{(job.get('description') or '')[:4000]}"
            )
            result = chat_json(SYSTEM, user_prompt)
            score = int(result.get("score", 0))
            reason = result.get("reason", "")

            job["fit_score"] = score
            job["fit_reason"] = reason

            if score >= config.MIN_FIT_SCORE:
                job["status"] = "scored"
                scored_count += 1
                print(f"    -> score {score}/10, kept", flush=True)
            else:
                job["status"] = "skipped_low_score"
                skipped_count += 1
                print(f"    -> score {score}/10, skipped (below threshold)", flush=True)

        except Exception as e:
            failed_count += 1
            print(f"[score] failed on {title} ({e})", flush=True)
            continue

        # Save progress after every job, so a crash/interrupt doesn't lose completed work
        save_json(config.JOBS_QUEUE_PATH, queue)

    print(f"\nDone. Scored: {scored_count}, skipped: {skipped_count}, failed: {failed_count}.")