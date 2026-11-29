# R31-T026: reproducible coursework evidence

Assignment: https://github.com/s-and-ai-ru-4/progit2/issues/23

Student: Uday Saha (2601010371). Guide: `book/A-git-in-other-environments/sections/guis.asc`.

Run from the repository root:

```sh
python3 work/R31-T026/check.py
```

The check exits nonzero on an unexpected child exit or failed state assertion.
`results.json` records the executed commands, input contents, expected and actual
results, and Git/Python versions from the successful run (11 checks).
Temporary paths are replaced with `<temporary directory>` in the report.

Each fixture uses a temporary `main` repository and local identity
`Course Student <student@example.invalid>`. A creates `notes.txt` with `alpha\n`,
B appends `beta\n`, C adds `todo.txt` with `one\n`, and `topic` points to B.
Object IDs are discovered at runtime. Global and system Git configuration are
excluded from the subprocess environment; no user configuration is modified.
All temporary repositories are removed on success or failure.

The PR is based on the assigned `student/2601010371` branch, with this task's
change alone on `R31-T026`. Coursework evidence belongs in the course-fork PR;
remove `work/R31-T026/` from any later upstream contribution.

Scope: tests the `git log` repository prerequisite behind `gitk`, not the graphical application or display server.
