#!/usr/bin/env python3
"""Check the undoing guide's staged-file amend example in isolation."""
import json, os, pathlib, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]

def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, text=True, capture_output=True).stdout.strip()

with tempfile.TemporaryDirectory(prefix="progit-R31-T018-") as tmp:
    repo = pathlib.Path(tmp) / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.name", "Course Student")
    git(repo, "config", "user.email", "student@example.invalid")
    (repo / "notes.txt").write_text("alpha\n")
    git(repo, "add", "notes.txt"); git(repo, "commit", "-m", "A")
    (repo / "notes.txt").open("a").write("beta\n")
    git(repo, "add", "notes.txt"); git(repo, "commit", "-m", "B")
    b = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "topic", b)
    (repo / "todo.txt").write_text("one\n")
    git(repo, "add", "todo.txt"); git(repo, "commit", "-m", "C")
    old_c = git(repo, "rev-parse", "HEAD")
    (repo / "forgotten_file").write_text("included\n")
    git(repo, "add", "forgotten_file")
    git(repo, "commit", "--amend", "-m", "C with forgotten file")
    actual = {
        "commit_changed": git(repo, "rev-parse", "HEAD") != old_c,
        "parent_is_B": git(repo, "rev-parse", "HEAD^") == b,
        "topic_stays_at_B": git(repo, "rev-parse", "topic") == b,
        "tree_has_both_files": git(repo, "ls-tree", "--name-only", "HEAD").splitlines() == ["forgotten_file", "notes.txt", "todo.txt"],
        "history_has_three_commits": git(repo, "rev-list", "--count", "main") == "3",
        "working_tree_clean": git(repo, "status", "--porcelain") == "",
    }
    expected = {k: True for k in actual}
    assert actual == expected, f"expected {expected}, got {actual}"
    report = {"git_version": git(repo, "--version"), "python_version": os.sys.version.split()[0], "input": "A(notes=alpha), B(notes+=beta), C(todo=one); topic at B; stage forgotten_file; git commit --amend", "expected": expected, "actual": actual}
    (ROOT / "work/R31-T018/results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
