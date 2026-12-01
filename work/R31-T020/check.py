#!/usr/bin/env python3
"""Check the organization guide's branch-ref prediction exercise."""
import json, os, pathlib, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
def git(repo,*args): return subprocess.run(["git",*args],cwd=repo,check=True,text=True,capture_output=True).stdout.strip()
with tempfile.TemporaryDirectory(prefix="progit-R31-T020-") as tmp:
 repo=pathlib.Path(tmp)/"repo";repo.mkdir();git(repo,"init","-b","main");git(repo,"config","user.name","Course Student");git(repo,"config","user.email","student@example.invalid")
 (repo/"notes.txt").write_text("alpha\n");git(repo,"add","notes.txt");git(repo,"commit","-m","A")
 b=git(repo,"rev-parse","HEAD");git(repo,"branch","topic",b)
 (repo/"notes.txt").open("a").write("beta\n");git(repo,"add","notes.txt");git(repo,"commit","-m","B")
 (repo/"todo.txt").write_text("one\n");git(repo,"add","todo.txt");git(repo,"commit","-m","C")
 main_before=git(repo,"rev-parse","main");head_before=git(repo,"symbolic-ref","HEAD");count_before=git(repo,"rev-list","--count","--all");status_before=git(repo,"status","--porcelain")
 git(repo,"branch","team-review","main")
 actual={"new_ref_at_main":git(repo,"rev-parse","team-review")==main_before,"main_unchanged":git(repo,"rev-parse","main")==main_before,"head_stays_checked_out":git(repo,"symbolic-ref","HEAD")==head_before,"no_commit_created":git(repo,"rev-list","--count","--all")==count_before,"index_and_worktree_unchanged":git(repo,"status","--porcelain")==status_before}
 expected={k:True for k in actual};assert actual==expected,f"expected {expected}, got {actual}"
 report={"git_version":git(repo,"--version"),"python_version":os.sys.version.split()[0],"input":"A/B/C history; topic at B; predict then run git branch team-review main","expected":expected,"actual":actual}
 (ROOT/"work/R31-T020/results.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
