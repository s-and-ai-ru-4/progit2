#!/usr/bin/env python3
"""R31-T046: compare 'git add -A; git commit' with 'git commit -a'."""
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

        def git(repo, *args):
            return subprocess.run(["git", *args], cwd=repo, env=env, check=True,
                                  capture_output=True, text=True).stdout

        def oid(repo, rev):
            return git(repo, "rev-parse", rev).strip()

        def fixture(name):
            repo = Path(tmp, name)
            repo.mkdir()
            git(repo, "init", "-q", "-b", "main")
            git(repo, "config", "user.name", "Course Student")
            git(repo, "config", "user.email", "student@example.invalid")
            ids = []
            for msg, path, text in [("A", "notes.txt", "alpha\n"),
                                    ("B", "notes.txt", "alpha\nbeta\n"),
                                    ("C", "todo.txt", "one\n")]:
                (repo / path).write_text(text)
                git(repo, "add", path)
                git(repo, "commit", "-qm", msg)
                ids.append(oid(repo, "HEAD"))
                if msg == "B":
                    git(repo, "branch", "topic")
            (repo / "notes.txt").write_text("alpha\nbeta\ngamma\n")
            (repo / "new.txt").write_text("draft\n")
            return repo, ids

        one, ids_one = fixture("add-then-commit")
        two, ids_two = fixture("commit-a")
        print(f"inputs (A, B, C): first={ids_one} second={ids_two}")

        for rev in ("HEAD^{tree}", "topic^{tree}"):
            check(f"equivalent fixtures: {rev}", oid(one, rev), oid(two, rev))
        for args in (("status", "--short"), ("ls-files", "-s"), ("diff",)):
            check(f"equivalent fixtures: {' '.join(args)}", git(one, *args), git(two, *args))

        git(one, "add", "-A")
        git(one, "commit", "-qm", "Update notes")
        git(two, "commit", "-qam", "Update notes")

        for name, repo, ids in (("add -A", one, ids_one), ("commit -a", two, ids_two)):
            check(f"{name}: parent of new main is C", ids[2], oid(repo, "main^"))
            check(f"{name}: topic stays at B", ids[1], oid(repo, "topic"))
            check(f"{name}: modified file committed", "alpha\nbeta\ngamma\n",
                  git(repo, "show", "HEAD:notes.txt"))

        tree = ("ls-tree", "--name-only", "HEAD")
        check("add -A: tree", ["new.txt", "notes.txt", "todo.txt"], git(one, *tree).split())
        check("commit -a: tree", ["notes.txt", "todo.txt"], git(two, *tree).split())
        check("add -A: index", ["new.txt", "notes.txt", "todo.txt"], git(one, "ls-files").split())
        check("commit -a: index", ["notes.txt", "todo.txt"], git(two, "ls-files").split())
        check("add -A: status", "", git(one, "status", "--short"))
        check("commit -a: status", "?? new.txt\n", git(two, "status", "--short"))

    version = subprocess.run(["git", "--version"], check=True, capture_output=True, text=True).stdout.strip()
    print("tools:", version, "| Python", platform.python_version())
    print("PASS (command line only; Visual Studio Code was not tested)")


if __name__ == "__main__":
    main()
