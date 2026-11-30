# R31-T018: Automated guide check for "undoing" (3 of 5)

**Base:** s-and-ai-ru-4/progit2 (organisation fork) <- **compare:** R31-T018 (from `student/2601010450`)

## What changed
- `tests/guides/test_undoing.py`: replays the guide's sequence (`git commit -m 'Initial commit'`, `git add forgotten_file`, `git commit --amend`) in a temporary repo and asserts Git state.
- `book/02-git-basics/sections/undoing.asc`: appended three AsciiDoc `//` comment lines saying how to run the check (no rendered change).
- `work/R31-T018/`: check.py, inputs, expected vs actual, tool versions, run outputs (evidence; remove from any later upstream branch).

## Fixture
main, author Course Student <student@example.invalid>; A creates notes.txt "alpha\n", B appends "beta\n", C adds todo.txt "one\n"; `topic` at B. No remote needed. Object IDs are captured dynamically.

## Assertions (11)
Branch is main; amend gives a new id; commit count stays 4; parent is C; root is A; topic still at B; forgotten_file in HEAD tree; message and author kept; tree differs from the old commit; working tree clean; temp dir removed.

## Done-when
- [x] Child git failures propagate (`check=True`), temp dir cleaned, and the check fails (exit 1) when `git commit --amend` is omitted (`CHECK_OMIT_AMEND=1`, also run automatically as a negative control).
- [x] Runs in a temporary repo with 11 state assertions.
- [ ] Rendering: only `//` comments added; please confirm with the AsciiDoc build.

Run: `python3 work/R31-T018/check.py` (outputs in work/R31-T018/run_output.txt)
