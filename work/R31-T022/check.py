#!/usr/bin/env python3
"""Check the JetBrains guide's staged-file commit transition."""
import json, os, pathlib, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
def git(repo,*args): return subprocess.run(["git",*args],cwd=repo,check=True,text=True,capture_output=True).stdout.strip()
with tempfile.TemporaryDirectory(prefix="progit-R31-T022-") as tmp:
 repo=pathlib.Path(tmp)/"repo";repo.mkdir();git(repo,"init","-b","main");git(repo,"config","user.name","Course Student");git(repo,"config","user.email","student@example.invalid")
 (repo/"notes.txt").write_text("alpha\n");git(repo,"add","notes.txt");git(repo,"commit","-m","A")
 b=git(repo,"rev-parse","HEAD");git(repo,"branch","topic",b)
 (repo/"notes.txt").open("a").write("beta\n");git(repo,"add","notes.txt");git(repo,"commit","-m","B")
 (repo/"todo.txt").write_text("one\n");git(repo,"add","todo.txt");git(repo,"commit","-m","C")
 c=git(repo,"rev-parse","HEAD");topic_before=git(repo,"rev-parse","topic");main_before=git(repo,"rev-parse","main")
 (repo/"todo.txt").write_text("review\n");git(repo,"add","todo.txt");git(repo,"commit","-m","D")
 actual={"main_moves":git(repo,"rev-parse","main")!=main_before,"topic_stays_at_B":git(repo,"rev-parse","topic")==topic_before==b,"head_attached_to_main":git(repo,"symbolic-ref","HEAD")=="refs/heads/main","new_commit_parent_is_C":git(repo,"rev-parse","HEAD^")==c,"commit_contains_file":"todo.txt" in git(repo,"ls-tree","--name-only","HEAD").splitlines(),"index_empty":git(repo,"diff","--cached","--name-only")=="","working_tree_clean":git(repo,"status","--porcelain")==""}
 expected={k:True for k in actual};assert actual==expected,f"expected {expected}, got {actual}"
 report={"git_version":git(repo,"--version"),"python_version":os.sys.version.split()[0],"input":"A/B/C history; topic at B; stage todo.txt and create D on main","expected":expected,"actual":actual}
 (ROOT/"work/R31-T022/results.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
