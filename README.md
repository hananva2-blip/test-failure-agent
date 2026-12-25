# Test failure agent

An AI agent that investigates failed pytest tests and explains why they failed.

When a test fails in CI, someone has to find out if the product is broken or if the test is.
This agent does the first check. For each failed test it chooses one category:

| Category | Meaning |
|---|---|
| Product bug | The application does the wrong thing |
| Test bug | The application is right and the test is wrong |
| Flaky | The test sometimes passes and sometimes fails |
| Environment | A service, network or setting is missing |
| Unclear | There is not enough evidence, so a person should look |

It also gives the evidence, a suggested fix and how sure it is. It never changes code.

## How it works

1. `failures.py` reads the failed tests from the pytest JUnit XML file, and finds the Playwright screenshot if there is one.
2. `agent.py` sends the error to an AI model with three tools: list the files, read a file, and rerun the failed test 3 times.
3. The model decides which tools to use, and returns an answer in a fixed structure.
4. `report.py` writes a Markdown report for the pull request.

## Limits

- **Cost:** up to 5 failed tests in a run and 8 API calls for each test. The report shows the cost.
- **Files:** the agent can't read files outside the project or hidden files such as `.env`.
- **Commands:** the only command it can run is the failed test. The API key is removed before the test runs.
- **No answer:** if the agent stops early or the API fails, the report says so. It doesn't guess.

## Run it

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
pytest --junitxml=results.xml                       # in your project
python agent.py results.xml --root path/to/project  # writes triage.md
```

Install it in the same Python environment as your tests, because the agent reruns them.
Playwright deletes `test-results` on every run, so upload screenshots and traces before the agent step.

## Use it in GitHub Actions

Add this after the test step. The job needs `pull-requests: write` and an `ANTHROPIC_API_KEY` secret.
Pull requests from forks don't get the secret, so the agent doesn't run on them.

```yaml
- run: pytest --junitxml=results.xml
- uses: actions/checkout@v4
  if: failure()
  with:
    repository: hananva2-blip/test-failure-agent
    path: .triage
- name: Investigate the failed tests
  if: failure() && github.event.pull_request.head.repo.full_name == github.repository
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
    GH_TOKEN: ${{ github.token }}
  run: |
    pip install "anthropic>=2.25"
    python .triage/agent.py results.xml || true
    gh pr comment ${{ github.event.pull_request.number }} --body-file triage.md
```

## Tests

```bash
pytest                              # free, uses a fake API
python evals/run_eval.py --dry-run  # free, only creates the sample failures
python evals/run_eval.py            # calls the real API and costs money
```

`evals/shop` is a small shop with 8 tests that fail for a known reason, two for each category except Unclear.
The failures are real: the script runs the tests and gives the agent what pytest reported.
The right answers are in `evals/labels.json`, outside the folder the agent can read.

### Result

One run on 2026-12-25 with Claude Opus 5.6: 8 of 8 categories were correct, for $0.31 in total (about $0.04 for each test).
This is a small set, so it shows that the agent works, not how accurate it is on every project.
