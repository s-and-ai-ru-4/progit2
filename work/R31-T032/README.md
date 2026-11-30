# R31-T032 · Default fetch refspec

Run `python3 work/R31-T032/check.py` from the repository root. The check uses a temporary working repository and a bare repository reached over a `file://` URL. It creates both repositories locally and cleans them up on exit.

| Input | Value |
| --- | --- |
| Author | Course Student <student@example.invalid> |
| A | Creates `notes.txt` with `alpha\n` |
| B | Appends `beta\n` to `notes.txt` and marks the tip of `topic` |
| C | Creates `todo.txt` with `one\n` and marks the tip of `main` |

The bare remote starts with both branches at the same tips. The check compares the local state before adding `origin`, before and after `git fetch origin`, and after reading the log. [results.txt](results.txt) records the dynamically resolved object IDs, expected and actual values, and Python and Git versions.

The full book rendered to HTML with the repository's pinned Asciidoctor 2.0.22 and `--failure-level WARN` after generating the contributors include with `rake book/contributors.txt`. The rendered HTML contains the diagram, log examples, and the existing cross-reference target.
