"""Checks the agent on failures with a known cause. This calls the real API and costs money.

Usage: python evals/run_eval.py             investigate and score
       python evals/run_eval.py --dry-run   only create the failures, free
"""
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
SHOP = HERE / "shop"
sys.path.insert(0, str(HERE.parent))

import anthropic  # noqa: E402

from agent import investigate  # noqa: E402
from failures import load_failures  # noqa: E402
from report import build_report  # noqa: E402

LABELS = json.loads((HERE / "labels.json").read_text())


def collect_failures():
    """Runs the shop tests until each one has failed. Flaky tests may need a few runs."""
    found = {}
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "results.xml"
        command = [sys.executable, "-m", "pytest", "-q", f"--junitxml={report}"]
        for _ in range(30):
            subprocess.run(command, cwd=SHOP, capture_output=True)
            for failure in load_failures(report, SHOP):
                found.setdefault(failure.test_id.split("::")[-1], failure)
            if found.keys() == LABELS.keys():
                return found
    sys.exit(f"These tests never failed: {LABELS.keys() - found.keys()}")


def main():
    failures = collect_failures()
    if "--dry-run" in sys.argv:
        for name, failure in failures.items():
            print(f"{name}: {failure.error.strip().splitlines()[-1]}")
        return

    client = anthropic.Anthropic()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda name: investigate(client, failures[name], SHOP), LABELS))

    correct = 0
    for (name, label), result in zip(LABELS.items(), results):
        answer = result.verdict.category if result.verdict else result.problem
        correct += answer == label
        mark = "OK  " if answer == label else "MISS"
        print(f"{mark} {name}: expected {label}, got {answer} ({result.steps} steps, ${result.cost:.3f})")

    print(f"\n{correct}/{len(LABELS)} correct, ${sum(r.cost for r in results):.2f}")
    (HERE / "last_report.md").write_text(build_report(results))
    sys.exit(correct < len(LABELS))


if __name__ == "__main__":
    main()
