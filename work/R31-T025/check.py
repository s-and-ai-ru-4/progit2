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
    seed = root / "seed"
    _, b, c = fixture(seed)
    remote = root / "remote.git"
    git(root, "init", "--bare", "-b", "main", str(remote))
    url = remote.as_uri()
    git(seed, "push", url, "topic:refs/heads/main")
    clients = [root / "actual", root / "preview"]
    for client in clients:
        git(root, "clone", url, str(client))
        equal(f"{client.name}: initial HEAD", git(client, "rev-parse", "HEAD"), b)
        equal(f"{client.name}: initial tracking ref", git(client, "rev-parse", "origin/main"), b)
    git(seed, "push", url, "main:refs/heads/main")
    equal("remote is at C", git(remote, "rev-parse", "main"), c)
    initial_index = git(clients[0], "write-tree")
    equal("equivalent client indexes", git(clients[1], "write-tree"), initial_index)
    for client in clients:
        args = ["fetch"] + (["--dry-run"] if client.name == "preview" else [])
        git(client, *args, "origin")
        expected = b if client.name == "preview" else c
        equal(f"{client.name}: tracking ref after fetch", git(client, "rev-parse", "origin/main"), expected)
        equal(f"{client.name}: local main unchanged", git(client, "rev-parse", "main"), b)
        equal(f"{client.name}: index unchanged", git(client, "write-tree"), initial_index)
        equal(f"{client.name}: clean status", git(client, "status", "--porcelain"), "")
        equal(f"{client.name}: worktree unchanged", (client / "notes.txt").read_text(), "alpha\nbeta\n")
        equal(f"{client.name}: C not checked out", (client / "todo.txt").exists(), False)
    equal("fetch does not modify remote", git(remote, "rev-parse", "main"), c)


if __name__ == "__main__":
    main()
