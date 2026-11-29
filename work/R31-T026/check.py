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
    repo = root / "project"
    a, b, c = fixture(repo)
    outside = root / "outside"
    outside.mkdir()
    # Prevent discovery of a repository in an ancestor of the temporary folder.
    ENV["GIT_CEILING_DIRECTORIES"] = str(root)
    bad = run(outside, "git", "log", "--oneline", "--all", ok=False)
    equal("failure category is repository discovery", "not a git repository" in bad.stderr.lower(), True)
    fixed = git(outside, "-C", str(repo), "log", "--format=%H", "--all").splitlines()
    equal("corrected history contains A B C", set(fixed) == {a, b, c}, True)
    equal("three commits shown", len(fixed), 3)
    equal("HEAD unchanged", git(repo, "rev-parse", "HEAD"), c)
    equal("topic unchanged", git(repo, "rev-parse", "topic"), b)
    equal("read-only history leaves clean status", git(repo, "status", "--porcelain"), "")
    equal("worktree preserved", (repo / "todo.txt").read_text(), "one\n")
    REPORT["scope"] = "Exercises git log, the history preflight for gitk; no graphical window is launched."


if __name__ == "__main__":
    main()
