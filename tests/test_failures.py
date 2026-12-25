from failures import MAX_ERROR_CHARS, load_failures, shorten

XML = """<testsuites><testsuite>
<testcase classname="tests.ui.test_login" name="test_ok"/>
<testcase classname="tests.ui.test_login" name="test_bad[chromium]"><failure>AssertionError</failure></testcase>
<testcase classname="tests.ui.test_login.TestMenu" name="test_open"><error>fixture failed</error></testcase>
<testcase classname="tests.ui.test_login" name="test_skip"><skipped/></testcase>
</testsuite></testsuites>"""


def test_load_failures(tmp_path):
    (tmp_path / "tests/ui").mkdir(parents=True)
    (tmp_path / "tests/ui/test_login.py").touch()
    screenshots = tmp_path / "test-results/tests-ui-test-login-py-test-bad-chromium"
    screenshots.mkdir(parents=True)
    (screenshots / "test-failed-1.png").write_bytes(b"image")
    (tmp_path / "results.xml").write_text(XML)

    bad, menu = load_failures(tmp_path / "results.xml", tmp_path)

    assert bad.test_id == "tests/ui/test_login.py::test_bad[chromium]"
    assert bad.error == "AssertionError"
    assert bad.screenshot == b"image"
    assert menu.test_id == "tests/ui/test_login.py::TestMenu::test_open"
    assert menu.screenshot is None


def test_shorten_keeps_the_end():
    text = shorten("x" * MAX_ERROR_CHARS + "real error")
    assert text.startswith("[start of the error was cut]")
    assert text.endswith("real error")
