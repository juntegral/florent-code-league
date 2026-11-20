"""Puppet-opponent audit of the spike cell of experiments/2026-11-20-judge (read-only over the judge's branch replays).

For each of the 23 spike-cell games (games.json, all passed Holdout.why = None) and each branch (none + 5 alternatives),
over the judge window (R, R+25]:
  script     opponent actions the puppet's script.json holds for those rounds (what the server opponent did)
  ran        of those, actions whose unit id had a bot_output row in that round of the branch (the unit existed and ran)
  dropped    script actions whose unit id did not run that round (unit dead / never created / id changed): silent no-op
  failed     PUPPET_FAIL lines printed by the puppet (recorded action not legal any more), by action kind
  kindswap   script actions whose unit id ran but with a different entity kind than in the baseline (wrong script)
  dmg_to_us  damage events on our entities in the window (and HP sum), split by attacker class
  losses     our entities removed after damage (judge.window definition, recomputed here and checked against rows.jsonl)
  loss_kinds our lost entities by kind
  opp_lost   opponent entities removed in the window (any cause), and opponent spikes removed
Prefix check: PUPPET_FAIL lines in rounds <= R (must be 0 in every branch: same prefix as the server game).
  python3 -I puppet_audit.py > puppet_audit.out.txt   (writes per_branch.jsonl)"""
import json
import os
import re
import sys

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import judge  # noqa: E402

WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/judge"
HERE = os.path.dirname(os.path.abspath(__file__))
ALTS = ("none",) + judge.ALTS
H = 25
KINDS = ("builder_bot", "conveyor", "splitter", "harvester", "barrier", "core", "gunner", "sentinel", "launcher",
         "spike", "mine")
PF = re.compile(r"PUPPET_FAIL r(\d+) id(\d+) \['(\w+)'")


def kind_of(e):
    for k in KINDS:
        if k in e:
            return k
    return None


def scan(path, us, R, acts):
    rp = decode.read_replay(path)
    ents = {}
    for c in rp.get("map", {}).get("cores", []):
        ents[c.get("id", 0)] = ("B" if c.get("team", 0) == 1 else "A", "core")
    them = "B" if us == "A" else "A"
    ran = {}            # round -> {uid: kind} of opponent units that ran
    failed = {}
    pre_fail = 0
    dmg = {"n": 0, "hp": 0, "by_spike_adjacent": 0}
    damaged = {}
    removed_us = []
    opp_removed = {"all": 0, "spike": 0}
    lo, hi = R + 1, R + H
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            k = next(iter(u))
            v = u[k]
            if k == "place_entity":
                e = v.get("entity", {})
                ents[e.get("id", 0)] = ("B" if e.get("team", 0) == 1 else "A", kind_of(e))
            elif k == "bot_output":
                i = v.get("id", 0)
                t = ents.get(i)
                so = v.get("stdout", "") or ""
                for m in PF.finditer(so):
                    if int(m.group(1)) <= R:
                        pre_fail += 1
                    elif lo <= r <= hi:
                        failed[m.group(3)] = failed.get(m.group(3), 0) + 1
                if t and t[0] == them and lo <= r <= hi:
                    ran.setdefault(r, {})[i] = t[1]
            elif k == "update_hp":
                i = v.get("id", 0)
                t = ents.get(i)
                if t and v.get("delta", 0) < 0:
                    damaged.setdefault(i, set()).add(r)
                    if t[0] == us and lo <= r <= hi:
                        dmg["n"] += 1
                        dmg["hp"] += -v.get("delta", 0)
            elif k == "remove_entity":
                i = v.get("id", 0)
                t = ents.pop(i, None)
                if t and lo <= r <= hi:
                    if t[0] == us and t[1] != "core" and (r in damaged.get(i, ()) or r - 1 in damaged.get(i, ())):
                        removed_us.append(t[1])
                    elif t[0] == them:
                        opp_removed["all"] += 1
                        if t[1] == "spike":
                            opp_removed["spike"] += 1
    # script accounting
    script = {}
    n_script = n_ran = 0
    ran_kind = {}
    for r in range(lo, hi + 1):
        for uid, al in acts.get(str(r), {}).items():
            for a in al:
                script[a[0]] = script.get(a[0], 0) + 1
                n_script += 1
                if int(uid) in ran.get(r, {}):
                    n_ran += 1
                    ran_kind[(r, int(uid))] = ran[r][int(uid)]
    lk = {}
    for x in removed_us:
        lk[x] = lk.get(x, 0) + 1
    return {"script": n_script, "script_kinds": script, "ran": n_ran, "dropped": n_script - n_ran,
            "failed": sum(failed.values()), "failed_kinds": failed, "pre_fail": pre_fail, "dmg_to_us": dmg,
            "losses": len(removed_us), "loss_kinds": lk, "opp_removed": opp_removed, "_ran_kind": ran_kind,
            "_script_by_ru": {(r, int(uid)): len(al) for r in range(lo, hi + 1)
                              for uid, al in acts.get(str(r), {}).items()}}


