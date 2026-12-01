#!/usr/bin/env python3
"""Check git grep's working-tree and explicit local-ref behavior."""
import json, os, pathlib, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
def git(repo,*args): return subprocess.run(["git",*args],cwd=repo,check=True,text=True,capture_output=True).stdout.strip()
with tempfile.TemporaryDirectory(prefix="progit-R31-T023-") as tmp:
 repo=pathlib.Path(tmp)/"repo";repo.mkdir();git(repo,"init","-b","main");git(repo,"config","user.name","Course Student");git(repo,"config","user.email","student@example.invalid")
 (repo/"notes.txt").write_text("alpha\n");git(repo,"add","notes.txt");git(repo,"commit","-m","A")
 (repo/"notes.txt").open("a").write("beta\n");git(repo,"add","notes.txt");git(repo,"commit","-m","B");b=git(repo,"rev-parse","HEAD");git(repo,"branch","topic",b)
 (repo/"todo.txt").write_text("one\n");git(repo,"add","todo.txt");git(repo,"commit","-m","C")
 main_before=git(repo,"rev-parse","main");topic_before=git(repo,"rev-parse","topic");git(repo,"switch","topic")
 working=subprocess.run(["git","grep","-n","beta"],cwd=repo,text=True,capture_output=True)
 main_search=subprocess.run(["git","grep","-n","one","main"],cwd=repo,text=True,capture_output=True)
 topic_search=subprocess.run(["git","grep","-n","one","topic"],cwd=repo,text=True,capture_output=True)
 actual={"working_tree_finds_beta":working.returncode==0 and "notes.txt:2:beta" in working.stdout,"main_tree_finds_one":main_search.returncode==0 and "todo.txt:1:one" in main_search.stdout,"topic_tree_has_no_one":topic_search.returncode==1 and topic_search.stdout=="","main_ref_unchanged":git(repo,"rev-parse","main")==main_before,"topic_ref_unchanged":git(repo,"rev-parse","topic")==topic_before,"current_branch_topic":git(repo,"branch","--show-current")=="topic"}
 expected={k:True for k in actual};assert actual==expected,f"expected {expected}, got {actual}"
 report={"git_version":git(repo,"--version"),"python_version":os.sys.version.split()[0],"input":"A/B/C history; topic at B; checkout topic; compare git grep beta, git grep one main, git grep one topic","expected":expected,"actual":actual}
 (ROOT/"work/R31-T023/results.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
