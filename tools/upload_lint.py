#!/usr/bin/env python3
"""Local upload check: what the league's upload validation wants (docs/florent-docs.md, "Bot requirements" and "Upload limits"),
so a bot that the local engine accepts but the server rejects is found before submission.

  python3 -I tools/upload_lint.py PATH       PATH is a bot folder, or one .py file (checked as a virtual folder whose main.py it is)
  exit status 0: no problem, 1: problems printed, 2: usage error.

Checks (every one is a failure, none a warning):
  - main.py at the root of the folder, with a top-level `class Player` (ast: a class statement at module level, literally;
    `Player = make_player(...)` does not count);
  - no code that builds or loads other code at run time, in any .py file of the folder: the names exec, eval, compile,
    __import__, __builtins__; imports of marshal, importlib, builtins; types.CodeType (also `from types import CodeType` or *);
    `compile` is accepted only as `re.compile` (or `from re import compile`); getattr-style lookups of those names by string;
  - no native extensions (.so .pyd .dylib .dll) anywhere in the folder (also inside __pycache__);
  - at most 500 files, archive at most 5 MB (zipped here with deflate), at most 50 MB uncompressed. The limits are read as decimal
    MB (5,000,000 / 50,000,000 bytes), the stricter reading of "MB". `__pycache__` folders and *.pyc files are left out of the count
    and the sizes (the CLI's own exclusions are not documented: unverified);
  - no path traversal in archive entry names (a `..` part or an absolute name), no symbolic link in the folder;
  - no `finally`, no bare `except:` and no `except BaseException` (alone or in a tuple) in any .py file of the folder:
    the run/upload validator rejects every such file, imported or not (rules/register.jsonl R-CPU-02, engine "partly":
    the local validator; the server's upload check is not probed, read strictly; review F13 of
    experiments/2026-11-22-v15-review).
A syntax error is a failure (the server runs Python 3.12 or 3.13). The scan is static: it cannot see code that is assembled from
strings by other means. Standard library only."""
import ast
import io
import os
import sys
import zipfile

NATIVE = (".so", ".pyd", ".dylib", ".dll")
MAX_FILES = 500
MAX_ZIP = 5 * 1000 * 1000
MAX_RAW = 50 * 1000 * 1000
BANNED_NAMES = ("exec", "eval", "compile", "__import__", "__builtins__", "builtins", "marshal", "importlib")
BANNED_MODULES = ("marshal", "importlib", "builtins")
LOOKUPS = ("getattr", "setattr", "hasattr", "delattr")


def _scan_source(rel, text):
    """Problems of one .py file's text. `rel` is the name shown in the messages."""
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError as e:
        return ["%s:%s: syntax error (%s)" % (rel, e.lineno, e.msg)]
    probs = []
    re_names, compile_ok = set(), False
    for node in ast.walk(tree):                         # first pass: how `re` and `compile` are bound
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name == "re":
                    re_names.add(a.asname or "re")
        elif isinstance(node, ast.ImportFrom) and node.module == "re":
            for a in node.names:
                if a.name == "compile" and a.asname is None:
                    compile_ok = True

    def bad(node, what):
        probs.append("%s:%d: %s" % (rel, getattr(node, "lineno", 0), what))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] in BANNED_MODULES:
                    bad(node, "import of %s" % a.name)
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in BANNED_MODULES:
                bad(node, "import from %s" % node.module)
            if root == "types" and any(a.name in ("CodeType", "*") for a in node.names):
                bad(node, "import of types.CodeType")
        elif isinstance(node, ast.Name):
            if node.id in BANNED_NAMES and not (node.id == "compile" and compile_ok):
                bad(node, "use of %s" % node.id)
        elif isinstance(node, ast.Attribute):
            if node.attr in ("__import__", "__builtins__", "CodeType"):
                bad(node, "use of .%s" % node.attr)
            elif node.attr == "compile" and not (isinstance(node.value, ast.Name) and node.value.id in re_names):
                bad(node, "use of .compile on something other than re")
        elif isinstance(node, (ast.Try,) + ((ast.TryStar,) if hasattr(ast, "TryStar") else ())) and node.finalbody:
            bad(node.finalbody[0], "finally (R-CPU-02)")
        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                bad(node, "bare except (R-CPU-02)")
            else:
                ts = node.type.elts if isinstance(node.type, ast.Tuple) else [node.type]
                for t in ts:
                    nm = t.id if isinstance(t, ast.Name) else (t.attr if isinstance(t, ast.Attribute) else None)
                    if nm == "BaseException":
                        bad(node, "except BaseException (R-CPU-02)")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in LOOKUPS:
            if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and node.args[1].value in BANNED_NAMES + ("CodeType",):
                bad(node, "%s lookup of %s by string" % (node.func.id, node.args[1].value))
    return probs


