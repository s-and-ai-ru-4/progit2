#!/usr/bin/env python3
"""R31-T050: verify the exercise answers against real Git state."""
import os
import platform
import subprocess
import tempfile
from pathlib import Path


def check(label, expected, actual):
    print(f"{label}\n  expected: {expected!r}\n  actual:   {actual!r}")
    assert actual == expected, label


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=tmp, XDG_CONFIG_HOME=tmp, GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM="1")
        repo = Path(tmp, "repo")
        repo.mkdir()
        notes = repo / "notes.txt"

        def git(*args):
            r = subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)
            return r.stdout.decode()

        def oid(rev):
            return git("rev-parse", rev).strip()

        def state():
            refs = [oid(r) for r in ("HEAD", "main", "topic", "whitespace")]
            return refs, git("ls-files", "-s"), notes.read_bytes()

        git("init", "-q", "-b", "main")
        git("config", "user.name", "Course Student")
        git("config", "user.email", "student@example.invalid")
        git("config", "core.autocrlf", "false")

        def commit(msg):
            git("add", "-A")
            git("commit", "-qm", msg)
            return oid("HEAD")

        notes.write_bytes(b"alpha\n")
        a = commit("A")
        notes.write_bytes(b"alpha\nbeta\n")
        b = commit("B")
        git("branch", "topic")
        (repo / "todo.txt").write_bytes(b"one\n")
        c = commit("C")
        old_blob, todo_blob, old_tree = oid("HEAD:notes.txt"), oid("HEAD:todo.txt"), oid("HEAD^{tree}")
        print(f"inputs: A={a} B={b} C={c}")

        git("checkout", "-q", "-b", "whitespace")
        notes.write_bytes(b"alpha\r\nbeta\r\n")
        git("commit", "-qam", "Convert hello.rb to DOS")
        new_blob = oid("HEAD:notes.txt")
        print(f"notes.txt blob: {old_blob} -> {new_blob}")
        print(f"whitespace: {c} -> {oid('whitespace')}")

        check("main stays at C", c, oid("main"))
        check("topic stays at B", b, oid("topic"))
        check("new commit's parent is C", c, oid("whitespace^"))
        check("notes.txt blob changed", True, new_blob != old_blob)
        check("tree changed", True, oid("HEAD^{tree}") != old_tree)
        check("todo.txt blob reused", todo_blob, oid("HEAD:todo.txt"))

        notes.write_bytes(b"alpha\r\ngamma\r\n")
        before = state()
        diff = git("diff", "-b")
        print(diff)
        changed = [l.rstrip("\r") for l in diff.split("\n")
                   if l.startswith(("-", "+")) and not l.startswith(("---", "+++"))]
        check("diff -b changed lines", ["-beta", "+gamma"], changed)
        check("diff -b changed no refs, index or file", True, state() == before)
        check("index holds committed blob", new_blob, git("ls-files", "-s", "notes.txt").split()[1])
        check("worktree differs from index", True, git("hash-object", "notes.txt").strip() != new_blob)
        check("status", " M notes.txt\n", git("status", "--short"))

    version = subprocess.run(["git", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    print("tools:", version, "| Python", platform.python_version())
    print("PASS")


if __name__ == "__main__":
    main()
