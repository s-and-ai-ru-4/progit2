#!/usr/bin/env bash
# Run from the root of YOUR clone of s-and-ai-ru-4/progit2 (unzip this folder's contents into it first).
set -euo pipefail
git fetch origin
git switch student/2601010450
git switch -c R31-T018
cat patches/undoing-asc-note.txt >> book/02-git-basics/sections/undoing.asc   # AsciiDoc // comments: rendering unchanged
python3 work/R31-T018/check.py
git add tests/guides/test_undoing.py book/02-git-basics/sections/undoing.asc work/R31-T018
git commit -m "Add automated guide check for undoing (git commit --amend)"
git push -u origin R31-T018
echo "Now open a PR: base = s-and-ai-ru-4/progit2 (the organisation fork, NOT progit/progit2), compare = R31-T018"
