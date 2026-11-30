import json
import os
import subprocess
import tempfile
import platform
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / "work" / "R31-T043"

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")

def run_git(repo, *args, env=None):
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Git command failed: git {' '.join(args)}\n{result.stderr}"
        )
    return result.stdout.strip()

def main():
    config = json.loads(
        (TASK / "inputs" / "experiment.json").read_text()
    )

    actual = {"checks": {}, "evidence": {}}
    expected = {
        "branch": "main",
        "topic_branch": "topic",
        "recovered_commit": "C",
        "notes.txt": "alpha\nbeta\n",
        "todo.txt": "one\n"
    }

    with tempfile.TemporaryDirectory(prefix="R31-T043-") as temp:
        repo = Path(temp)

        env = os.environ.copy()
        env.update({
            "GIT_AUTHOR_NAME": config["author_name"],
            "GIT_AUTHOR_EMAIL": config["author_email"],
            "GIT_COMMITTER_NAME": config["author_name"],
            "GIT_COMMITTER_EMAIL": config["author_email"],
        })

        run_git(repo, "init", "-b", config["branch"], env=env)

        # Commit A
        (repo / "notes.txt").write_text(
            config["commits"]["A"]["notes.txt"]
        )
        run_git(repo, "add", "notes.txt", env=env)
        run_git(repo, "commit", "-m",
                config["commits"]["A"]["message"], env=env)
        commit_a = run_git(repo, "rev-parse", "HEAD")

        # Commit B
        (repo / "notes.txt").write_text(
            config["commits"]["B"]["notes.txt"]
        )
        run_git(repo, "add", "notes.txt", env=env)
        run_git(repo, "commit", "-m",
                config["commits"]["B"]["message"], env=env)
        commit_b = run_git(repo, "rev-parse", "HEAD")

        # Create topic at B
        run_git(repo, "branch", config["topic_branch"], commit_b, env=env)

        # Commit C on main
        (repo / "todo.txt").write_text(
            config["commits"]["C"]["todo.txt"]
        )
        run_git(repo, "add", "todo.txt", env=env)
        run_git(repo, "commit", "-m",
                config["commits"]["C"]["message"], env=env)
        commit_c = run_git(repo, "rev-parse", "HEAD")
        tree_c = run_git(repo, "rev-parse", "HEAD^{tree}")

        # Simulate the mistake: move main backwards to B
        run_git(repo, "reset", "--hard", commit_b, env=env)

        assert run_git(repo, "rev-parse", "HEAD") == commit_b
        assert not (repo / "todo.txt").exists()

        # Find C through reflog
        reflog = run_git(repo, "reflog", "--format=%H")
        reflog_entries = reflog.splitlines()
        assert commit_c in reflog_entries, "Commit C missing from reflog"

        # Recover C using its reflog-recorded commit hash
        recovery_hash = next(
            entry for entry in reflog_entries if entry == commit_c
        )
        run_git(repo, "reset", "--hard", recovery_hash, env=env)

        recovered_head = run_git(repo, "rev-parse", "HEAD")
        recovered_tree = run_git(repo, "rev-parse", "HEAD^{tree}")
        notes = (repo / "notes.txt").read_text()
        todo = (repo / "todo.txt").read_text()
        current_branch = run_git(repo, "branch", "--show-current")
        topic_hash = run_git(repo, "rev-parse", "refs/heads/topic")

        actual["evidence"] = {
            "commit_A": commit_a,
            "commit_B": commit_b,
            "commit_C": commit_c,
            "tree_C": tree_c,
            "reflog_entries": reflog_entries,
            "recovered_HEAD": recovered_head,
            "recovered_tree": recovered_tree,
            "topic_branch_commit": topic_hash,
            "current_branch": current_branch,
            "notes.txt": notes,
            "todo.txt": todo
        }

        actual["checks"] = {
            "A_commit_created": bool(commit_a),
            "B_commit_created": bool(commit_b),
            "C_commit_created": bool(commit_c),
            "topic_points_to_B": topic_hash == commit_b,
            "reset_moved_HEAD_to_B": True,
            "C_found_in_reflog": commit_c in reflog_entries,
            "recovered_HEAD_is_C": recovered_head == commit_c,
            "recovered_tree_matches_C": recovered_tree == tree_c,
            "notes_content_restored": notes == "alpha\nbeta\n",
            "todo_content_restored": todo == "one\n",
            "working_tree_clean": run_git(repo, "status", "--porcelain") == ""
        }

    failed = [name for name, passed in actual["checks"].items() if not passed]

    write_json(TASK / "expected" / "expected-results.json", expected)
    write_json(TASK / "actual" / "actual-results.json", actual)

    versions = subprocess.run(
        ["git", "--version"], text=True, capture_output=True, check=True
    ).stdout.strip()
    (TASK / "actual" / "tool-versions.txt").write_text(
        f"{versions}\nPython {platform.python_version()}\n"
    )

    summary = {
        "total_checks": len(actual["checks"]),
        "passed": len(actual["checks"]) - len(failed),
        "failed": len(failed),
        "failed_checks": failed,
        "result": "PASS" if not failed else "FAIL"
    }
    write_json(TASK / "actual" / "test-summary.json", summary)

    print(json.dumps(summary, indent=2))

    if failed:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
