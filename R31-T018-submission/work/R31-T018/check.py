#!/usr/bin/env python3
"""R31-T018 - automated guide check for book/02-git-basics/sections/undoing.asc

Replays the guide's decisive sequence in a throwaway repository:
    git commit -m 'Initial commit'   (a commit that forgot a file)
    git add forgotten_file
    git commit --amend               (replace that commit, not add a new one)

Run:  python3 work/R31-T018/check.py
Negative control: CHECK_OMIT_AMEND=1 skips the decisive `git commit --amend`;
the assertions must then fail and the script must exit non-zero.
"""
import os
import subprocess
import sys
import tempfile

OMIT = os.environ.get("CHECK_OMIT_AMEND") == "1"
IDENT = {"name": "Course Student", "email": "student@example.invalid"}
ENV = {**os.environ,
       "GIT_AUTHOR_NAME": IDENT["name"], "GIT_AUTHOR_EMAIL": IDENT["email"],
       "GIT_COMMITTER_NAME": IDENT["name"], "GIT_COMMITTER_EMAIL": IDENT["email"],
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
       "GIT_EDITOR": "true"}


def git(repo, *args):
    """Run git, always check=True so any failure propagates."""
    r = subprocess.run(["git", *args], cwd=repo, env=ENV, check=True,
                       capture_output=True, text=True)
    return r.stdout.strip()


def write(repo, name, text, mode="w"):
    with open(os.path.join(repo, name), mode) as f:
        f.write(text)


def commit(repo, msg):
    git(repo, "commit", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def run():
    with tempfile.TemporaryDirectory(prefix="r31-t018-") as repo:
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.name", IDENT["name"])
        git(repo, "config", "user.email", IDENT["email"])

        write(repo, "notes.txt", "alpha\n"); git(repo, "add", "notes.txt")
        a = commit(repo, "A: create notes.txt")
        write(repo, "notes.txt", "beta\n", "a"); git(repo, "add", "notes.txt")
        b = commit(repo, "B: append beta")
        write(repo, "todo.txt", "one\n"); git(repo, "add", "todo.txt")
        c = commit(repo, "C: add todo.txt")
        git(repo, "branch", "topic", b)

        # --- the guide's sequence ---
        write(repo, "readme.txt", "hello\n"); git(repo, "add", "readme.txt")
        d_old = commit(repo, "Initial commit")           # commit -m 'Initial commit'
        write(repo, "forgotten_file", "oops\n")
        git(repo, "add", "forgotten_file")               # add forgotten_file
        if not OMIT:
            git(repo, "commit", "--amend")               # decisive command
        d_new = git(repo, "rev-parse", "HEAD")

        # --- assertions about Git state ---
        assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
        assert d_new != d_old, "amend must rewrite the commit (new object id)"
        assert git(repo, "rev-list", "--count", "main") == "4", "amend must replace, not add, a commit"
        assert git(repo, "rev-parse", "HEAD~1") == c, "amended commit parent must still be C"
        assert git(repo, "rev-list", "--max-parents=0", "main") == a, "root commit must remain A"
        assert git(repo, "rev-parse", "topic") == b, "topic must still point at B"
        files = git(repo, "ls-tree", "-r", "--name-only", "HEAD").split("\n")
        assert "forgotten_file" in files, "forgotten_file must be in the amended commit"
        assert git(repo, "log", "-1", "--format=%s") == "Initial commit", "message kept"
        assert git(repo, "log", "-1", "--format=%an <%ae>") == "Course Student <student@example.invalid>"
        assert git(repo, "status", "--porcelain") == "", "working tree must be clean"
        assert git(repo, "cat-file", "-p", f"{d_old}^{{tree}}") != \
            git(repo, "cat-file", "-p", f"{d_new}^{{tree}}"), "tree must differ from old commit"
        print(f"OK: A={a[:7]} B={b[:7]} C={c[:7]} old={d_old[:7]} amended={d_new[:7]}")
    assert not os.path.exists(repo), "temporary directory must be cleaned up"


def negative_control():
    env = {**os.environ, "CHECK_OMIT_AMEND": "1", "CHECK_NO_RECURSE": "1"}
    r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=env,
                       capture_output=True, text=True)
    assert r.returncode != 0, "check must FAIL when `git commit --amend` is omitted"
    print("OK: negative control failed as expected (amend omitted -> exit", r.returncode, ")")


if __name__ == "__main__":
    run()
    if not OMIT and not os.environ.get("CHECK_NO_RECURSE"):
        negative_control()
    print("ALL CHECKS PASSED")
