import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

PROFILE_PATH = DATA_DIR / "profile.json"
CV_RAW_PATH = DATA_DIR / "cv_raw.txt"
JOBS_QUEUE_PATH = DATA_DIR / "jobs_queue.json"
APPLICATIONS_PATH = DATA_DIR / "applications.json"

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

SHAGUFTA_FALLBACK_URL = os.getenv("SHAGUFTA_FALLBACK_URL", "")
SHAGUFTA_FALLBACK_MODEL = os.getenv("SHAGUFTA_FALLBACK_MODEL", "qwen3.5-9b")

INDEED_COUNTRY = os.getenv("INDEED_COUNTRY", "Pakistan")
MIN_FIT_SCORE = 7