def main():
    games = json.load(open(os.path.join(HERE, "games.json")))
    rows = {}
    for l in open(os.path.join(ROOT, "experiments", "2026-11-20-judge", "rows.jsonl")):
        x = json.loads(l)
        if x["cell"] == judge.SPIKE_CELL:
            rows[(x["gid"], x["alt"])] = x
    out = []
    mism = 0
    for gi in games:
        g, R, us = gi["gid"], gi["R"], gi["us"]
        acts = json.load(open(os.path.join(WORK, g, "opp", "script.json")))["acts"]
        res = {}
        for alt in ALTS:
            p = os.path.join(WORK, g, "R%d" % R, alt + ".replay26")
            res[alt] = scan(p, us, R, acts)
        base = res["none"]
        for alt in ALTS:
            s = res[alt]
            ks = 0
            for key, k in s["_ran_kind"].items():
                if base["_ran_kind"].get(key, k) != k:
                    ks += s["_script_by_ru"].get(key, 0)
            s["kindswap"] = ks
            jl = rows.get((g, alt))
            if alt == "none":
                jl_losses = rows.get((g, "local_guard"), {}).get("base", {}).get("losses")
            else:
                jl_losses = jl["alt_m"]["losses"] if jl else None
            if jl_losses is not None and jl_losses != s["losses"]:
                mism += 1
            rec = {"gid": g, "R": R, "us": us, "map": gi["map"], "alt": alt, "judge_losses": jl_losses}
            rec.update({k: v for k, v in s.items() if not k.startswith("_")})
            out.append(rec)
    with open(os.path.join(HERE, "per_branch.jsonl"), "w") as fh:
        for r in out:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    print("branches scanned %d (games %d x alts %d); losses recomputed != judge rows: %d" % (
        len(out), len(games), len(ALTS), mism))
    print("prefix PUPPET_FAIL lines (rounds <= R) summed over all branches: %d" % sum(r["pre_fail"] for r in out))
    for alt in ALTS:
        rs = [r for r in out if r["alt"] == alt]
        n = len(rs)
        f = lambda k: sum(r[k] for r in rs)  # noqa: E731
        fk = {}
        for r in rs:
            for k, v in r["failed_kinds"].items():
                fk[k] = fk.get(k, 0) + v
        lk = {}
        for r in rs:
            for k, v in r["loss_kinds"].items():
                lk[k] = lk.get(k, 0) + v
        print("%-12s games %d | script acts %d, ran %d, dropped %d (%.1f%%), failed %d (%.1f%%), kindswap %d | "
              "failed by kind %s | dmg events on us %d (hp %d) | our losses %d %s | opp removed %d (spikes %d)" % (
                  alt, n, f("script"), f("ran"), f("dropped"), 100.0 * f("dropped") / max(1, f("script")), f("failed"),
                  100.0 * f("failed") / max(1, f("script")), f("kindswap"), dict(sorted(fk.items())),
                  sum(r["dmg_to_us"]["n"] for r in rs), sum(r["dmg_to_us"]["hp"] for r in rs), f("losses"),
                  dict(sorted(lk.items())), sum(r["opp_removed"]["all"] for r in rs),
                  sum(r["opp_removed"]["spike"] for r in rs)))


if __name__ == "__main__":
    main()
