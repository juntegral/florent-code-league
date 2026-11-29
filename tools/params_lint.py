#!/usr/bin/env python3
"""For each key of a v15 params.py, the bot modules that read it (docs/architecture-v15.md 5, 12 F1), and the owner rule
(12 F1: a setting is read only by its owner module, the `_g(...)` group it sits in).

  python3 -I tools/params_lint.py [BOT_DIR] [--json OUT] [--owners MOD,MOD...]
      (default bots/v15). Exit 0, unless the files do not parse, or --owners names modules and a setting one of them
      owns is read by any other module (exit 1: the owner-rule check of the modules moved so far, v15 step 3), or a
      value rule (NEVER_BOTH: raid.dry and raid.off; REQUIRES: ring.cover / line.relink need home.sense) is broken by a set of entries.py / posture.py or an entry file's
      as_cfg(...) (exit 1).

Static (ast), nothing of the bot is imported or run. What counts as a read of setting "<section>.<key>":
  - X["<section>"]["<key>"] anywhere (X is cfg, self.cfg, b.cfg, ...);
  - a section alias: `a = <...cfg>["<section>"]` (a local name, scoped to its function; `b = a` and `b = self.a` too) or
    `self.a = <...cfg>["<section>"]` (an attribute name, module-wide), then a["<key>"], a.get("<key>"), x.a["<key>"];
  - an accessor: a function that reads <section>[<parameter>] (builder.v4eco(name)), called with a string;
  - the flat view homestate.switches(cfg): its dict keys are mapped to the settings named in their values (read from
    homestate.py), then hc["<name>"] on a name bound to switches(...) or switches(...)["<name>"] directly;
  - a whole section that is passed on unread (cfg["defense"] as an argument) is listed as "<section>.*".
A constant NAME of params.CONST is read by a module that does `from params import NAME` and uses NAME, or uses
`<module>.NAME` / `params.NAME`.
Entry files (main*, c_*, ref_*), entries.py, posture.py and params.py itself are not readers. The owner is the `_g(...)`
group of the key in params.py."""
import ast
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SKIP = ("entries.py", "posture.py", "params.py")


def params_table(path):
    """-> (settings {name: (status, owner, line)}, constants {name: (status, owner, line)}) from the _p/_c calls."""
    t = ast.parse(open(path).read())
    owner = None
    sets, consts = {}, {}
    for n in t.body:
        call = None
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
            call = n.value
        elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
            call = n.value
        if call is None or not isinstance(call.func, ast.Name):
            continue
        f = call.func.id
        if f == "_g" and call.args and isinstance(call.args[0], ast.Constant):
            owner = call.args[0].value
        elif f in ("_p", "_c") and call.args and isinstance(call.args[0], ast.Constant):
            st = call.args[2].id if len(call.args) > 2 and isinstance(call.args[2], ast.Name) else "?"
            (sets if f == "_p" else consts)[call.args[0].value] = (st.lower(), owner, n.lineno)
    return sets, consts


def _const(n):
    return n.value if isinstance(n, ast.Constant) and isinstance(n.value, str) else None


def _sub_key(n):
    """x["k"] -> (x, "k") or None (Python 3.9+ ast: the slice is the expression)."""
    if isinstance(n, ast.Subscript):
        k = _const(n.slice)
        if k is not None:
            return n.value, k
    return None


def _is_cfg(n):
    s = ast.unparse(n)
    return s == "cfg" or s.endswith(".cfg")


def flat_view(bot):
    """homestate.switches: flat name -> [settings]."""
    p = os.path.join(bot, "homestate.py")
    if not os.path.exists(p):
        return {}
    t = ast.parse(open(p).read())
    for n in t.body:
        if isinstance(n, ast.FunctionDef) and n.name == "switches":
            for r in ast.walk(n):
                if isinstance(r, ast.Return) and isinstance(r.value, ast.Dict):
                    out = {}
                    for k, v in zip(r.value.keys, r.value.values):
                        ks = []
                        for m in ast.walk(v):
                            a = _sub_key(m)
                            if a and _sub_key(a[0]) and _is_cfg(_sub_key(a[0])[0]):
                                ks.append(_sub_key(a[0])[1] + "." + a[1])
                        out[_const(k)] = ks
                    return out
    return {}


