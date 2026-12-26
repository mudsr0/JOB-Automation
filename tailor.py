import config
from tracker import load_json, save_json
from groq_client import chat
from pdf_builder import build_resume_pdf

SYSTEM = (
    "You are an expert resume writer. You MUST ONLY use facts, employers, numbers, skills, and achievements "
    "that actually appear in the candidate's ORIGINAL CV below. Never invent anything not present in it.\n\n"
    "Task: Rewrite the candidate's ENTIRE resume, tailored specifically for the job description given, "
    "while PRESERVING the same overall section structure as the original CV. Re-order, re-emphasize, and "
    "re-phrase (but never fabricate) content so the most relevant skills/experience for THIS job stand out first.\n\n"
    "Output format — follow EXACTLY, with each section header on its own line starting with '## ':\n"
    "## PROFESSIONAL SUMMARY\n"
    "(3-5 sentences tailored to this job)\n\n"
    "## KEY ACHIEVEMENTS\n"
    "(bullet points, most relevant to this job first)\n\n"
    "## CORE SKILLS\n"
    "(comma or pipe separated skill list, most relevant first)\n\n"
    "## PROFESSIONAL EXPERIENCE\n"
    "(each role as: Title | Company | Dates, then bullet points of real achievements, most relevant first)\n\n"
    "## EDUCATION\n"
    "(as in the original CV)\n\n"
    "After all resume sections, add this exact delimiter on its own line:\n"
    "---COVER LETTER---\n"
    "Then write a short, tailored cover letter (3-4 paragraphs), professional tone, referencing the actual "
    "job title and company if given."
)


def parse_sections(resume_text):
    sections = []
    current_heading = None
    current_lines = []

    for line in resume_text.splitlines():
        if line.strip().startswith("## "):
            if current_heading is not None:
                sections.append((current_heading, current_lines))
            current_heading = line.strip()[3:].strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_heading is not None:
        sections.append((current_heading, current_lines))

    return sections


def run_tailor():
    queue = load_json(config.JOBS_QUEUE_PATH, default={})
    profile = load_json(config.PROFILE_PATH, default={})

    if not config.CV_RAW_PATH.exists():
        print("[tailor] CV text not found — run `python cli.py onboard` first.")
        return
    cv_text = config.CV_RAW_PATH.read_text(encoding="utf-8")

    candidate_name = f"{profile.get('first_name', '')} {profile.get('last_name', '')}".strip() or "Candidate"
    contact_parts = [p for p in [profile.get("email"), profile.get("phone"), profile.get("linkedin_url")] if p]
    contact_line = " | ".join(contact_parts)

    to_tailor = [(job_id, job) for job_id, job in queue.items() if job.get("status") == "scored"]
    total = len(to_tailor)

    if total == 0:
        print("No scored jobs to tailor. Run `python cli.py score` first.")
        return

    tailored_count = 0
    failed_count = 0

    for i, (job_id, job) in enumerate(to_tailor, 1):
        title = job.get("title") or "Unknown title"
        company = job.get("company") or "Unknown company"
        print(f"[{i}/{total}] Tailoring: {title} @ {company} ...", flush=True)

        try:
            user_prompt = (
                f"ORIGINAL CV:\n{cv_text[:6000]}\n\n"
                f"JOB TITLE: {title}\n"
                f"COMPANY: {company}\n"
                f"JOB DESCRIPTION:\n{(job.get('description') or '')[:4000]}\n\n"
                f"Produce the tailored resume and cover letter as instructed."
            )
            raw = chat(SYSTEM, user_prompt)

            if "---COVER LETTER---" in raw:
                resume_text, cover_letter = raw.split("---COVER LETTER---", 1)
            else:
                resume_text, cover_letter = raw, ""

            job_dir = config.OUTPUT_DIR / job_id
            job_dir.mkdir(parents=True, exist_ok=True)

            (job_dir / "resume_tailored.md").write_text(resume_text.strip(), encoding="utf-8")
            (job_dir / "cover_letter.md").write_text(cover_letter.strip(), encoding="utf-8")

            sections = parse_sections(resume_text)
            pdf_path = job_dir / "tailored_resume.pdf"
            build_resume_pdf(pdf_path, candidate_name, contact_line, sections)

            job["status"] = "tailored"
            job["tailored_resume_pdf"] = str(pdf_path)
            tailored_count += 1
            print(f"    -> saved output/{job_id}/tailored_resume.pdf + cover_letter.md", flush=True)

        except Exception as e:
            failed_count += 1
            print(f"[tailor] failed on {title} ({e})", flush=True)
            continue

        save_json(config.JOBS_QUEUE_PATH, queue)

    print(f"\nDone. Tailored: {tailored_count}, failed: {failed_count}.")