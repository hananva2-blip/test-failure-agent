"""Reads failed tests from a pytest JUnit XML report."""
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

MAX_ERROR_CHARS = 8000


@dataclass
class Failure:
    test_id: str  # for example tests/ui/test_login.py::test_login_success[chromium]
    error: str
    screenshot: bytes | None = None


def load_failures(report, root):
    root = Path(root)
    failures = []
    for case in ET.parse(report).iter("testcase"):
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        if problem is None:
            continue
        test_id = build_test_id(case.get("classname"), case.get("name"), root)
        failures.append(Failure(test_id, shorten(problem.text or ""), find_screenshot(test_id, root)))
    return failures


def build_test_id(classname, name, root):
    """tests.ui.test_login.TestLogin + test_ok -> tests/ui/test_login.py::TestLogin::test_ok"""
    parts = classname.split(".")
    for i in range(len(parts), 0, -1):
        path = "/".join(parts[:i]) + ".py"
        if (root / path).exists():
            return "::".join([path, *parts[i:], name])
    return f"{classname}::{name}"


def shorten(text):
    """The end of a traceback holds the real error, so keep the end."""
    if len(text) <= MAX_ERROR_CHARS:
        return text
    return "[start of the error was cut]\n" + text[-MAX_ERROR_CHARS:]


def find_screenshot(test_id, root):
    """pytest-playwright saves screenshots in test-results/<test id with dashes>/.

    The image is read now, because the next pytest run deletes this folder.
    """
    folder = re.sub(r"[^a-z0-9]+", "-", test_id.lower()).strip("-")
    images = sorted((root / "test-results" / folder).glob("*.png"))
    return images[0].read_bytes() if images else None
