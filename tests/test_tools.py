import pytest

from tools import build_tools


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (tmp_path / "outside.txt").write_text("secret")
    (root / ".env").write_text("KEY=secret")
    (root / "link.txt").symlink_to(tmp_path / "outside.txt")
    (root / "app.py").write_text("print('hi')")
    (root / "test_app.py").write_text(
        "import os\n"
        "def test_pass(): pass\n"
        "def test_fail(): assert 1 == 2\n"
        "def test_no_key(): assert 'ANTHROPIC_API_KEY' not in os.environ\n"
    )
    return root


def tool(root, name, test_id="test_app.py::test_pass"):
    return next(t for t in build_tools(root, test_id, reruns=2) if t.name == name)


def test_read_file(project):
    assert tool(project, "read_file").call({"path": "app.py"}) == "print('hi')"


@pytest.mark.parametrize("path", [".env", "../outside.txt", "/etc/hosts", "link.txt"])
def test_read_file_blocks_secrets_and_outside_files(project, path):
    assert tool(project, "read_file").call({"path": path}) == "Error: this file is not allowed"


def test_list_files_hides_blocked_files(project):
    assert tool(project, "list_files").call({}).splitlines() == ["app.py", "test_app.py"]


@pytest.mark.parametrize("name, status", [
    ("test_pass", "PASSED"),
    ("test_fail", "FAILED"),
    ("test_missing", "DID NOT RUN"),
])
def test_rerun_test(project, name, status):
    output = tool(project, "rerun_test", f"test_app.py::{name}").call({})
    assert f"Run 1: {status}" in output
    assert f"Run 2: {status}" in output


def test_rerun_does_not_see_the_api_key(project, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "secret")
    assert "Run 1: PASSED" in tool(project, "rerun_test", "test_app.py::test_no_key").call({})
