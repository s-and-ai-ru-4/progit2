# R31-T034 · Push a named branch from a different checkout

Run `python3 work/R31-T034/check.py` from the repository root. The check builds a temporary working repository and a bare hub connected by a `file://` URL.

| Input | Value |
| --- | --- |
| Author | Course Student <student@example.invalid> |
| A | Creates `notes.txt` with `alpha\n` |
| B | Appends `beta\n` to `notes.txt` and is the tip of local `topic` |
| C | Creates `todo.txt` with `one\n` and is the tip of local `main` |

The hub starts with `main` and `topic` at B. With local `topic` checked out, the test runs `git push origin refs/heads/main:refs/heads/main`. The hub's `main` and local `origin/main` advance to C. The other branch tips and checkout stay fixed. [results.txt](results.txt) records Git and Python versions, resolved object IDs, and expected and actual values.

The full book rendered to HTML using Asciidoctor 2.0.22 with `--failure-level WARN`. The command and existing workflow cross-references are present in the rendered chapter.
