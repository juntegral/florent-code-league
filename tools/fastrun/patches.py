"""Main-interpreter memo for the engine's bot-source check (warm worker only).

What it speeds up: before every game the engine checks each bot's sources in the MAIN interpreter with a Python
snippet embedded in fcode_engine*.so (`strings` shows it): for each module, `tree = ast.parse(source, filename=fpath)`
then `for node in ast.walk(tree): ...` rejecting `finally`, bare `except:` and non-allowed exception names. In a
worker that plays many games with the same bots, this parses the same sources every game (measured: 265 parse calls,
0.6 s of parse alone, per v16-v15 game; README "검사 메모").

What it changes: `ast.parse` and `ast.walk` of the main interpreter's `ast` module only, and only for filenames that
start with "<bot>/" (the check's own naming, fpath = f'<bot>/{mod}.py'). The parse result is kept by the exact
(source, filename, arguments) and returned again; `ast.walk` of such a tree returns the node list walked the first
time. The check only reads the tree, so its outcome is the same. Bots never see this module: they run in
subinterpreters, each with its own `ast` (sys.modules is per interpreter).
Nothing else is patched; tools/fastrun/verify.py compares the games against `fcode run`.
"""
import ast

_orig_parse = ast.parse
_orig_walk = ast.walk
_trees = {}     # (source, filename, mode, type_comments, feature_version, optimize) -> tree
_walks = {}     # id(tree) -> (tree, tuple(nodes))
stats = {"parse_hit": 0, "parse_miss": 0, "walk_hit": 0}


def _parse(source, filename="<unknown>", mode="exec", *, type_comments=False, feature_version=None, optimize=-1):
    if not (isinstance(filename, str) and filename.startswith("<bot>/") and isinstance(source, str)):
        return _orig_parse(source, filename, mode, type_comments=type_comments, feature_version=feature_version,
                           optimize=optimize)
    k = (source, filename, mode, type_comments, feature_version, optimize)
    t = _trees.get(k)
    if t is None:
        stats["parse_miss"] += 1
        t = _orig_parse(source, filename, mode, type_comments=type_comments, feature_version=feature_version,
                        optimize=optimize)
        _trees[k] = t
        _walks[id(t)] = (t, tuple(_orig_walk(t)))
    else:
        stats["parse_hit"] += 1
    return t


def _walk(node):
    e = _walks.get(id(node))
    if e is not None and e[0] is node:
        stats["walk_hit"] += 1
        return iter(e[1])
    return _orig_walk(node)


def apply():
    ast.parse = _parse
    ast.walk = _walk
