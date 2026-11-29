# R31-T024: reproducible coursework evidence

Assignment: https://github.com/s-and-ai-ru-4/progit2/issues/21

Student: Uday Saha (2601010371). Guide: `book/03-git-branching/sections/branch-management.asc`.

Run from the repository root:

```sh
python3 work/R31-T024/check.py
```

The check exits nonzero on an unexpected child exit or failed state assertion.
`results.json` records the executed commands, input contents, expected and actual
results, and Git/Python versions from the successful run (15 checks).
Temporary paths are replaced with `<temporary directory>` in the report.

Each fixture uses a temporary `main` repository and local identity
`Course Student <student@example.invalid>`. A creates `notes.txt` with `alpha\n`,
B appends `beta\n`, C adds `todo.txt` with `one\n`, and `topic` points to B.
Object IDs are discovered at runtime. Global and system Git configuration are
excluded from the subprocess environment; no user configuration is modified.
All temporary repositories are removed on success or failure.

The PR is based on the assigned `student/2601010371` branch, with this task's
change alone on `R31-T024`. Coursework evidence belongs in the course-fork PR;
remove `work/R31-T024/` from any later upstream contribution.
