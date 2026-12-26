import json
import questionary
from pypdf import PdfReader
from docx import Document
import config


def extract_text(path: str) -> str:
    path = path.strip().strip('"').strip("'")
    if path.lower().endswith(".pdf"):
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if path.lower().endswith(".docx"):
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def run_onboarding():
    print("\n=== Career Agent Setup ===\n")

    first_name = questionary.text("First name:").ask()
    last_name = questionary.text("Last name:").ask()
    email = questionary.text("Email:").ask()
    phone = questionary.text("Phone (with country code):").ask()
    linkedin_url = questionary.text("Your LinkedIn profile URL:").ask()
    resume_file_path = questionary.text(
        "Path to the resume FILE to upload on application forms (.pdf recommended):"
    ).ask()

    cv_path = questionary.text(
        "Path to your CV file for AI scoring/tailoring (.pdf, .docx, or .txt):"
    ).ask()
    try:
        cv_text = extract_text(cv_path)
    except Exception as e:
        print(f"Couldn't read that file ({e}). Paste your CV as plain text instead:")
        cv_text = questionary.text("CV text:").ask()
    config.CV_RAW_PATH.write_text(cv_text, encoding="utf-8")

    target_roles = questionary.text(
        "Target role(s) + seniority (comma-separated):"
    ).ask()

    location_pref = questionary.select(
        "Location/remote preference:",
        choices=["Remote only", "Remote + specific countries", "Open to relocation", "On-site only"],
    ).ask()

    countries = ""
    if location_pref == "Remote + specific countries":
        countries = questionary.text("Which countries?").ask()

    salary_expectation = questionary.text("Salary/rate expectation:").ask()
    work_auth = questionary.text("Work authorization status:").ask()

    platforms = questionary.checkbox(
        "Which platforms should it search?",
        choices=[
            questionary.Choice("Indeed", checked=True),
            questionary.Choice("LinkedIn (discovery + scoring only — no auto-apply, by design)", checked=True),
            questionary.Choice("Glassdoor", checked=True),
            questionary.Choice("ZipRecruiter", checked=True),
            questionary.Choice("Google Jobs", checked=True),
        ],
    ).ask()

    avoid = questionary.text("Anything to explicitly avoid — or leave blank:").ask()

    profile = {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone": phone,
        "linkedin_url": linkedin_url,
        "resume_file_path": resume_file_path,
        "target_roles": [r.strip() for r in target_roles.split(",")],
        "location_preference": location_pref,
        "countries": countries,
        "salary_expectation": salary_expectation,
        "work_authorization": work_auth,
        "platforms": platforms,
        "avoid": avoid,
    }
    config.PROFILE_PATH.write_text(json.dumps(profile, indent=2), encoding="utf-8")
    print("\nSaved. Next: `python cli.py scan`\n")