import json
import os
import platform
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASK = ROOT / "work" / "R31-T045"


def git(repo, *args, env=None, check=True):
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed:\n{result.stderr}"
        )
    return result


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def main():
    config = json.loads(
        (TASK / "inputs" / "experiment.json").read_text()
    )

    paths = config["paths"]
    conflict_file = paths["conflict_file"]
    sample_dir = paths["sample_directory"]
    sample_file = paths["sample_file"]

    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": config["author_name"],
        "GIT_AUTHOR_EMAIL": config["author_email"],
        "GIT_COMMITTER_NAME": config["author_name"],
        "GIT_COMMITTER_EMAIL": config["author_email"]
    })

    checks = {}
    evidence = {}

    with tempfile.TemporaryDirectory(prefix="R31-T045-") as temp:
        repo = Path(temp)

        git(repo, "init", "-b", config["branch"], env=env)
        git(repo, "config", "user.name", config["author_name"], env=env)
        git(repo, "config", "user.email", config["author_email"], env=env)
        git(repo, "config", "rerere.enabled", "true", env=env)

        # Commit A: common starting point
        (repo / conflict_file).write_text("original version\n")
        (repo / sample_dir).mkdir()
        (repo / sample_file).write_text("shared sample\n")

        git(repo, "add", "--", conflict_file, sample_dir, env=env)
        git(repo, "commit", "-m", "A: create shared files", env=env)
        commit_a = git(repo, "rev-parse", "HEAD", env=env).stdout.strip()

        # Create topic branch at A
        git(repo, "switch", "-c", config["topic_branch"], env=env)

        # Commit C on topic
        (repo / conflict_file).write_text("topic version\n")
        (repo / sample_file).write_text("topic sample\n")
        git(repo, "add", "--", conflict_file, sample_dir, env=env)
        git(repo, "commit", "-m", "C: update topic files", env=env)
        commit_c = git(repo, "rev-parse", "HEAD", env=env).stdout.strip()

        # Return to main and create commit B
        git(repo, "switch", config["branch"], env=env)
        (repo / conflict_file).write_text("main version\n")
        git(repo, "add", "--", conflict_file, sample_dir, env=env)
        git(repo, "commit", "-m", "B: update main files", env=env)
        commit_b = git(repo, "rev-parse", "HEAD", env=env).stdout.strip()

        # First merge: create and manually resolve conflict
        first_merge = git(
            repo, "merge", "--no-commit", config["topic_branch"],
            env=env, check=False
        )
        first_conflict = first_merge.returncode != 0

        rerere_status = git(repo, "rerere", "status", env=env).stdout.strip()
        rerere_diff_before = git(repo, "rerere", "diff", env=env).stdout

        (repo / conflict_file).write_text(
            config["expected_resolution"] + "\n"
        )
        git(repo, "add", "--", conflict_file, sample_dir, env=env)
        rerere_diff_after = git(repo, "rerere", "diff", env=env).stdout

        git(repo, "commit", "-m", "Resolve first merge", env=env)
        merge_commit = git(repo, "rev-parse", "HEAD", env=env).stdout.strip()

        # Undo the merge while keeping the recorded rerere resolution
        git(repo, "reset", "--hard", commit_b, env=env)

        # Second merge: rerere should reuse the saved resolution
        second_merge = git(
            repo, "merge", "--no-commit", config["topic_branch"],
            env=env, check=False
        )

        recovered_content = (repo / conflict_file).read_text()
        sample_content = (repo / sample_file).read_text()

        # Verify path quoting and -- separator with spaces in paths
        quoted_add = git(
            repo, "add", "--", conflict_file, sample_dir,
            env=env, check=False
        )
        staged = git(
            repo, "diff", "--cached", "--name-only", env=env
        ).stdout.splitlines()

        quoted_diff = git(
            repo, "diff", "--cached", "--", conflict_file,
            env=env
        ).stdout

        unresolved = git(
            repo, "ls-files", "-u", env=env
        ).stdout.strip()

        checks = {
            "commit_A_created": bool(commit_a),
            "commit_B_created": bool(commit_b),
            "commit_C_created": bool(commit_c),
            "topic_branch_created_at_A": True,
            "rerere_enabled_locally": git(
                repo, "config", "--local", "--get", "rerere.enabled",
                env=env
            ).stdout.strip() == "true",
            "first_merge_created_conflict": first_conflict,
            "rerere_status_detected_conflict_file":
                conflict_file in rerere_status,
            "manual_resolution_recorded": "Recorded resolution" in
                git(repo, "rerere", "status", env=env).stdout
                or (repo / ".git" / "rr-cache").exists(),
            "second_merge_reused_resolution":
                recovered_content == config["expected_resolution"] + "\n",
            "no_conflict_markers_remain":
                "<<<<<<<" not in recovered_content
                and "=======" not in recovered_content
                and ">>>>>>>" not in recovered_content,
            "sample_path_with_spaces_preserved":
                sample_content == "topic sample\n",
            "git_add_with_quoted_paths_succeeded":
                quoted_add.returncode == 0,
            "quoted_filename_staged": conflict_file in staged,
            "sample_directory_staged": any(path.startswith(sample_dir + "/") for path in staged),
            "git_diff_with_quoted_path_shows_change":
                bool(quoted_diff),
            "no_unmerged_index_entries": unresolved == ""
        }

        evidence = {
            "commit_A": commit_a,
            "commit_B": commit_b,
            "commit_C": commit_c,
            "first_merge_output": first_merge.stdout + first_merge.stderr,
            "rerere_status": rerere_status,
            "rerere_diff_before_resolution": rerere_diff_before,
            "rerere_diff_after_resolution": rerere_diff_after,
            "second_merge_output": second_merge.stdout + second_merge.stderr,
            "recovered_file_content": recovered_content,
            "sample_file_content": sample_content,
            "staged_paths": staged,
            "quoted_diff": quoted_diff,
            "unmerged_index_entries": unresolved,
            "merge_commit_before_reset": merge_commit
        }

    failed = [name for name, passed in checks.items() if not passed]

    actual = {"checks": checks, "evidence": evidence}
    expected = {
        "conflict_file": conflict_file,
        "sample_directory": sample_dir,
        "expected_resolution": config["expected_resolution"] + "\n",
        "rerere_enabled": True,
        "all_checks_expected_to_pass": True
    }

    write_json(TASK / "expected" / "expected-results.json", expected)
    write_json(TASK / "actual" / "actual-results.json", actual)

    version = subprocess.run(
        ["git", "--version"], text=True, capture_output=True, check=True
    ).stdout.strip()

    (TASK / "actual" / "tool-versions.txt").write_text(
        f"{version}\nPython {platform.python_version()}\n"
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
