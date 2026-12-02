import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "inputs/experiment.json").read_text())

def run(repo, *args):
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=True
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()

checks = {}

def check(name, condition):
    checks[name] = bool(condition)

with tempfile.TemporaryDirectory(prefix="R31-T040-") as temp:
    repo = Path(temp)

    run(repo, "init", "-b", CONFIG["branch"])
    run(repo, "config", "user.name", CONFIG["author_name"])
    run(repo, "config", "user.email", CONFIG["author_email"])

    commits = CONFIG["commits"]

    # Commit A
    Path(repo / commits["A"]["file"]).write_text(
        commits["A"]["content"]
    )
    run(repo, "add", "--", commits["A"]["file"])
    run(repo, "commit", "-m", "A: create notes")

    commit_a = run(repo, "rev-parse", "HEAD")

    # Commit B
    with (repo / commits["B"]["file"]).open("a") as file:
        file.write(commits["B"]["append"])
    run(repo, "add", "--", commits["B"]["file"])
    run(repo, "commit", "-m", "B: append beta")

    commit_b = run(repo, "rev-parse", "HEAD")

    # Commit C on main
    Path(repo / commits["C"]["file"]).write_text(
        commits["C"]["content"]
    )
    run(repo, "add", "--", commits["C"]["file"])
    run(repo, "commit", "-m", "C: create todo")

    commit_c = run(repo, "rev-parse", "HEAD")

    # Create topic at B without moving main
    run(repo, "branch", CONFIG["topic_branch"], commit_b)

    # Word-level comparison between A and B
    word_diff = run(
        repo, "diff", "--word-diff", commit_a, commit_b
    )

    # Branch comparison between topic and main
    branch_diff = run(
        repo, "diff", "--word-diff",
        CONFIG["topic_branch"], CONFIG["branch"]
    )

    check("main_points_to_commit_C", run(repo, "rev-parse", "main") == commit_c)
    check("topic_points_to_commit_B", run(repo, "rev-parse", "topic") == commit_b)
    check("commit_A_is_ancestor_of_B", run(repo, "merge-base", "--is-ancestor", commit_a, commit_b) == "")
    check("commit_B_is_ancestor_of_C", run(repo, "merge-base", "--is-ancestor", commit_b, commit_c) == "")
    check("commit_A_created_notes", "alpha" in run(repo, "show", f"{commit_a}:notes.txt"))
    check("commit_B_appended_beta", "beta" in run(repo, "show", f"{commit_b}:notes.txt"))
    check("commit_C_created_todo", run(repo, "show", f"{commit_c}:todo.txt") == "one")
    check("word_diff_shows_beta", "{+beta+}" in word_diff)
    check("branch_diff_shows_todo", "todo.txt" in branch_diff)
    check("branch_diff_does_not_change_notes", "notes.txt" not in branch_diff)
    check("working_tree_clean", run(repo, "status", "--porcelain") == "")

    results = {
        "commits": {
            "A": commit_a,
            "B": commit_b,
            "C": commit_c
        },
        "branches": {
            "main": commit_c,
            "topic": commit_b
        },
        "word_diff_A_to_B": word_diff,
        "branch_diff_topic_to_main": branch_diff,
        "checks": checks,
        "total_checks": len(checks),
        "passed": sum(checks.values()),
        "failed": len(checks) - sum(checks.values())
    }

    (ROOT / "actual/actual-results.json").write_text(
        json.dumps(results, indent=2) + "\n"
    )

    summary = {
        "total_checks": results["total_checks"],
        "passed": results["passed"],
        "failed": results["failed"],
        "failed_checks": [name for name, passed in checks.items() if not passed],
        "result": "PASS" if all(checks.values()) else "FAIL"
    }

    (ROOT / "actual/test-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    (ROOT / "actual/tool-versions.txt").write_text(
        run(repo, "--version") + "\n"
    )

    print(json.dumps(summary, indent=2))

if not all(checks.values()):
    raise SystemExit(1)
