
import subprocess
import tempfile
from pathlib import Path


def run(cmd, cwd):
    return subprocess.run(
        cmd, cwd=cwd, check=True, text=True, capture_output=True
    ).stdout.strip()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "practice"
        repo.mkdir()

        # Initialize repo on main with required author
        run(["git", "init", "-b", "main"], cwd=repo)
        run(["git", "config", "user.name", "Course Student"], cwd=repo)
        run(["git", "config", "user.email", "student@example.invalid"], cwd=repo)

        # Commit A: notes.txt with alpha
        (repo / "notes.txt").write_text("alpha\n")
        run(["git", "add", "notes.txt"], cwd=repo)
        run(["git", "commit", "-m", "Commit A"], cwd=repo)
        commit_a = run(["git", "rev-parse", "HEAD"], cwd=repo)

        # Commit B: append beta to notes.txt and create branch topic at B
        (repo / "notes.txt").write_text("alpha\nbeta\n")
        run(["git", "add", "notes.txt"], cwd=repo)
        run(["git", "commit", "-m", "Commit B"], cwd=repo)
        commit_b = run(["git", "rev-parse", "HEAD"], cwd=repo)
        run(["git", "branch", "topic"], cwd=repo)

        # Commit C: todo.txt with one
        (repo / "todo.txt").write_text("one\n")
        run(["git", "add", "todo.txt"], cwd=repo)
        run(["git", "commit", "-m", "Commit C"], cwd=repo)
        commit_c = run(["git", "rev-parse", "HEAD"], cwd=repo)

        # BEFORE state: modify todo.txt in working tree without staging
        (repo / "todo.txt").write_text("one\ntwo\n")

        assert run(["git", "symbolic-ref", "--short", "HEAD"], cwd=repo) == "main"
        assert run(["git", "rev-parse", "main"], cwd=repo) == commit_c
        assert run(["git", "rev-parse", "topic"], cwd=repo) == commit_b
        assert run(["git", "diff", "--cached", "--name-only"], cwd=repo) == ""
        assert run(["git", "diff", "--name-only"], cwd=repo) == "todo.txt"

        # ACTION: Stage todo.txt and commit as D
        run(["git", "add", "todo.txt"], cwd=repo)
        run(["git", "commit", "-m", "Commit D"], cwd=repo)
        commit_d = run(["git", "rev-parse", "HEAD"], cwd=repo)

        # AFTER state checks
        assert commit_d != commit_c, "HEAD and main did not advance to new commit D"
        assert run(["git", "symbolic-ref", "--short", "HEAD"], cwd=repo) == "main"
        assert run(["git", "rev-parse", "main"], cwd=repo) == commit_d
        assert run(["git", "rev-parse", "topic"], cwd=repo) == commit_b
        assert run(["git", "diff", "--cached", "--name-only"], cwd=repo) == ""
        assert run(["git", "status", "--porcelain"], cwd=repo) == ""

        print("ALL CHECKS PASSED SUCCESSFULLY!")
        print(f"A={commit_a[:7]} -> B(topic)={commit_b[:7]} -> C={commit_c[:7]} -> D(HEAD->main)={commit_d[:7]}")


if __name__ == "__main__":
    main()