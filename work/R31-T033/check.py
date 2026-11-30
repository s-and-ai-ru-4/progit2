#!/usr/bin/env python3
"""Reproduce and verify recovery after checking out a remote-tracking ref."""

import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def expect(label, actual, expected):
    print(f"{label}\n  expected: {expected!r}\n  actual:   {actual!r}", flush=True)
    assert actual == expected, label


def main():
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled.")

    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C")

    def git(repo, *args):
        return subprocess.run(
            ["git", *args], cwd=repo, env=env, check=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        ).stdout.rstrip("\n")

    with TemporaryDirectory(prefix="p4-recovery-") as directory:
        root = Path(directory)
        source = root / "source"
        remote = root / "remote.git"
        clone = root / "clone"
        print(f"Python {sys.version}")
        print(git(root, "--version"))
        git(root, "init", "--initial-branch=main", "--template=", str(source))
        git(root, "init", "--bare", "--initial-branch=main", "--template=", str(remote))
        git(source, "config", "user.name", "Course Student")
        git(source, "config", "user.email", "student@example.invalid")

        notes = source / "notes.txt"
        notes.write_bytes(b"alpha\n")
        git(source, "add", "notes.txt")
        git(source, "commit", "-m", "A")
        a = git(source, "rev-parse", "HEAD")
        with notes.open("ab") as stream:
            stream.write(b"beta\n")
        git(source, "add", "notes.txt")
        git(source, "commit", "-m", "B")
        b = git(source, "rev-parse", "HEAD")
        git(source, "branch", "topic", b)
        (source / "todo.txt").write_bytes(b"one\n")
        git(source, "add", "todo.txt")
        git(source, "commit", "-m", "C")
        c = git(source, "rev-parse", "HEAD")

        url = remote.as_uri()
        git(source, "push", url, "main", "topic")
        print(git(root, "clone", "--template=", url, str(clone)))
        print(git(clone, "branch", "-a"))
        expect("Cloned branch tips", git(clone, "rev-parse", "main", "origin/topic").splitlines(),
               [c, b])
        expect("Original branch", git(clone, "symbolic-ref", "HEAD"), "refs/heads/main")
        expect("Original ancestry", git(clone, "rev-list", "HEAD").splitlines(), [c, b, a])
        expect("Original status", git(clone, "status", "--porcelain"), "")
        todo = clone / "todo.txt"
        expect("Original todo.txt", todo.read_bytes(), b"one\n")
        saved_commit = git(clone, "rev-parse", "HEAD")
        saved_tree = git(clone, "rev-parse", "HEAD^{tree}")

        print(git(clone, "checkout", "origin/topic"))
        expect("Detached status", git(clone, "status", "--short", "--branch"),
               "## HEAD (no branch)")
        expect("Detached commit", git(clone, "rev-parse", "HEAD"), b)
        expect("Local main tip", git(clone, "rev-parse", "refs/heads/main"), saved_commit)
        expect("todo.txt exists on topic", todo.exists(), False)

        print(git(clone, "switch", "main"))
        expect("Recovered branch", git(clone, "symbolic-ref", "HEAD"), "refs/heads/main")
        expect("Recovered commit", git(clone, "rev-parse", "HEAD"), saved_commit)
        expect("Recovered tree", git(clone, "rev-parse", "HEAD^{tree}"), saved_tree)
        expect("Recovered index tree", git(clone, "write-tree"), saved_tree)
        expect("Recovered notes.txt", (clone / "notes.txt").read_bytes(), b"alpha\nbeta\n")
        expect("Recovered todo.txt", todo.read_bytes(), b"one\n")
        expect("Recovered status", git(clone, "status", "--porcelain"), "")
        print("All assertions passed.")


if __name__ == "__main__":
    main()
