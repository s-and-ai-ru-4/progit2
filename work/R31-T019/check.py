#!/usr/bin/env python3
"""Verify the PowerShell guide's repository and local-config setup example."""
import json, os, pathlib, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
def git(repo,*args): return subprocess.run(["git",*args],cwd=repo,check=True,text=True,capture_output=True).stdout.strip()
source=(ROOT/"book/A-git-in-other-environments/sections/powershell.asc").read_text()
for phrase in ("git --version", "git status --short --branch", "git branch --show-current", "git config --local user.name", "git config --local user.email", "work/R31-T019/check.py"):
    assert phrase in source, f"missing documented prerequisite/setup step: {phrase}"
with tempfile.TemporaryDirectory(prefix="progit-R31-T019-") as tmp:
    repo=pathlib.Path(tmp)/"repo"; repo.mkdir(); git(repo,"init","-b","main")
    git(repo,"config","user.name","Course Student"); git(repo,"config","user.email","student@example.invalid")
    (repo/"notes.txt").write_text("alpha\n"); git(repo,"add","notes.txt"); git(repo,"commit","-m","A")
    b=git(repo,"rev-parse","HEAD"); git(repo,"branch","topic",b)
    (repo/"notes.txt").open("a").write("beta\n"); git(repo,"add","notes.txt"); git(repo,"commit","-m","B")
    (repo/"todo.txt").write_text("one\n"); git(repo,"add","todo.txt"); git(repo,"commit","-m","C")
    git(repo,"config","--local","user.name","Course Student"); git(repo,"config","--local","user.email","student@example.invalid")
    actual={"branch_is_main":git(repo,"branch","--show-current")=="main","local_name":git(repo,"config","--local","user.name")=="Course Student","local_email":git(repo,"config","--local","user.email")=="student@example.invalid","topic_at_B":git(repo,"rev-parse","topic")==b,"status_clean":git(repo,"status","--porcelain")==""}
    expected={k:True for k in actual}; assert actual==expected, f"expected {expected}, got {actual}"
    report={"git_version":git(repo,"--version"),"python_version":os.sys.version.split()[0],"input":"temporary main repo; configure name/email with --local; verify branch, identity, ref and clean status","expected":expected,"actual":actual}
    (ROOT/"work/R31-T019/results.json").write_text(json.dumps(report,indent=2)+"\n"); print(json.dumps(report,indent=2))
