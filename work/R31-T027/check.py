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
    for method in ("apply", "am"):
        repo = root / method
        _, b, c = fixture(repo)
        patch = root / f"{method}.patch"
        patch.write_text(git(repo, "format-patch", "-1", "--stdout", c) + "\n", encoding="utf-8")
        git(repo, "checkout", "-b", "sc/ruby_client", "topic")
        equal(f"{method}: correct base", git(repo, "rev-parse", "HEAD"), b)
        equal(f"{method}: current topic branch", git(repo, "symbolic-ref", "--short", "HEAD"), "sc/ruby_client")
        equal(f"{method}: no staged or unstaged changes", git(repo, "status", "--porcelain"), "")
        equal(f"{method}: local author", git(repo, "config", "--local", "user.name"), "Course Student")
        equal(f"{method}: local email", git(repo, "config", "--local", "user.email"), "student@example.invalid")
        equal(f"{method}: patch readable", patch.is_file(), True)
        git(repo, "apply", "--check", str(patch))
        equal(f"{method}: check leaves HEAD unchanged", git(repo, "rev-parse", "HEAD"), b)
        equal(f"{method}: check leaves worktree clean", git(repo, "status", "--porcelain"), "")
        git(repo, method, str(patch))
        equal(f"{method}: applied content", (repo / "todo.txt").read_text(), "one\n")
        equal(f"{method}: original main unchanged", git(repo, "rev-parse", "main"), c)
        if method == "apply":
            equal("apply does not commit", git(repo, "rev-parse", "HEAD"), b)
            equal("apply does not stage", git(repo, "diff", "--cached", "--name-only"), "")
            equal("apply adds an untracked file", git(repo, "status", "--porcelain"), "?? todo.txt")
        else:
            equal("am creates a commit on B", git(repo, "rev-parse", "HEAD^"), b)
            equal("am recreates C's tree", git(repo, "rev-parse", "HEAD^{tree}"), git(repo, "rev-parse", f"{c}^{{tree}}"))
            equal("am leaves clean status", git(repo, "status", "--porcelain"), "")


if __name__ == "__main__":
    main()