def _funcs(t):
    return [n for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def _attr_aliases(t, sections):
    """self.a = <cfg>["sec"] anywhere in the module -> {"a": "sec"} (module-wide)."""
    out = {}
    for n in ast.walk(t):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Attribute):
            a = _sub_key(n.value)
            if a and a[1] in sections and _is_cfg(a[0]):
                out[n.targets[0].attr] = a[1]
    return out


def _section(n, alias, attr_alias, sections):
    """The setting section an expression stands for, or None."""
    a = _sub_key(n)
    if a and a[1] in sections and _is_cfg(a[0]):
        return a[1]
    if isinstance(n, ast.Name):
        return alias.get(n.id)
    if isinstance(n, ast.Attribute):
        return attr_alias.get(n.attr)
    return None


def _local_aliases(stmts, attr_alias, sections):
    alias, hcs = {}, set()
    for n in stmts:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            sec = _section(n.value, alias, attr_alias, sections)
            if sec is not None:
                alias[n.targets[0].id] = sec
            v = n.value
            if isinstance(v, ast.Call) and ast.unparse(v.func).split(".")[-1] == "switches":
                hcs.add(n.targets[0].id)
    return alias, hcs


def _scopes(t):
    """(scope node, the nodes that belong to it): each function (with what it nests) and the module's own statements."""
    top = []
    for st in t.body:
        if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top += list(ast.walk(st))
    return [(f, list(ast.walk(f))) for f in _funcs(t)] + [(t, top)]


def accessors(path, sections):
    """Functions that read a setting by a parameter: def f(self, name): ... <section>[name] -> {f: (section, index)}."""
    t = ast.parse(open(path).read())
    attr_alias = _attr_aliases(t, sections)
    out = {}
    for f in _funcs(t):
        params = [a.arg for a in f.args.args]
        nodes = list(ast.walk(f))
        alias, _ = _local_aliases(nodes, attr_alias, sections)
        for n in nodes:
            if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Name) and n.slice.id in params:
                sec = _section(n.value, alias, attr_alias, sections)
                if sec is not None:
                    idx = params.index(n.slice.id) - (1 if params and params[0] == "self" else 0)
                    out[f.name] = (sec, idx)
    return out


def scan(path, sections, consts, flat, acc):
    """-> {name: [lines]} of the settings and constants this module reads (unknown keys included)."""
    t = ast.parse(open(path).read())
    reads = {}

    def add(name, n):
        reads.setdefault(name, []).append(n.lineno)
    attr_alias = _attr_aliases(t, sections)
    seen = set()
    from_params = set()
    for n in ast.walk(t):
        if isinstance(n, ast.ImportFrom) and n.module == "params":
            for a in n.names:
                from_params.add(a.asname or a.name)
    for sc, nodes in _scopes(t):
        alias, hcs = _local_aliases(nodes, attr_alias, sections)
        for n in nodes:
            a = _sub_key(n)
            if a and id(n) not in seen:
                base, key = a
                sec = _section(base, alias, attr_alias, sections)
                if sec is not None:
                    seen.add(id(n))
                    seen.add(id(base))
                    add(sec + "." + key, n)
                elif (isinstance(base, ast.Name) and base.id in hcs) or (
                        isinstance(base, ast.Call) and ast.unparse(base.func).split(".")[-1] == "switches"):
                    seen.add(id(n))
                    for k in flat.get(key, ["<flat " + key + ">"]):
                        add(k, n)
            if isinstance(n, ast.Call) and id(n) not in seen:
                fn = n.func.attr if isinstance(n.func, ast.Attribute) else (
                    n.func.id if isinstance(n.func, ast.Name) else None)
                if fn == "get" and isinstance(n.func, ast.Attribute) and n.args and _const(n.args[0]) is not None:
                    sec = _section(n.func.value, alias, attr_alias, sections)
                    if sec is not None:
                        seen.add(id(n))
                        add(sec + "." + _const(n.args[0]), n)
                elif fn in acc:
                    sec, idx = acc[fn]
                    if 0 <= idx < len(n.args) and _const(n.args[idx]) is not None:
                        seen.add(id(n))
                        add(sec + "." + _const(n.args[idx]), n)
    parents = {}
    for p in ast.walk(t):
        for c in ast.iter_child_nodes(p):
            parents[id(c)] = p
    for n in ast.walk(t):          # whole sections handed on unread
        a = _sub_key(n)
        if a and a[1] in sections and _is_cfg(a[0]) and id(n) not in seen:
            p = parents.get(id(n))
            if isinstance(p, (ast.Call, ast.keyword)):
                add(a[1] + ".*", n)
    for n in ast.walk(t):
        if isinstance(n, ast.Name) and n.id in consts and n.id in from_params and isinstance(n.ctx, ast.Load):
            add(n.id, n)
        elif isinstance(n, ast.Attribute) and n.attr in consts and isinstance(n.value, ast.Name):
            add(n.attr, n)
    return reads


