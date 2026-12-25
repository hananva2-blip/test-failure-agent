"""Builds the Markdown report that goes to the pull request."""

TITLES = {
    "product_bug": "🐞 Product bug",
    "test_bug": "🧪 Test bug",
    "flaky": "🎲 Flaky test",
    "environment": "🔌 Environment problem",
    "unclear": "❓ Unclear",
}


def build_report(results, skipped=0):
    lines = ["## Failed tests: what happened", ""]
    if not results:
        lines.append("No failed tests.")
    for result in results:
        lines += build_section(result)
    if skipped:
        lines += [f"{skipped} more failed tests were not checked (limit per run).", ""]
    if results:
        lines.append(f"_Written by an AI agent. Check before you act. Cost: ${sum(r.cost for r in results):.2f}_")
    return "\n".join(lines) + "\n"


def build_section(result):
    if result.verdict is None:
        return [f"### No answer: `{result.test_id}`", "", result.problem, ""]
    verdict = result.verdict
    return [
        f"### {TITLES[verdict.category]}: `{result.test_id}`",
        "",
        f"**Why:** {verdict.explanation}",
        "",
        "**Evidence:**",
        *[f"- {item}" for item in verdict.evidence],
        "",
        f"**Suggested fix:** {verdict.suggested_fix}",
        "",
        f"**Confidence:** {verdict.confidence}",
        "",
    ]
