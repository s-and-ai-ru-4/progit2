#!/usr/bin/env python3
"""R31-T049: check the preconditions documented in client-hg.asc.

The Git-side preconditions (P5-P7) are always checked on a temporary Git
fixture. The full setup example (which needs hg and git-remote-hg) is run
only when those tools exist; otherwise it is reported as SKIPPED.
"""
import os
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

GUIDE = Path(__file__).resolve().parents[2] / "book/09-git-and-other-scms/sections/client-hg.asc"


def run(args, cwd, env, ok=(0,)):
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    assert r.returncode in ok, f"{args} exited {r.returncode}: {r.stderr}"
    return r


def check(label, expected, actual):
    print(f"{label}\n  expected: {expected!r}\n  actual:   {actual!r}")
    assert actual == expected, label


def global_config():
    r = subprocess.run(["git", "config", "--global", "--list"], capture_output=True, text=True)
    return r.returncode, r.stdout


def setup_example():
    text = GUIDE.read_text()
    part = text.split("===== Preconditions and Minimal Setup", 1)[1].split("===== Getting Started", 1)[0]
    return re.search(r"\[source,shell\]\n----\n(.*?)\n----", part, re.S).group(1)


def main():
    before = global_config()
    script = setup_example()
    for n in range(1, 8):
        assert re.search(rf"# P{n}\b", script), f"P{n} has no setup step"
    print("P1-P7 each have a step in the setup example")
    run(["bash", "-n", "-c", script], None, None)

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp, "home")
        home.mkdir()
        # Isolate the test from the user's global and system Git config.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(HOME=str(home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        repo = Path(tmp, "repo")

        def git(*args, ok=(0,)):
            return run(["git", *args], repo, env, ok).stdout.strip()

        run(["git", "init", "-q", "-b", "main", str(repo)], tmp, env)
        git("config", "--local", "user.name", "Course Student")
        git("config", "--local", "user.email", "student@example.invalid")

        def commit(msg):
            git("add", "-A")
            git("commit", "-qm", msg)
            return git("rev-parse", "HEAD")

        (repo / "notes.txt").write_text("alpha\n")
        a = commit("A")
        (repo / "notes.txt").write_text("alpha\nbeta\n")
        b = commit("B")
        git("branch", "topic")
        (repo / "todo.txt").write_text("one\n")
        c = commit("C")
        print(f"fixture: A={a} B={b} C={c}")

        check("P5 local user.name", "Course Student", git("config", "--local", "user.name"))
        check("P5 local user.email", "student@example.invalid", git("config", "--local", "user.email"))
        # The fixture uses 'main'; a git-remote-hg clone uses 'master'.
        check("current fixture branch", "main", git("symbolic-ref", "--short", "HEAD"))
        check("topic points at B", b, git("rev-parse", "topic"))
        check("main points at C", c, git("rev-parse", "main"))
        check("history is C, B, A", [c, b, a], git("rev-list", "HEAD").split())
        check("P7 nothing staged", "", git("diff", "--cached", "--name-only"))
        check("P7 no unstaged changes", "", git("diff", "--name-only"))

        (repo / "todo.txt").write_text("two\n")
        git("add", "todo.txt")
        check("P7 test detects a staged change", "todo.txt", git("diff", "--cached", "--name-only"))
        git("diff", "--cached", "--quiet", ok=(1,))

        missing = [t for t in ("hg", "git-remote-hg") if not shutil.which(t)]
        if subprocess.run(["python3", "-c", "import mercurial"], capture_output=True).returncode:
            missing.append("python mercurial library")
        if missing:
            print("SKIPPED: full hg clone example (P1-P4, P6 on a real clone). Missing: " + ", ".join(missing))
        else:
            env["TMPDIR"] = tmp
            print(run(["bash", "-c", script], tmp, env).stdout)
            print("PASS: full hg setup example")

    check("global Git config unchanged", True, global_config() == before)
    print("tools:", run(["git", "--version"], None, None).stdout.strip(), "| Python", platform.python_version())
    print("PASS: Git-side checks" + (" (hg example not tested)" if missing else ""))


if __name__ == "__main__":
    main()
