#!/usr/bin/env python3
"""Verify an explicit push of main while topic is checked out."""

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

    with TemporaryDirectory(prefix="workflow-push-") as directory:
        root = Path(directory)
        source = root / "source"
        remote = root / "remote.git"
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

        git(source, "remote", "add", "origin", remote.as_uri())
        git(source, "push", "origin", "refs/heads/topic:refs/heads/main",
            "refs/heads/topic:refs/heads/topic")
        git(source, "switch", "topic")
        expect("Default branch on hub", git(remote, "symbolic-ref", "HEAD"), "refs/heads/main")
        expect("Local main ancestry", git(source, "rev-list", "main").splitlines(), [c, b, a])

        def verify_state(label, hub_main):
            print(f"\n{label}")
            expect("Hub branch tips", git(remote, "rev-parse", "refs/heads/main",
                                          "refs/heads/topic").splitlines(), [hub_main, b])
            expect("Local branch tips", git(source, "rev-parse", "refs/heads/main",
                                            "refs/heads/topic").splitlines(), [c, b])
            expect("Remote-tracking tips",
                   git(source, "rev-parse", "refs/remotes/origin/main",
                       "refs/remotes/origin/topic").splitlines(), [hub_main, b])
            expect("Checked-out branch", git(source, "symbolic-ref", "HEAD"), "refs/heads/topic")
            expect("Checked-out commit", git(source, "rev-parse", "HEAD"), b)
            expect("Checkout status", git(source, "status", "--porcelain"), "")
            expect("Working notes.txt", notes.read_bytes(), b"alpha\nbeta\n")
            expect("Working todo.txt exists", (source / "todo.txt").exists(), False)

        verify_state("Before push", b)
        print(git(source, "push", "origin", "refs/heads/main:refs/heads/main"))
        verify_state("After push", c)
        print("All assertions passed.")


if __name__ == "__main__":
    main()
