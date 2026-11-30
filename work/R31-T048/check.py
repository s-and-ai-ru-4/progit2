#!/usr/bin/env python3
"""R31-T048: run the remotes guide's clone sequence as an isolated test.

Normal run:      python3 work/R31-T048/check.py
Must-fail run:   python3 work/R31-T048/check.py --omit-clone
The normal run also launches the must-fail run and verifies that it fails.
"""
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path


def check(label, expected, actual):
    print(f"{label}\n  expected: {expected!r}\n  actual:   {actual!r}", flush=True)
    assert actual == expected, label


def integration(omit_clone):
    with tempfile.TemporaryDirectory(prefix="r31-t048-") as tmp:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=tmp, XDG_CONFIG_HOME=tmp, GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM="1")
        source, bare, clone = Path(tmp, "source"), Path(tmp, "server.git"), Path(tmp, "ticgit")

        def git(cwd, *args):
            # check=True: any failing Git command makes the whole test fail.
            return subprocess.run(["git", *args], cwd=cwd, env=env, check=True,
                                  capture_output=True, text=True).stdout

        def oid(cwd, rev):
            return git(cwd, "rev-parse", rev).strip()

        git(tmp, "init", "-q", "-b", "main", str(source))
        git(source, "config", "user.name", "Course Student")
        git(source, "config", "user.email", "student@example.invalid")
        ids = []
        for msg, path, text in [("A", "notes.txt", "alpha\n"),
                                ("B", "notes.txt", "alpha\nbeta\n"),
                                ("C", "todo.txt", "one\n")]:
            (source / path).write_text(text)
            git(source, "add", path)
            git(source, "commit", "-qm", msg)
            ids.append(oid(source, "HEAD"))
            if msg == "B":
                git(source, "branch", "topic")
        a, b, c = ids
        git(tmp, "clone", "-q", "--bare", str(source), str(bare))
        url = bare.as_uri()
        print(f"inputs: url={url} A={a} B={b} C={c} omit_clone={omit_clone}", flush=True)

        if omit_clone:
            git(tmp, "init", "-q", "-b", "main", str(clone))
        else:
            git(tmp, "clone", "-q", url, str(clone))  # the decisive command

        check("git remote", "origin\n", git(clone, "remote"))
        check("git remote -v", f"origin\t{url} (fetch)\norigin\t{url} (push)\n",
              git(clone, "remote", "-v"))
        check("HEAD is on main", "refs/heads/main", git(clone, "symbolic-ref", "HEAD").strip())
        check("HEAD is C", c, oid(clone, "HEAD"))
        check("origin/main is C", c, oid(clone, "refs/remotes/origin/main"))
        check("origin/topic is B", b, oid(clone, "refs/remotes/origin/topic"))
        check("main tracks origin/main", "origin/main",
              git(clone, "rev-parse", "--abbrev-ref", "main@{upstream}").strip())
        check("working tree is clean", "", git(clone, "status", "--porcelain"))


def child(parent, *flags):
    """Run this script in a child process with its own empty temp root."""
    env = dict(os.environ, TMPDIR=parent)
    return subprocess.run([sys.executable, str(Path(__file__).resolve()), "--child", *flags],
                          env=env, capture_output=True, text=True)


def main():
    args = sys.argv[1:]
    assert set(args) <= {"--child", "--omit-clone"}, f"unknown arguments: {args}"
    if args:
        integration("--omit-clone" in args)
        print("PASS: integration")
        return

    for label, flags in (("normal sequence", []), ("clone omitted", ["--omit-clone"])):
        with tempfile.TemporaryDirectory() as parent:
            r = child(parent, *flags)
            print(f"--- {label}: child exit {r.returncode}")
            print(r.stdout, end="")
            if flags:
                check("omitting the clone makes the test fail", True, r.returncode != 0)
                check("it fails at the 'git remote' assertion", "AssertionError: git remote",
                      r.stderr.strip().splitlines()[-1])
            else:
                check("normal sequence succeeds", 0, r.returncode)
            check(f"{label}: temporary directory cleaned up", [], os.listdir(parent))

    version = subprocess.run(["git", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    print("tools:", version, "| Python", platform.python_version())
    print("PASS")


if __name__ == "__main__":
    main()
