#!/usr/bin/env python3
"""Run the guide example using isolated Git configuration and temporary repos."""
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

REPORT = {"checks": [], "commands": [], "versions": {"python": platform.python_version()}}
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
           GIT_TERMINAL_PROMPT="0", LC_ALL="C", GIT_EDITOR="true",
           GIT_AUTHOR_DATE="2026-01-01T12:00:00+00:00",
           GIT_COMMITTER_DATE="2026-01-01T12:00:00+00:00")
BASE = None


def clean(value):
    if isinstance(value, str) and BASE is not None:
        return value.replace(str(BASE), "<temporary directory>")
    return value


def run(cwd, *args, ok=True):
    result = subprocess.run(args, cwd=cwd, env=ENV, text=True,
                            capture_output=True, check=False)
    REPORT["commands"].append({"cwd": clean(str(cwd)), "argv": [clean(a) for a in args],
                               "returncode": result.returncode,
                               "stdout": clean(result.stdout), "stderr": clean(result.stderr)})
    if ok:
        result.check_returncode()
    elif result.returncode == 0:
        raise AssertionError(f"Expected nonzero exit: {args}")
    return result


def git(cwd, *args, ok=True):
    return run(cwd, "git", *args, ok=ok).stdout.strip()


def equal(label, actual, expected):
    REPORT["checks"].append({"name": label, "expected": expected, "actual": actual})
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")


def fixture(path):
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "--local", "user.name", "Course Student")
    git(path, "config", "--local", "user.email", "student@example.invalid")
    git(path, "config", "--local", "core.autocrlf", "false")
    (path / "notes.txt").write_text("alpha\n", encoding="utf-8")
    git(path, "add", "--", "notes.txt")
    git(path, "commit", "-m", "A")
    a = git(path, "rev-parse", "HEAD")
    (path / "notes.txt").write_text("alpha\nbeta\n", encoding="utf-8")
    git(path, "add", "--", "notes.txt")
    git(path, "commit", "-m", "B")
    b = git(path, "rev-parse", "HEAD")
    git(path, "branch", "topic", b)
    (path / "todo.txt").write_text("one\n", encoding="utf-8")
    git(path, "add", "--", "todo.txt")
    git(path, "commit", "-m", "C")
    c = git(path, "rev-parse", "HEAD")
    equal("fixture history", git(path, "log", "--format=%s").splitlines(), ["C", "B", "A"])
    equal("topic starts at B", git(path, "rev-parse", "topic"), b)
    equal("fixture clean", git(path, "status", "--porcelain"), "")
    return a, b, c


def main():
    global BASE
    REPORT["versions"]["git"] = git(Path.cwd(), "--version")
    with tempfile.TemporaryDirectory(prefix="progit-guide-") as temporary:
        BASE = Path(temporary)
        ENV["GIT_CONFIG_SYSTEM"] = os.devnull
        ENV["GIT_TEMPLATE_DIR"] = str(BASE / "empty-template")
        (BASE / "empty-template").mkdir()
        exercise(BASE)
    equal("temporary directory removed", BASE.exists(), False)
    print(json.dumps(REPORT, indent=2))


def exercise(root):
    repo = root / "sample data"
    _, b, c = fixture(repo)
    (repo / "release notes.txt").write_text("release\n", encoding="utf-8")
    # Execute a shell command so the test exercises actual shell quoting.
    run(root, "sh", "-c", 'git -C "sample data" add -- "release notes.txt"')
    equal("only the intended path staged", git(repo, "diff", "--cached", "--name-only"), "release notes.txt")
    equal("staged content", git(repo, "show", ":release notes.txt"), "release")
    listing = run(root, "sh", "-c", 'git -C "sample data" branch --list').stdout
    equal("branch listing", listing, "* main\n  topic\n")
    verbose = run(root, "sh", "-c", 'git -C "sample data" branch -v').stdout
    equal("verbose main commit", c.startswith(verbose.splitlines()[0].split()[2]), True)
    equal("verbose topic commit", b.startswith(verbose.splitlines()[1].split()[1]), True)
    git(repo, "branch", "release-review", "main")
    equal("created branch", git(repo, "rev-parse", "release-review"), c)
    failed = run(repo, "git", "branch", "bad-review", "release notes.txt", ok=False)
    equal("file is not a revision", "not a valid object name" in failed.stderr.lower(), True)
    equal("failed branch absent", git(repo, "branch", "--list", "bad-review"), "")
    equal("current branch unchanged", git(repo, "symbolic-ref", "--short", "HEAD"), "main")
    equal("branch commands preserve index", git(repo, "diff", "--cached", "--name-only"), "release notes.txt")
    equal("branch commands preserve file", (repo / "release notes.txt").read_text(), "release\n")


if __name__ == "__main__":
    main()
