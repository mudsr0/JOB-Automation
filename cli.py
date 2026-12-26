import argparse
import config
from onboarding import run_onboarding
from discover import run_scan
from score import run_score
from tailor import run_tailor
from apply import run_apply
from tracker import print_status

COMMANDS = {
    "onboard": run_onboarding,
    "scan": run_scan,
    "score": run_score,
    "tailor": run_tailor,
    "apply": run_apply,
    "status": lambda: print_status(config.JOBS_QUEUE_PATH),
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=COMMANDS.keys())
    args = parser.parse_args()
    COMMANDS[args.command]()