#!/usr/bin/env python3
"""Flags a local name that shadows a module-level imported name (the bug class of the R3 `dl` = b.ld_deliv that hid
run_dlog.dl and raised TypeError inside the outer exception guard, docs/build-r3active-2026-11-25.md 1.7).

  python3 -I tools/shadow_lint.py [BOT_DIR ...]      (default bots/v15)
Static (ast). For every .py file of the folder: the module-level imported names (import a, import a.b as c, from m import n [as k])
and the module-level function, class and assignment names; then, in every function (and lambda/comprehension targets are
skipped: their own scope), each local binding (assignment, augmented assignment, for target, with-as, except-as, walrus,
parameter, import inside) of one of those names, unless the function declares it `global`. Prints one line per finding
`file:line function name kind (what it shadows)` and exits 1 when there is any, else 0. Findings are not all bugs: a
parameter or local that is the same value on purpose is listed too; the author decides."""
import ast
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def module_names(tree):
    imp = {}
    other = {}
    for n in tree.body:
        if isinstance(n, ast.Import):
            for a in n.names:
                imp[(a.asname or a.name).split(".")[0]] = "import"
        elif isinstance(n, ast.ImportFrom):
            for a in n.names:
                imp[a.asname or a.name] = "from %s" % (n.module or ".")
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            other[n.name] = "def" if isinstance(n, ast.FunctionDef) else "class"
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        other[x.id] = "module variable"
    return imp, other


class Scan(ast.NodeVisitor):
    def __init__(self, names, rel):
        self.names = names
        self.rel = rel
        self.out = []
        self.stack = []

    def func(self, node):
        glob = set()
        for x in ast.walk(node):
            if isinstance(x, (ast.Global, ast.Nonlocal)):
                glob.update(x.names)
        self.stack.append((node.name, glob))
        a = node.args
        for p in a.posonlyargs + a.args + a.kwonlyargs + ([a.vararg] if a.vararg else []) + ([a.kwarg] if a.kwarg else []):
            self.hit(p.arg, node.lineno, "parameter")
        for st in node.body:
            self.visit(st)
        self.stack.pop()

    visit_FunctionDef = func
    visit_AsyncFunctionDef = func

    def hit(self, name, line, kind):
        if not self.stack or name not in self.names:
            return
        fn, glob = self.stack[-1]
        if name in glob:
            return
        self.out.append((line, fn, name, kind, self.names[name]))

    def target(self, t, line, kind):
        for x in ast.walk(t):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store):
                self.hit(x.id, line, kind)

    def visit_Assign(self, n):
        for t in n.targets:
            self.target(t, n.lineno, "assignment")
        self.generic_visit(n)

    def visit_AugAssign(self, n):
        self.target(n.target, n.lineno, "augmented assignment")
        self.generic_visit(n)

    def visit_AnnAssign(self, n):
        self.target(n.target, n.lineno, "assignment")
        self.generic_visit(n)

    def visit_For(self, n):
        self.target(n.target, n.lineno, "for target")
        self.generic_visit(n)

    def visit_With(self, n):
        for i in n.items:
            if i.optional_vars is not None:
                self.target(i.optional_vars, n.lineno, "with target")
        self.generic_visit(n)

    def visit_ExceptHandler(self, n):
        if n.name:
            self.hit(n.name, n.lineno, "except target")
        self.generic_visit(n)

    def visit_NamedExpr(self, n):
        self.target(n.target, n.lineno, "walrus")
        self.generic_visit(n)

    def visit_Import(self, n):
        for a in n.names:
            self.hit((a.asname or a.name).split(".")[0], n.lineno, "import in function")

    def visit_ImportFrom(self, n):
        for a in n.names:
            self.hit(a.asname or a.name, n.lineno, "import in function")

    def visit_Lambda(self, n):
        pass

    def visit_ListComp(self, n):
        pass
    visit_SetComp = visit_DictComp = visit_GeneratorExp = visit_ListComp


def main(argv):
    dirs = argv or ["bots/v15"]
    n = 0
    for d in dirs:
        d = d if os.path.isabs(d) else os.path.join(ROOT, d)
        for f in sorted(os.listdir(d)):
            if not f.endswith(".py"):
                continue
            path = os.path.join(d, f)
            tree = ast.parse(open(path).read(), path)
            imp, other = module_names(tree)
            names = dict(imp)            # imported names only: a module's own def/variable reuse is a style choice
            s = Scan(names, f)
            for node in tree.body:
                s.visit(node)
            for line, fn, name, kind, what in sorted(s.out):
                print("%s:%d %s %s (%s; shadows %s)" % (os.path.relpath(path, ROOT), line, fn, name, kind, what))
                n += 1
    print("%d finding(s)" % n)
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
