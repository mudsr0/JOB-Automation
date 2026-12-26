import json
from pathlib import Path


def load_json(path, default=None):
    path = Path(path)
    if default is None:
        default = {}
    if not path.exists():
        return default
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return default
    return json.loads(text)


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def print_status(queue_path):
    jobs = load_json(queue_path, default={})

    if not jobs:
        print("No jobs in queue yet. Run `python cli.py scan` first.")
        return

    counts = {}
    for job in jobs.values():
        status = job.get("status", "unknown")
        counts[status] = counts.get(status, 0) + 1

    total = len(jobs)
    print(f"\n=== Job Queue Status ({total} total) ===")
    for status, count in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {status:25s} {count}")
    print()