"""The tools the agent can use. They only read files and rerun the failed test."""
import os
import subprocess
import sys
from pathlib import Path

from anthropic import beta_tool

MAX_FILE_CHARS = 20000
SKIP_FOLDERS = {"node_modules", "__pycache__", "allure-results", "allure-report", "test-results"}
SECRETS = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"}


def is_allowed(path, root):
    """Only files inside the project, and no hidden files such as .env or .git."""
    if not path.is_relative_to(root):
        return False
    parts = path.relative_to(root).parts
    return not any(part.startswith(".") or part in SKIP_FOLDERS for part in parts)


def build_tools(root, test_id, rerun_args=(), reruns=3):
    root = Path(root).resolve()

    @beta_tool
    def list_files() -> str:
        """List all the files in the project."""
        files = [p for p in sorted(root.rglob("*")) if p.is_file() and is_allowed(p.resolve(), root)]
        return "\n".join(str(p.relative_to(root)) for p in files)

    @beta_tool
    def read_file(path: str) -> str:
        """Read one text file from the project.

        Args:
            path: Path relative to the project root, for example tests/test_login.py
        """
        file = (root / path).resolve()
        if not is_allowed(file, root):
            return "Error: this file is not allowed"
        if not file.is_file():
            return "Error: file not found"
        text = file.read_text(errors="replace")
        if len(text) > MAX_FILE_CHARS:
            return text[:MAX_FILE_CHARS] + "\n[the rest of the file was cut]"
        return text

    @beta_tool
    def rerun_test() -> str:
        """Run the failed test again, alone, several times. Shows whether it always fails or only sometimes."""
        env = {k: v for k, v in os.environ.items() if k not in SECRETS}
        command = [sys.executable, "-m", "pytest", test_id, "-q", "--tb=short", "-o", "addopts=", *rerun_args]
        results = []
        for i in range(1, reruns + 1):
            try:
                run = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, timeout=120)
            except subprocess.TimeoutExpired:
                results.append(f"Run {i}: stopped after 120 seconds")
                continue
            status = {0: "PASSED", 1: "FAILED"}.get(run.returncode, f"DID NOT RUN (exit code {run.returncode})")
            output = "" if run.returncode == 0 else "\n" + (run.stdout + run.stderr)[-2000:]
            results.append(f"Run {i}: {status}{output}")
        return "\n\n".join(results)

    return [list_files, read_file, rerun_test]
