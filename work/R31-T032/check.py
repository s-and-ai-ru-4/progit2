#!/usr/bin/env python3
"""Verify the default fetch refspec and print expected and actual state."""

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
            stdout=subprocess.PIPE,
        ).stdout.rstrip("\n")

    with TemporaryDirectory(prefix="refspec-") as directory:
        root = Path(directory)
        local = root / "local"
        remote = root / "remote.git"
        print(sys.version)
        print(git(root, "--version"))
        git(root, "init", "--initial-branch=main", "--template=", str(local))
        git(root, "init", "--bare", "--initial-branch=main", "--template=", str(remote))
        git(local, "config", "user.name", "Course Student")
        git(local, "config", "user.email", "student@example.invalid")

        notes = local / "notes.txt"
        todo = local / "todo.txt"
        notes.write_bytes(b"alpha\n")
        git(local, "add", "notes.txt")
        git(local, "commit", "-m", "A")
        a = git(local, "rev-parse", "HEAD")
        with notes.open("ab") as stream:
            stream.write(b"beta\n")
        git(local, "add", "notes.txt")
        git(local, "commit", "-m", "B")
        b = git(local, "rev-parse", "HEAD")
        git(local, "branch", "topic", b)
        todo.write_bytes(b"one\n")
        git(local, "add", "todo.txt")
        git(local, "commit", "-m", "C")
        c = git(local, "rev-parse", "HEAD")

        url = remote.as_uri()
        git(local, "push", url, "main", "topic")
        local_refs = {"refs/heads/main": c, "refs/heads/topic": b}
        tracking_refs = {"refs/remotes/origin/main": c, "refs/remotes/origin/topic": b}
        ancestry = [f"{c} {b}", f"{b} {a}", a]
        contents = {"notes.txt": b"alpha\nbeta\n", "todo.txt": b"one\n"}
        index = [
            f"100644 {git(local, 'rev-parse', f'{c}:{path}')} 0\t{path}"
            for path in contents
        ]

        def refs(repo):
            return dict(
                line.split() for line in git(
                    repo, "for-each-ref", "--format=%(refname) %(objectname)"
                ).splitlines()
            )

        def verify_state(stage, expected_refs):
            print(f"\n{stage}")
            expect("Local refs", refs(local), expected_refs)
            expect("Remote refs", refs(remote), local_refs)
            expect("Symbolic HEAD", git(local, "symbolic-ref", "HEAD"), "refs/heads/main")
            expect("HEAD commit", git(local, "rev-parse", "HEAD"), c)
            expect("Commit parents", git(local, "rev-list", "--parents", "HEAD").splitlines(), ancestry)
            expect("Index entries", git(local, "ls-files", "--stage").splitlines(), index)
            expect("Working files", {path: (local / path).read_bytes() for path in contents}, contents)
            expect("Porcelain status", git(local, "status", "--porcelain=v1", "-uall"), "")

        fetch_head = local / ".git" / "FETCH_HEAD"
        verify_state("Before remote add", local_refs)
        git(local, "remote", "add", "origin", url)
        expect("Origin URL", git(local, "config", "--get", "remote.origin.url"), url)
        expect("Fetch refspec", git(local, "config", "--get", "remote.origin.fetch"),
               "+refs/heads/*:refs/remotes/origin/*")
        expect("FETCH_HEAD exists after remote add", fetch_head.exists(), False)
        verify_state("Before fetch", local_refs)
        git(local, "fetch", "origin")
        fetched_refs = local_refs | tracking_refs
        origin_head = "refs/remotes/origin/HEAD"
        if origin_head in refs(local):
            expect("Symbolic origin/HEAD", git(local, "symbolic-ref", origin_head),
                   "refs/remotes/origin/main")
            expect("origin/HEAD commit", git(local, "rev-parse", origin_head), c)
            fetched_refs[origin_head] = c
        verify_state("After fetch", fetched_refs)
        expect("Remote-tracking tip IDs",
               git(local, "rev-parse", *tracking_refs).splitlines(), [c, b])
        expect("FETCH_HEAD tip IDs",
               sorted(line.split("\t", 1)[0] for line in fetch_head.read_text().splitlines()),
               sorted([c, b]))
        expect("git log origin/main", git(local, "log", "--format=%H", "origin/main").splitlines(),
               [c, b, a])
        verify_state("After log", fetched_refs)
        print("\nAll assertions passed.")


if __name__ == "__main__":
    main()
