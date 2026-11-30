# R31-T029 · Predict a mixed reset

Run `python3 work/R31-T029/check.py` from the repository root. The temporary repository uses author Course Student <student@example.invalid>. Commit A creates `notes.txt` with `alpha\n`, B appends `beta\n`, and C creates `todo.txt` with `one\n`. The exercise starts with a clean checkout of `main` at C and `topic` at B.

`git reset --mixed topic` moves `main` to B and replaces the index with B's tree. The working files keep their bytes, so `todo.txt` becomes untracked. [results.txt](results.txt) records expected and actual state, dynamically resolved object IDs, and the Python and Git versions.

The full book rendered to HTML using Asciidoctor 2.0.22 with `--failure-level WARN`.
