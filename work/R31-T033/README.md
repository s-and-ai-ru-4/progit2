# R31-T033 · Recover the default branch after inspecting a remote branch

Run `python3 work/R31-T033/check.py` from the repository root. The check uses a temporary source repository, a bare remote, and a clone made over a `file://` URL. It requires no Perforce server.

| Input | Value |
| --- | --- |
| Author | Course Student <student@example.invalid> |
| A | Creates `notes.txt` with `alpha\n` |
| B | Appends `beta\n` to `notes.txt` and is the tip of `topic` |
| C | Creates `todo.txt` with `one\n` and is the tip of `main` |

The mistake is checking out `origin/topic` directly after cloning. The recovery is `git switch main`. [results.txt](results.txt) records tool versions, object IDs, and expected and actual state.

The full book was rendered to HTML using Asciidoctor 2.0.22 with `--failure-level WARN`. The recovery heading and commands appear in the Git Fusion section alongside the existing clone examples.
