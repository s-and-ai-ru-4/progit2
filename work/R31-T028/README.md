# R31-T028: reproducible coursework evidence

Assignment: https://github.com/s-and-ai-ru-4/progit2/issues/25

Student: Uday Saha (2601010371). Guide: `book/10-git-internals/sections/refs.asc`.

Run from the repository root:

```sh
python3 work/R31-T028/check.py
```

The check exits nonzero on an unexpected child exit or failed state assertion.
`results.json` records the executed commands, input contents, expected and actual
results, and Git/Python versions from the successful run (17 checks).
Temporary paths are replaced with `<temporary directory>` in the report.

Each fixture uses a temporary `main` repository and local identity
`Course Student <student@example.invalid>`. A creates `notes.txt` with `alpha\n`,
B appends `beta\n`, C adds `todo.txt` with `one\n`, and `topic` points to B.
Object IDs are discovered at runtime. Global and system Git configuration are
excluded from the subprocess environment; no user configuration is modified.
All temporary repositories are removed on success or failure.

The PR is based on the assigned `student/2601010371` branch, with this task's
change alone on `R31-T028`. Coursework evidence belongs in the course-fork PR;
remove `work/R31-T028/` from any later upstream contribution.

The reusable test is `tests/guides/refs.py`. The wrapper also runs its `--omit-update` negative control and requires an assertion failure plus temporary-directory cleanup.
