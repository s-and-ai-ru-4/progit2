#!/usr/bin/env python3
"""Verify the branch, index, and working tree after a mixed reset."""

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

    with TemporaryDirectory(prefix="mixed-reset-") as directory:
        root = Path(directory)
        source = root / "source"
        print(f"Python {sys.version}")
        print(git(root, "--version"))
        git(root, "init", "--initial-branch=main", "--template=", str(source))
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

        notes_blob = git(source, "rev-parse", f"{b}:notes.txt")
        todo_blob = git(source, "rev-parse", f"{c}:todo.txt")
        notes_entry = f"100644 blob {notes_blob}\tnotes.txt"
        todo_entry = f"100644 blob {todo_blob}\ttodo.txt"
        todo = source / "todo.txt"

        def verify_state(tip, commits, tree_entries, status):
            expect("Symbolic HEAD", git(source, "symbolic-ref", "HEAD"), "refs/heads/main")
            expect("HEAD, main and topic", git(source, "rev-parse", "HEAD",
                                               "refs/heads/main", "refs/heads/topic").splitlines(),
                   [tip, tip, b])
            expect("HEAD ancestry", git(source, "rev-list", "HEAD").splitlines(), commits)
            expect("HEAD commit tree",
                   git(source, "cat-file", "-p", "HEAD").splitlines()[0],
                   f"tree {git(source, 'rev-parse', f'{tip}^{{tree}}')}")
            expect("HEAD tree entries", git(source, "ls-tree", "-r", "HEAD").splitlines(),
                   tree_entries)
            expect("Index entries", git(source, "ls-files", "--stage").splitlines(),
                   [entry.replace(" blob ", " ").replace("\t", " 0\t")
                    for entry in tree_entries])
            expect("Working notes.txt", notes.read_bytes(), b"alpha\nbeta\n")
            expect("Working todo.txt", todo.read_bytes(), b"one\n")
            expect("Short status", git(source, "status", "--short", "-uall"), status)

        print("\nBefore reset")
        verify_state(c, [c, b, a], [notes_entry, todo_entry], "")
        print("\nAfter git reset --mixed topic")
        git(source, "reset", "--mixed", "topic")
        verify_state(b, [b, a], [notes_entry], "?? todo.txt")
        print("All assertions passed.")


if __name__ == "__main__":
    main()
