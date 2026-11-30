# R31-T030 · Recover an accidentally changed author name

Run `python3 work/R31-T030/check.py` from the repository root. It creates an isolated temporary Git repository and writes only repository-local configuration. It uses no remote.

| Input | Value |
| --- | --- |
| Author | Course Student <student@example.invalid> |
| A | Creates `notes.txt` with `alpha\n` |
| B | Appends `beta\n` to `notes.txt` and is the tip of `topic` |
| C | Creates `todo.txt` with `one\n` and is the tip of `main` |

The check saves the local author name, commit, and tree. It sets the name to `Wrong Name`, then restores the saved name. The configured identity changes while the recorded authors, refs, tree, index, and file bytes stay intact. [results.txt](results.txt) records Git and Python versions and expected and actual state.

The full book rendered to HTML using Asciidoctor 2.0.22 with `--failure-level WARN`.