# Value rules (docs/selection-argument-12.md 12.10 item 1): pairs of settings that no entry may turn on together. Checked on
# every set of entries.py / posture.py and on every as_cfg(...) of an entry file (main*, c_*), statically.
NEVER_BOTH = (("raid.dry", "raid.off"),)
# docs/selection-argument-13.md 12.10 2: a setting that needs another one on (HomeState is off without home.sense, so K1 and K2
# would never act: world_home.py:90)
REQUIRES = (("ring.cover", "home.sense"), ("line.relink", "home.sense"))


def _eval_sets(paths):
    """Module-level flat sets of entries.py / posture.py: NAME = {..} | dict(NAME, **{..}) | NAME (ast only)."""
    env = {}

    def ev(n):
        if isinstance(n, ast.Dict):
            out = {}
            for k, v in zip(n.keys, n.values):
                if k is None:
                    out.update(ev(v))
                else:
                    out[ast.literal_eval(k)] = ast.literal_eval(v)
            return out
        if isinstance(n, ast.Name):
            return dict(env[n.id])
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "dict":
            out = {}
            for a in n.args:
                out.update(ev(a))
            for kw in n.keywords:
                if kw.arg is None:
                    out.update(ev(kw.value))
                else:
                    out[kw.arg] = ast.literal_eval(kw.value)
            return out
        raise ValueError(ast.unparse(n))
    for path in paths:
        for n in ast.parse(open(path).read()).body:
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                try:
                    env[n.targets[0].id] = ev(n.value)
                except (ValueError, KeyError, SyntaxError):
                    pass
    return env


def value_rules(bot, defaults):
    """-> list of violations (text) of NEVER_BOTH over the sets and the entry files' as_cfg calls."""
    env = _eval_sets([os.path.join(bot, f) for f in ("posture.py", "entries.py") if os.path.exists(os.path.join(bot, f))])
    combos = [("set " + k, v) for k, v in sorted(env.items())]
    for f in sorted(os.listdir(bot)):
        if not (f.endswith(".py") and f.startswith(("main", "c_"))):
            continue
        for n in ast.walk(ast.parse(open(os.path.join(bot, f)).read())):
            if isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "as_cfg":
                flat = {}
                ok = True
                for a in n.args:
                    if isinstance(a, ast.Name) and a.id in env:
                        flat.update(env[a.id])
                    else:
                        ok = False
                combos.append(("%s as_cfg(%s)%s" % (f, ", ".join(ast.unparse(a) for a in n.args), "" if ok else " (partly read)"), flat))
    bad = []
    for what, flat in combos:
        for a, b in NEVER_BOTH:
            if flat.get(a, defaults.get(a)) and flat.get(b, defaults.get(b)):
                bad.append("%s: %s and %s both on" % (what, a, b))
        for a, b in REQUIRES:
            if flat.get(a, defaults.get(a)) and not flat.get(b, defaults.get(b)):
                bad.append("%s: %s on without %s" % (what, a, b))
    return bad, len(combos)


def _defaults(path):
    out = {}
    for n in ast.parse(open(path).read()).body:
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Name) and \
                n.value.func.id == "_p" and len(n.value.args) >= 2:
            try:
                out[ast.literal_eval(n.value.args[0])] = ast.literal_eval(n.value.args[1])
            except ValueError:
                pass
    return out


