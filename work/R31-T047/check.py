#!/usr/bin/env python3
"""R31-T047: 'git log origin/main' fails before a fetch and works after it."""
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
        source, bare, repo = Path(tmp, "source"), Path(tmp, "server.git"), Path(tmp, "client")

        def run(cwd, *args, ok=(0,)):
            r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)
            if ok is not None:
                assert r.returncode in ok, f"git {args} exited {r.returncode}: {r.stderr}"
            return r

        def out(cwd, *args):
            return run(cwd, *args).stdout

        def oid(cwd, rev):
            return out(cwd, "rev-parse", rev).strip()

        run(tmp, "init", "-q", "-b", "main", str(source))
        run(source, "config", "user.name", "Course Student")
        run(source, "config", "user.email", "student@example.invalid")
        ids = []
        for msg, path, text in [("A", "notes.txt", "alpha\n"),
                                ("B", "notes.txt", "alpha\nbeta\n"),
                                ("C", "todo.txt", "one\n")]:
            (source / path).write_text(text)
            run(source, "add", path)
            run(source, "commit", "-qm", msg)
            ids.append(oid(source, "HEAD"))
            if msg == "B":
                run(source, "branch", "topic")
        a, b, c = ids
        run(tmp, "clone", "-q", "--bare", str(source), str(bare))
        run(tmp, "init", "-q", "-b", "main", str(repo))
        url = bare.as_uri()
        run(repo, "remote", "add", "origin", url)
        print(f"inputs: url={url} A={a} B={b} C={c}")

        def ref_status():
            return run(repo, "show-ref", "--verify", "--quiet",
                       "refs/remotes/origin/main", ok=None).returncode

        def local_state():
            return (out(repo, "symbolic-ref", "HEAD"),
                    out(repo, "for-each-ref", "refs/heads"),
                    out(repo, "ls-files", "-s"),
                    out(repo, "status", "--porcelain"))

        check("default fetch refspec", "+refs/heads/*:refs/remotes/origin/*",
              out(repo, "config", "--get", "remote.origin.fetch").strip())
        check("server has main at C", f"{c}\trefs/heads/main\n",
              out(repo, "ls-remote", "origin", "refs/heads/main"))
        check("before fetch: tracking ref missing (show-ref status)", 1, ref_status())
        before = local_state()
        bad = run(repo, "log", "origin/main", "--", ok=None)
        print(f"bad case exit status: {bad.returncode}")
        check("before fetch: git log fails", True, bad.returncode != 0)

        run(repo, "fetch", "-q", "origin")

        check("after fetch: tracking ref exists (show-ref status)", 0, ref_status())
        check("after fetch: origin/main is C", c, oid(repo, "refs/remotes/origin/main"))
        check("after fetch: origin/topic is B", b, oid(repo, "refs/remotes/origin/topic"))
        check("after fetch: same git log succeeds with C, B, A", [c, b, a],
              out(repo, "log", "--format=%H", "origin/main", "--").split())
        check("fetch left local branches, HEAD, index and worktree unchanged", True,
              local_state() == before)

    version = subprocess.run(["git", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    print("tools:", version, "| Python", platform.python_version())
    print("PASS")


if __name__ == "__main__":
    main()
