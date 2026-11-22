#!/usr/bin/env python3
"""The identity grid ran on scratch copies (mkbots3.py). This checks that the committed bot folders are the same code as
those copies: for every .py of bots/<v>, the ast of the repo file equals the ast of the copy (comments are not in the
ast; docstrings are). Files only in the copy are the id_* identity entries.
  python3 -I ast_same.py COPY_ROOT"""
import ast
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
bad = 0
for v in ("v14", "v15"):
    a, b = os.path.join(ROOT, "bots", v), os.path.join(sys.argv[1], v)
    fa = sorted(f for f in os.listdir(a) if f.endswith(".py"))
    fb = sorted(f for f in os.listdir(b) if f.endswith(".py") and not f.startswith("id_"))
    if fa != fb:
        print(v, "file lists differ:", sorted(set(fa) ^ set(fb)))
        bad += 1
    diff = [f for f in fa if f in fb and ast.dump(ast.parse(open(os.path.join(a, f)).read())) !=
            ast.dump(ast.parse(open(os.path.join(b, f)).read()))]
    text = [f for f in fa if f in fb and open(os.path.join(a, f)).read() != open(os.path.join(b, f)).read()]
    print("%s: %d files, ast differs: %s; text differs (comments only when ast is equal): %s" % (
        v, len(fa), diff or "none", text or "none"))
    bad += len(diff)
print("ast_same: %d problem(s)" % bad)
sys.exit(1 if bad else 0)