def main(argv):
    js = None
    if "--json" in argv:
        js = argv[argv.index("--json") + 1]
        argv = [a for a in argv if a not in ("--json", js)]
    owners = []
    if "--owners" in argv:
        ov = argv[argv.index("--owners") + 1]
        owners = [o for o in ov.split(",") if o]
        argv = [a for a in argv if a not in ("--owners", ov)]
    bot = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, "bots", "v15")
    sets, consts = params_table(os.path.join(bot, "params.py"))
    sections = set(k.split(".", 1)[0] for k in sets)
    flat = flat_view(bot)
    mods = sorted(f for f in os.listdir(bot) if f.endswith(".py") and f not in SKIP
                  and not f.startswith(("main", "c_", "ref_")))
    acc = {}
    for m in mods:
        acc.update(accessors(os.path.join(bot, m), sections))
    who = {}
    for m in mods:
        for name, lines in scan(os.path.join(bot, m), sections, consts, flat, acc).items():
            who.setdefault(name, {})[m[:-3]] = sorted(set(lines))
    rows = []
    for name in list(sets) + list(consts):
        st, owner, ln = (sets.get(name) or consts.get(name))
        rd = who.get(name, {})
        rows.append({"key": name, "kind": "setting" if name in sets else "constant", "status": st, "owner": owner,
                     "params_line": ln, "readers": {m: v for m, v in sorted(rd.items())}})
    unknown = sorted(k for k in who if k not in sets and k not in consts and not k.endswith(".*"))
    whole = {k: who[k] for k in sorted(who) if k.endswith(".*")}
    print("params_lint %s: %d settings, %d constants, %d bot modules read" % (os.path.relpath(bot, ROOT), len(sets),
                                                                          len(consts), len(mods)))
    print("%-34s %-9s %-10s %-18s %s" % ("key", "kind", "status", "owner (params)", "modules that read it (lines)"))
    for r in rows:
        rd = "; ".join("%s:%s" % (m, ",".join(map(str, v[:6])) + ("..." if len(v) > 6 else ""))
                       for m, v in r["readers"].items()) or "-"
        print("%-34s %-9s %-10s %-18s %s" % (r["key"], r["kind"], r["status"], r["owner"], rd))
    multi = [r["key"] for r in rows if len(r["readers"]) > 1]
    none = [r["key"] for r in rows if not r["readers"]]
    print()
    print("keys read by more than one module (owner-rule cases for step 3): %d" % len(multi))
    print("  " + " ".join(multi))
    print("keys read by no module (unused, or read in a form this scan does not see): %d" % len(none))
    print("  " + " ".join(none))
    print("whole sections handed on unread (their keys are read elsewhere): %s" % (
        "; ".join("%s in %s" % (k, ",".join(sorted(v))) for k, v in whole.items()) or "none"))
    print("keys read that params does not define: %s" % (", ".join(unknown) or "none"))
    print("accessor functions (a setting read by a parameter): %s" % (
        ", ".join("%s -> %s[arg %d]" % (f, s_, i) for f, (s_, i) in sorted(acc.items())) or "none"))
    outside = {r["key"]: sorted(m for m in r["readers"] if m != r["owner"]) for r in rows
               if r["kind"] == "setting" and any(m != r["owner"] for m in r["readers"])}
    print("owner rule: settings read outside their owner module: %d" % len(outside))
    for k, ms in outside.items():
        print("  %-32s owner %-18s also read by %s" % (k, sets[k][1], ",".join(ms)))
    bad = {k: ms for k, ms in outside.items() if sets[k][1] in owners}
    if owners:
        mods_set = set(m[:-3] for m in mods)
        missing = [o for o in owners if o not in mods_set]
        print("owner-rule check for %s: %s" % (",".join(owners), "%d setting(s) read outside the owner" % len(bad)
                                                if bad else "0 settings read outside the owner"))
        for k, ms in bad.items():
            print("  FAIL %s (owner %s) read by %s" % (k, sets[k][1], ",".join(ms)))
        for o in missing:
            print("  FAIL no module file %s.py" % o)
    vbad, ncombo = value_rules(bot, _defaults(os.path.join(bot, "params.py")))
    print("value rules (%s never both on; %s) over %d sets and entry calls: %d violation(s)" % (
        "; ".join("+".join(p) for p in NEVER_BOTH), "; ".join("%s needs %s" % p for p in REQUIRES), ncombo, len(vbad)))
    for v in vbad:
        print("  FAIL " + v)
    if js:
        with open(js, "w") as f:
            json.dump({"rows": rows, "multi": multi, "none": none, "whole_sections": whole, "unknown": unknown,
                       "outside_owner": outside, "owners_checked": owners, "owner_fail": bad}, f, indent=1)
    return 1 if (owners and (bad or missing)) or vbad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