def _has_player(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    return any(isinstance(n, ast.ClassDef) and n.name == "Player" for n in tree.body)


def _entries(path):
    """-> (problems, [(archive name, real path or None, bytes or None)]). A single file is a virtual folder holding main.py."""
    probs, out = [], []
    if os.path.isfile(path):
        with open(path, "rb") as f:
            out.append(("main.py", path, f.read()))
        return probs, out
    for dp, dns, fns in os.walk(path):
        dns.sort()
        for dn in list(dns):
            if os.path.islink(os.path.join(dp, dn)):
                probs.append("symbolic link %s" % os.path.relpath(os.path.join(dp, dn), path))
                dns.remove(dn)
        for fn in sorted(fns):
            fp = os.path.join(dp, fn)
            rel = os.path.relpath(fp, path).replace(os.sep, "/")
            if os.path.islink(fp):
                probs.append("symbolic link %s" % rel)
                continue
            with open(fp, "rb") as f:
                out.append((rel, fp, f.read()))
    return probs, out


def lint(path):
    """-> list of problem strings (empty = the upload check would accept it)."""
    if not os.path.exists(path):
        return ["%s does not exist" % path]
    probs, ents = _entries(path)
    counted = [e for e in ents if "__pycache__/" not in "/" + e[0] and not e[0].endswith(".pyc")]
    names = [e[0] for e in ents]
    for n in names:
        if n.startswith("/") or ".." in n.split("/"):
            probs.append("path traversal or absolute name in archive entry %s" % n)
        if n.lower().endswith(NATIVE):
            probs.append("native extension %s" % n)
    if "main.py" not in names:
        probs.append("main.py is missing at the root")
    else:
        text = dict((e[0], e[2]) for e in ents)["main.py"].decode("utf-8", errors="replace")
        if not _has_player(text) and not any(p.endswith("syntax error") or "syntax error" in p for p in _scan_source("main.py", text)):
            probs.append("main.py must define a top-level `class Player` (a `class Player` statement at module level)")
    for name, _, data in counted:
        if name.endswith(".py"):
            probs += _scan_source(name, data.decode("utf-8", errors="replace"))
    if len(counted) > MAX_FILES:
        probs.append("%d files (limit %d)" % (len(counted), MAX_FILES))
    raw = sum(len(e[2]) for e in counted)
    if raw > MAX_RAW:
        probs.append("%d bytes uncompressed (limit %d)" % (raw, MAX_RAW))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, _, data in counted:
            z.writestr(name, data)
    if buf.tell() > MAX_ZIP:
        probs.append("archive %d bytes zipped (limit %d)" % (buf.tell(), MAX_ZIP))
    return probs


def main(argv):
    if len(argv) != 1:
        print("usage: python3 -I tools/upload_lint.py PATH")
        return 2
    probs = lint(argv[0])
    for p in probs:
        print("PROBLEM", p)
    print("upload_lint: %d problem(s) in %s" % (len(probs), argv[0]))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
