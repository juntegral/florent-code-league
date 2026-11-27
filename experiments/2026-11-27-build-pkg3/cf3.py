"""Smoke test of the C1 / C2 counterfactual tool chain of the package-3 build (docs/build-pkg3-2026-11-27.md; argument 12
12.3, 12.10 "반사실과 셈 도구", 13.3): on a few of the 35 v20 holdn server games (the record puppet stands in for a server PKG3
game; no verdict, the tool is what is tested), the pairs of experiments/2026-11-26-build-pkg1b/cf.py:
  arm = pkg3log (PKG3 + MARK + LOG), cf = noc1log (C1 off) for C1, noc2log (C2 off) for C2;
  r_div(x) = the first round x's record run differs from the server game; FROM = min(r_div(arm), r_div(cf)) - 1; both play the
  react puppet from FROM; r_part = their first differing round (the part's first divergence);
  fid.scene_check on the arm's first part spike: K, killed, F1 (against the arm's record run, standing in for the server
  PKG3 game) and F2 (the cf's PUPPET lines around the scene, with the exemption of 12.3).
Runs cached in scratch WORK/<gid>/ (run3.py's folder). Writes cf3_rows.json.
  FLORENT_SCRATCH=<scratch>/florent UPSS=<folders> python3 -I experiments/2026-11-27-build-pkg3/cf3.py GID_PREFIX ...
Failed commands print EXIT n."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run3  # noqa: E402  (common9 chdir ROOT)
from run3 import common, branch, rdiv10  # noqa: E402
import fid  # noqa: E402

PAIRS = (("C1", "noc1log"), ("C2", "noc2log"))


def one(g):
    work = os.path.join(run3.WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pr = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    pq = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp_react"), mode="react")
    srv = branch.state_rows(g["path"])[0]
    rd = {}
    for tag in ("pkg3log", "noc1log", "noc2log"):
        loc, err = run3.play(g, tag, pr, work, "rec_" + tag)
        if loc is None:
            return {"gid": g["gid"], "error": "record " + tag}
        rd[tag] = rdiv10.raw_first_div(srv, branch.state_rows(loc)[0])
    out = {"gid": g["gid"], "team": g["team"], "map": g["map"], "r_div": rd, "pairs": {}}
    for part, cf in PAIRS:
        ds = [d for d in (rd["pkg3log"], rd[cf]) if d is not None]
        if not ds:
            out["pairs"][part] = {"from": None}
            continue
        frm = min(ds) - 1
        env = {"PUPPET_REACT_FROM": str(frm)}
        la, ea = run3.play(g, "pkg3log", pq, work, "react_pkg3log_%d" % frm, env)
        lb, eb = run3.play(g, cf, pq, work, "react_%s_%d" % (cf, frm), env)
        if la is None or lb is None:
            out["pairs"][part] = {"from": frm, "error": "react run"}
            continue
        rp = rdiv10.raw_first_div(branch.state_rows(la)[0], branch.state_rows(lb)[0])
        opp = g["opp_side"]
        chk = fid.scene_check(la, os.path.join(work, "react_pkg3log_%d.err" % frm), lb, os.path.join(pq, "script.json"), opp,
                              part, server=os.path.join(work, "rec_pkg3log.replay26"))
        out["pairs"][part] = {"from": frm, "r_part": rp, "check": chk}
    return out


def main():
    gs, _ = common.load9()
    gs = [g for g in gs if g["arm"] == "holdn" and os.path.isfile(g["path"]) and not g["holdout"]
          and any(g["gid"].startswith(o) for o in sys.argv[1:])]
    print("$ FLORENT_SCRATCH=$F UPSS=$S/up python3 -I experiments/2026-11-27-build-pkg3/cf3.py %s (%d games)" % (" ".join(sys.argv[1:]), len(gs)))
    rows = []
    for g in gs:
        assert g["map"] not in common.FORBID
        r = one(g)
        rows.append(r)
        for part, p in (r.get("pairs") or {}).items():
            c = p.get("check") or {}
            print("%s %-12s %-8s %s: from=%s r_part=%s scene=%s K=%d killed=%d f1=%s f2_ok=%s counted=%d exempt=%d alt_part_unit=%d" % (
                r["gid"][:8] + r["gid"][-2:], r["team"][:12], r["map"], part, p.get("from"), p.get("r_part"), c.get("scene"),
                len(c.get("K") or {}), len(c.get("killed") or {}), (c.get("f1") or {}).get("ok"), (c.get("f2") or {}).get("ok"),
                len((c.get("f2") or {}).get("counted") or []), len((c.get("f2") or {}).get("exempt") or []),
                len((c.get("f2") or {}).get("alt_part_unit") or [])), flush=True)
    json.dump(rows, open(os.path.join(HERE, "cf3_rows.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
