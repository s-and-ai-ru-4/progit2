import json
import os
import platform
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / "work" / "R31-T044"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def git(repo, *args, env=None):
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True
    )
    if result.returncode:
        raise RuntimeError(
            f"git {' '.join(args)} failed:\n{result.stderr}"
        )
    return result.stdout.strip()


def main():
    config = json.loads(
        (TASK / "inputs" / "experiment.json").read_text()
    )

    author = config["superproject"]
    commits = config["commits"]
    subconfig = config["submodule"]

    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": author["author_name"],
        "GIT_AUTHOR_EMAIL": author["author_email"],
        "GIT_COMMITTER_NAME": author["author_name"],
        "GIT_COMMITTER_EMAIL": author["author_email"],
        "GIT_ALLOW_PROTOCOL": "file"
    })

    with tempfile.TemporaryDirectory(prefix="R31-T044-") as temp:
        base = Path(temp)
        remote = base / "DbConnector.git"
        source = base / "submodule-source"
        superproject = base / "superproject"

        # Create a bare submodule remote with main as its HEAD.
        git(base, "init", "--bare", "-b",
            subconfig["remote_default_branch"], str(remote), env=env)

        # Populate the submodule remote.
        source.mkdir()
        git(source, "init", "-b",
            subconfig["remote_default_branch"], env=env)
        (source / "README.md").write_text("DbConnector library\n")
        git(source, "add", "README.md", env=env)
        git(source, "commit", "-m", "Initial submodule commit", env=env)
        submodule_commit = git(source, "rev-parse", "HEAD")
        git(source, "remote", "add", "origin", str(remote), env=env)
        git(source, "push", "-u", "origin",
            subconfig["remote_default_branch"], env=env)
        git(remote, "symbolic-ref", "HEAD",
            f"refs/heads/{subconfig['remote_default_branch']}", env=env)

        # Create superproject and commits A, B, C.
        superproject.mkdir()
        git(superproject, "init", "-b",
            author["default_branch"], env=env)

        (superproject / "notes.txt").write_text(
            commits["A"]["notes.txt"]
        )
        git(superproject, "add", "notes.txt", env=env)
        git(superproject, "commit", "-m",
            commits["A"]["message"], env=env)
        commit_a = git(superproject, "rev-parse", "HEAD")

        (superproject / "notes.txt").write_text(
            commits["B"]["notes.txt"]
        )
        git(superproject, "add", "notes.txt", env=env)
        git(superproject, "commit", "-m",
            commits["B"]["message"], env=env)
        commit_b = git(superproject, "rev-parse", "HEAD")

        git(superproject, "branch",
            author["topic_branch"], commit_b, env=env)

        (superproject / "todo.txt").write_text(
            commits["C"]["todo.txt"]
        )
        git(superproject, "add", "todo.txt", env=env)
        git(superproject, "commit", "-m",
            commits["C"]["message"], env=env)
        commit_c = git(superproject, "rev-parse", "HEAD")

        # Switch to topic before adding the submodule.
        git(superproject, "switch", author["topic_branch"], env=env)

        remote_url = remote.resolve().as_uri()
        git(superproject, "submodule", "add",
            remote_url, subconfig["path"], env=env)

        current_branch = git(
            superproject, "branch", "--show-current", env=env
        )
        topic_head = git(superproject, "rev-parse", "HEAD", env=env)
        main_head = git(
            superproject, "rev-parse",
            f"refs/heads/{author['default_branch']}", env=env
        )
        submodule_head = git(
            superproject / subconfig["path"], "rev-parse", "HEAD", env=env
        )
        remote_head = git(
            remote, "symbolic-ref", "HEAD", env=env
        )
        staged = git(
            superproject, "diff", "--cached", "--name-only", env=env
        ).splitlines()
        gitlink = git(
            superproject, "ls-files", "--stage",
            subconfig["path"], env=env
        )
        gitmodules = (superproject / ".gitmodules").read_text()
        submodule_url = git(
            superproject, "config", "-f", ".gitmodules",
            f"submodule.{subconfig['name']}.url", env=env
        )

        checks = {
            "commit_A_created": bool(commit_a),
            "commit_B_created": bool(commit_b),
            "commit_C_created": bool(commit_c),
            "topic_branch_starts_at_B": topic_head == commit_b,
            "main_branch_remains_at_C": main_head == commit_c,
            "submodule_remote_default_is_main":
                remote_head == f"refs/heads/{subconfig['remote_default_branch']}",
            "submodule_checkout_matches_remote_main":
                submodule_head == submodule_commit,
            "submodule_added_on_topic":
                current_branch == author["topic_branch"],
            "gitmodules_staged": ".gitmodules" in staged,
            "submodule_gitlink_staged":
                any(line.startswith("160000 ") for line in [gitlink]),
            "gitlink_points_to_submodule_commit":
                submodule_commit in gitlink,
            "gitmodules_contains_remote_url":
                submodule_url == remote_url,
            "working_tree_has_no_unstaged_changes":
                git(superproject, "diff", "--name-only", env=env) == ""
        }

        actual = {
            "checks": checks,
            "evidence": {
                "commit_A": commit_a,
                "commit_B": commit_b,
                "commit_C": commit_c,
                "main_head_after_add": main_head,
                "topic_head_after_add": topic_head,
                "current_branch": current_branch,
                "submodule_remote_HEAD": remote_head,
                "submodule_commit": submodule_commit,
                "submodule_checkout": submodule_head,
                "staged_files": staged,
                "gitlink": gitlink,
                "gitmodules": gitmodules,
                "submodule_url": submodule_url
            }
        }

    failed = [name for name, passed in checks.items() if not passed]

    expected = {
        "current_branch": "topic",
        "main_branch": "C",
        "topic_branch": "B",
        "submodule_remote_default_branch": "main",
        "submodule_checkout": "remote main commit",
        "staged_files": [".gitmodules", subconfig["path"]],
        "gitlink_mode": "160000",
        "all_checks_expected_to_pass": True
    }

    write_json(TASK / "expected" / "expected-results.json", expected)
    write_json(TASK / "actual" / "actual-results.json", actual)

    versions = subprocess.run(
        ["git", "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()
    (TASK / "actual" / "tool-versions.txt").write_text(
        f"{versions}\nPython {platform.python_version()}\n"
    )

    summary = {
        "total_checks": len(checks),
        "passed": len(checks) - len(failed),
        "failed": len(failed),
        "failed_checks": failed,
        "result": "PASS" if not failed else "FAIL"
    }
    write_json(TASK / "actual" / "test-summary.json", summary)
    print(json.dumps(summary, indent=2))

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
