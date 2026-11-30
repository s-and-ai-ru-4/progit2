#!/usr/bin/env python3
"""Verify recovery from an accidental local user.name change."""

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

    with TemporaryDirectory(prefix="config-recovery-") as directory:
        root = Path(directory)
        source = root / "source"
        print(f"Python {sys.version}")
        print(git(root, "--version"))
        git(root, "init", "--initial-branch=main", "--template=", str(source))
        git(source, "config", "--local", "user.name", "Course Student")
        git(source, "config", "--local", "user.email", "student@example.invalid")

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

        saved_name = git(source, "config", "--local", "--get", "user.name")
        expect("Original local name", saved_name, "Course Student")
        saved_commit = git(source, "rev-parse", "HEAD")
        saved_tree = git(source, "rev-parse", "HEAD^{tree}")

        def verify_state(stage, name):
            print(f"\n{stage}")
            expect("Local user.name", git(source, "config", "--local", "--get", "user.name"),
                   name)
            author = git(source, "var", "GIT_AUTHOR_IDENT").split("> ", 1)[0] + ">"
            expect("Author identity for new commits", author, f"{name} <student@example.invalid>")
            expect("Recorded authors", git(source, "log", "--format=%an <%ae>").splitlines(),
                   ["Course Student <student@example.invalid>"] * 3)
            expect("Symbolic HEAD", git(source, "symbolic-ref", "HEAD"), "refs/heads/main")
            expect("Main and topic tips", git(source, "rev-parse", "HEAD", "topic").splitlines(),
                   [saved_commit, b])
            expect("Main ancestry", git(source, "rev-list", "HEAD").splitlines(), [c, b, a])
            expect("HEAD tree", git(source, "rev-parse", "HEAD^{tree}"), saved_tree)
            expect("Index tree", git(source, "write-tree"), saved_tree)
            expect("Working notes.txt", notes.read_bytes(), b"alpha\nbeta\n")
            expect("Working todo.txt", (source / "todo.txt").read_bytes(), b"one\n")
            expect("Porcelain status", git(source, "status", "--porcelain"), "")

        verify_state("Before changing user.name", saved_name)
        git(source, "config", "--local", "user.name", "Wrong Name")
        verify_state("After setting the wrong name", "Wrong Name")
        git(source, "config", "--local", "user.name", saved_name)
        verify_state("After restoring the saved name", saved_name)
        print("All assertions passed.")


if __name__ == "__main__":
    main()
