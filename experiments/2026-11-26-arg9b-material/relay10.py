"""RELAY20 facts per server game (docs/selection-argument-9.md 16.2 and 16.3, which wins). Truth = the server replay (full information; snapshot r =
state after turn r; the builder's turn r acts on snapshot r-1). The bot's own R3S stderr lines come from the diagnostic copy up10/relay_report run
against the record puppet of the server game (identical to the server game when run10 says diag first_divergence null; else the game is flagged).
The within-game counterfactual base game is cf/<gid>.json + scratch cf_base.replay26 (cf10.py; BASE20 from r_div - 1 in react mode; when the masked
r_div is None the base plays the same game and the arm replay itself is the counterfactual).
No verdicts: this writes the facts and the codes the pre-registered rules define; the main session judges.
  python3 -I experiments/2026-11-26-arg9b-material/relay10.py [--jobs 4]  -> relay10.json
Reason codes of the FIRST act of a game (16.3 item 3):
  explained:    interrupted, occupied_enemy, nopath, spike_new (an enemy spike born at/after the act start stands within Chebyshev 1 of a bundle tile or H),
                outside_missing (all bundle placed, the old path has an empty or occupied tile outside the bundle), end, gameover,
                stay_fail_explained (reconnected in W, did not stay r_c..r_c+4, and a new enemy spike or an enemy builder attack cut the line / killed H)
  not distinguishable: h_dead_truth (stop h-dead and H died during the act in truth), cf_connected (a miss, and the counterfactual base has the same H connected at the stop round; flag only, see class rule)
  unexplained:  other-dir, cannot, nostand, late, ti, done_not_connected, stay_fail_unexplained, spike_old_or_none, occupied_other, h_dead_truth_alive,
                nopath-like others, and every reason not named above (`unlisted:<why>`)
  hit-candidate fields: reconnected within W at r_c, connected r_c..r_c+4, counterfactual base same H alive and not connected at r_c+4."""
import argparse, json, multiprocessing as mp, os, re, sys, traceback
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common10 as common
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg9-material"))
import m9   # noqa: E402  (puts arg8-cf lib/scene on the path)
import scene   # noqa: E402
import branch   # noqa: E402
from lib import cheb, VIS_R2_BUILDER   # noqa: E402

RX = re.compile(r"^R3S r(\d+) u(\d+) n(\S+) p(\d+),(\d+) (\S+) ?(.*)$")
STAY = 4          # r_c .. r_c + 4 connected (16.3 item 4)
HOR = 40          # r_div + 40 (14.5 F7, 16.3 item 5)
DELIV = 2.5       # Ti per round of a connected harvester


def xy(s):
    a, b = s.split(",")
    return int(a), int(b)


def parse(path):
    out = []
    for ln in open(path, errors="replace"):
        m = RX.match(ln.rstrip("\n"))
        if not m:
            continue
        r, u, n, px, py, ev, rest = m.groups()
        kv = {}
        toks = rest.split(" ")
        i = 0
        while i < len(toks):
            t = toks[i]
            if t.startswith("tiles="):
                tl = [t[6:]] + toks[i + 1:] if t[6:] else toks[i + 1:]
                kv["tiles"] = [(xy(a.split(":")[0]), int(a.split(":")[1]), int(a.split(":")[2])) for a in tl if a]
                break
            if "=" in t:
                k, v = t.split("=", 1); kv[k] = v
            elif t:
                kv.setdefault("flags", []).append(t)
            i += 1
        out.append({"r": int(r), "u": int(u), "n": n, "pos": (int(px), int(py)), "ev": ev, **kv})
    return out


def walk_path(g, r, hxy, team):
    """belt tiles of one shortest harvester -> core path at snapshot r (copy of experiments/2026-11-25-arg9-counts3/meas3b.py walk_path), [] when H touches the core, None if none."""
    VEC = scene.VEC
    S = scene.at(g, r)
    bt = {}
    for i, s in S.items():
        if s[0] in ("conveyor", "splitter", "core") and s[4] == team:
            if s[0] == "core":
                for dx in (0, 1):
                    for dy in (0, 1):
                        bt[(s[1] + dx, s[2] + dy)] = s
            else:
                bt[(s[1], s[2])] = s
    par = {}; fr = []
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        q = (hxy[0] + dx, hxy[1] + dy); s = bt.get(q)
        if s is None:
            continue
        if s[0] == "core":
            return []
        if s[5] in VEC:
            fx, fy = VEC[s[5]]
            if s[0] == "conveyor" and (q[0] + fx, q[1] + fy) == hxy:
                continue
            if s[0] == "splitter" and (q[0] - fx, q[1] - fy) != hxy:
                continue
        par[q] = None; fr.append(q)
    while fr:
        nx = []
        for q in fr:
            s = bt[q]; fx, fy = VEC.get(s[5], (0, 0)); outs = [(q[0] + fx, q[1] + fy)]
            if s[0] == "splitter":
                outs += [(q[0] + fy, q[1] + fx), (q[0] - fy, q[1] - fx)]
            for o in outs:
                t = bt.get(o)
                if t is None or o in par:
                    continue
                if t[0] == "core":
                    path = []; c = q
                    while c is not None:
                        path.append(c); c = par[c]
                    return path
                if t[0] == "splitter":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] - gx, o[1] - gy) != q:
                        continue
                elif t[0] == "conveyor":
                    gx, gy = VEC.get(t[5], (0, 0))
                    if (o[0] + gx, o[1] + gy) == q:
                        continue
                par[o] = q; nx.append(o)
        fr = nx
    return None


class Truth:
    """truth queries on one tracked game."""
    def __init__(self, path, ours):
        self.G = scene.track(path, ours, with_acts=False)
        self.ours = ours; self.opp = scene.other(ours); self.last = self.G.n - 1
        self._c = {}

    def conn(self, q, h):
        k = (min(max(q, 0), self.last), h)
        if k not in self._c:
            self._c[k] = scene.chain_connected(self.G, k[0], h, self.ours)[0]
        return self._c[k]

    def alive(self, q, h):
        return any(s[0] == "harvester" and s[4] == self.ours and (s[1], s[2]) == h for s in scene.at(self.G, min(max(q, 0), self.last)).values())

    def spikes(self, q):
        return [(s[1], s[2]) for s in scene.at(self.G, min(max(q, 0), self.last)).values() if s[0] == "spike" and s[4] == self.opp]

    def occupant(self, q, t):
        for i, s in scene.at(self.G, min(max(q, 0), self.last)).items():
            if s[0] == "builder_bot":
                continue
            if s[0] == "core":
                if s[1] <= t[0] <= s[1] + 1 and s[2] <= t[1] <= s[2] + 1:
                    return (s[0], s[4])
            elif (s[1], s[2]) == t:
                return (s[0], s[4])
        return None

    def h_death(self, h, lo):
        """first snapshot >= lo at which no own harvester stands on h (after it stood), else None."""
        for q in range(max(lo, 0), self.G.n):
            if not self.alive(q, h):
                return q
        return None

    def new_spikes_near(self, tiles, h, lo, hi):
        out = []
        for i, b in self.G.born.items():
            if b[1] != "spike" or b[4] != self.opp or not (lo <= b[0] <= hi):
                continue
            p = (b[2], b[3])
            if any(cheb(p, t) <= 1 for t in tiles) or cheb(p, h) <= 1:
                out.append((b[0], p))
        return sorted(out)


def reaction(T, h, tiles, lo, hi):
    """what the enemy did near the scene in rounds lo..hi (facts): spikes born within Chebyshev 1 of H or a line tile (same line), within 6 of H but not
    near the line (elsewhere), rounds an enemy builder stood within Chebyshev 5 of H, last such round."""
    same = []; else_ = []
    for i, b in T.G.born.items():
        if b[1] != "spike" or b[4] != T.opp or not (lo <= b[0] <= hi):
            continue
        p = (b[2], b[3])
        if cheb(p, h) <= 1 or any(cheb(p, t) <= 1 for t in tiles):
            same.append(b[0])
        elif cheb(p, h) <= 6:
            else_.append(b[0])
    br = [q for q in range(max(lo, 0), min(hi, T.last) + 1)
          if any(s[0] == "builder_bot" and s[4] == T.opp and cheb((s[1], s[2]), h) <= 5 for s in scene.at(T.G, q).values())]
    return {"window": [lo, min(hi, T.last)], "spikes_same_line": len(same), "spikes_elsewhere_le6": len(else_), "enemy_builder_rounds_le5": len(br),
            "last_enemy_builder_round_le5": br[-1] if br else None, "first_same_line_spike": min(same) if same else None}


def removal_info(T, tiles, h, lo, hi):
    """own belts on `tiles` (and the harvester on h) that died in rounds lo..hi with their cause (scene.removal_cause) classed as enemy new spike / enemy builder / other."""
    out = []
    for i, b in T.G.born.items():
        if b[4] != T.ours or i not in T.G.died:
            continue
        d = T.G.died[i]
        p = (b[2], b[3])
        if not (lo <= d <= hi):
            continue
        if (b[1] in ("conveyor", "splitter") and p in tiles) or (b[1] == "harvester" and p == h):
            c = scene.removal_cause(T.G, i, d, T.ours)
            out.append({"kind": b[1], "tile": p, "r": d, "cause": c})
    return out


def analyze(g):
    gid = g["gid"]; ours = g["seat"]
    run = json.load(open(os.path.join(HERE, "runs", gid + ".json")))
    cfj = json.load(open(os.path.join(HERE, "cf", gid + ".json")))
    work = os.path.join(common.WORK10, gid)
    L = parse(os.path.join(work, "diag.err"))
    T = Truth(g["path"], ours)
    r_div = cfj.get("r_div")
    cfp = os.path.join(work, "cf_base.replay26")
    if r_div is None:
        C = T; cf_kind = "same_game (masked r_div None: the base plays the same game)"
    elif os.path.isfile(cfp):
        C = Truth(cfp, ours); cf_kind = "react from r_div-1"
    else:
        C = None; cf_kind = "missing"
    res = {"gid": gid, "team": g["team"], "map": g["map"], "seat": ours, "rounds": T.G.n, "r_div": r_div, "r_div_raw": cfj.get("r_div_raw"), "cf_kind": cf_kind,
           "plain_div": run["plain_fidelity"]["first_divergence"], "diag_div": run["diag_fidelity"]["first_divergence"],
           "dl_relay": run["dl_counts"].get("line/relay/%s" % "", 0), "winner_arm": run["plain_fidelity"]["server"]}
    res["dl_relay_counts"] = {k: v for k, v in run["dl_counts"].items() if "relay" in k}
    # --- acts
    fires = [e for e in L if e["ev"] == "fire"]
    acts, open_ = [], {}
    for e in L:
        key = (e["u"], e.get("h"))
        if e["ev"] == "act":
            fl = [f for f in fires if f["u"] == e["u"] and f.get("h") == e.get("h") and f["r"] <= e["r"]]
            a = {"u": e["u"], "h": xy(e["h"]), "r0": e["r"], "k": int(e["k"]), "walk": int(e["walk"]), "W": int(e["W"]), "pos": e["pos"],
                 "bundle": [list(t[0]) for t in (fl[-1]["tiles"] if fl else [])], "builds": [], "why": "gameover", "note": "", "stop": None}
            acts.append(a); open_[key] = a
        elif e["ev"] == "build" and key in open_:
            a = open_[key]; r = e["r"]; t = xy(e["t"]); h = a["h"]
            sp1 = T.spikes(r - 1); sp0 = T.spikes(r)
            a["builds"].append({"r": r, "t": list(t), "cost": int(e["cost"]), "h_alive": T.alive(r - 1, h),
                                "spike_tile": any(cheb(s, t) <= 1 for s in sp1), "spike_h": any(cheb(s, h) <= 1 for s in sp1),
                                "spike_new_at_r": any((cheb(s, t) <= 1 or cheb(s, h) <= 1) and s not in sp1 for s in sp0),
                                "occ": T.occupant(r - 1, t)})
        elif e["ev"] == "stop" and key in open_:
            a = open_.pop(key); a["why"] = e["why"]; a["note"] = e.get("note", ""); a["stop"] = e["r"]
            for f in ("built", "spent", "tiw", "moves", "waits", "rounds"):
                a[f] = int(e[f])
    last = T.last
    for a in acts:
        h = a["h"]; r0 = a["r0"]
        if a["stop"] is None:
            a["built"] = len(a["builds"]); a["spent"] = sum(b["cost"] for b in a["builds"]); a["rounds"] = last - r0
        a["stop_r"] = a["stop"] if a["stop"] is not None else last
        a["conn_before_r0m1"] = T.conn(r0 - 1, h)
        a["h_alive_r0m1"] = T.alive(r0 - 1, h)
        W = a["W"] if a["W"] >= 0 else a["k"] + 8
        hi = min(r0 + W, last)
        rc = next((q for q in range(r0, hi + 1) if T.conn(q, h)), None) if not a["conn_before_r0m1"] else None
        a["r_c"] = rc
        a["r_c_if_connected_at_start"] = next((q for q in range(r0, hi + 1) if T.conn(q, h)), None) if a["conn_before_r0m1"] else None
        # other acts on the same H whose rounds overlap this one (concurrent start collision candidates) and acts on other H that overlap in time
        a["concurrent_same_H"] = [[b["u"], b["r0"], b["why"]] for b in acts if b is not a and b["h"] == h and b["r0"] <= (a["stop"] if a["stop"] is not None else last) and (b["stop"] if b["stop"] is not None else last) >= r0]
        a["other_acts_overlapping"] = [[b["u"], list(b["h"]), b["r0"], b["why"], b.get("built")] for b in acts if b is not a and b["h"] != h and b["r0"] <= (a["stop"] if a["stop"] is not None else last) + 4 and (b["stop"] if b["stop"] is not None else last) >= r0 - 4]
        a["stay"] = rc is not None and rc + STAY <= last and all(T.conn(q, h) for q in range(rc, rc + STAY + 1))
        # connected later than W (fact only)
        a["r_c_late40"] = next((q for q in range(hi + 1, min(r0 + 40, last) + 1) if T.conn(q, h)), None) if rc is None else None
        # counterfactual base facts
        a["cf"] = None
        if C is not None and rc is not None:
            q = rc + STAY
            a["cf"] = {"alive_rc4": C.alive(q, h), "conn_rc4": C.conn(q, h), "conn_rc": C.conn(rc, h), "rounds_cf": C.G.n, "rc4_beyond_cf_end": q > C.last}
        if C is not None:
            a["cf_conn_at_stop"] = C.conn(a["stop_r"], h) and C.alive(a["stop_r"], h)
        # death of H during the act in truth
        a["h_death_in_act"] = T.h_death(h, r0) if a["h_alive_r0m1"] else None
        if a["h_death_in_act"] is not None and a["h_death_in_act"] > a["stop_r"] + 1:
            a["h_death_in_act"] = None
        # reason code
        why = a["why"]; code = None; detail = None
        bundle = [tuple(t) for t in a["bundle"]]
        builtt = {tuple(b["t"]) for b in a["builds"]}
        if rc is not None and a["stay"]:
            code = "reconnected_stays"
        elif rc is not None:
            ri = removal_info(T, set(bundle) | builtt, h, rc, rc + STAY)
            ns = T.new_spikes_near(set(bundle) | builtt, h, r0, rc + STAY)
            en_attack = [x for x in ri if "builder_attack by %s" % T.opp in x["cause"]]
            en_spike = [x for x in ri if "spike shot by %s" % T.opp in x["cause"] and ns]
            hdead = T.h_death(h, rc) is not None and T.h_death(h, rc) <= rc + STAY
            hd_en = hdead and any(x["kind"] == "harvester" and ("builder_attack by %s" % T.opp in x["cause"] or ("spike shot by %s" % T.opp in x["cause"] and ns)) for x in ri)
            code = "stay_fail_explained" if (en_attack or en_spike or hd_en) else "stay_fail_unexplained"
            detail = {"removed": ri[:4], "new_spikes": [[q, list(p)] for q, p in ns[:4]], "h_dead_in_window": hdead}
        elif why in ("interrupted",):
            code = "interrupted"
        elif why == "nopath":
            code = "nopath"
        elif why in ("end",):
            code = "end"
        elif why == "gameover":
            code = "gameover"
        elif why == "occupied":
            rem = [t for t in bundle if t not in builtt]
            occ = [(list(t), T.occupant(a["stop_r"] - 1, t)) for t in rem]
            occ = [(t, o) for t, o in occ if o is not None]
            if occ and all(o[1] == T.opp for _, o in occ):
                code = "occupied_enemy"
            else:
                code = "occupied_other"
            detail = {"remaining_occupied": [[t, list(o)] for t, o in occ], "remaining": len(rem)}
        elif why == "spike":
            ns = T.new_spikes_near(set(bundle) | builtt, h, r0, a["stop_r"])
            old = [s for s in T.spikes(r0 - 1) if any(cheb(s, t) <= 1 for t in set(bundle) | builtt) or cheb(s, h) <= 1]
            code = "spike_new" if ns else "spike_old_or_none"
            detail = {"new_spikes": [[q, list(p)] for q, p in ns[:4]], "old_spikes_at_r0m1": [list(s) for s in old[:4]]}
        elif why == "h-dead":
            code = "h_dead_truth" if a["h_death_in_act"] is not None else "h_dead_truth_alive"
        elif why in ("other-dir", "cannot", "nostand", "late", "ti"):
            code = why
        elif why == "done":
            rl = next((q for q in range(r0 - 2, -1, -1) if T.conn(q, h)), None)
            path = walk_path(T.G, rl, h, ours) if rl is not None else None
            if path is None:
                code = "done_not_connected"; detail = {"old_path": None, "note": "no earlier connected snapshot"}
            else:
                s = min(a["stop_r"], last)
                own = {(x[1], x[2]) for x in scene.at(T.G, s).values() if x[0] in ("conveyor", "splitter") and x[4] == ours}
                miss = [t for t in path if t not in own]
                a["_old_path_len"] = len(path)
                detail = {"old_path_len": len(path), "missing_at_stop": [[list(t), T.occupant(s, t)] for t in miss[:6]], "n_missing": len(miss), "path_snapshot": rl}
                code = "outside_missing" if miss else "done_not_connected"
        else:
            code = "unlisted:" + why
        if a["conn_before_r0m1"] and code not in ("interrupted", "nopath", "end", "gameover", "occupied_enemy", "spike_new", "h_dead_truth"):
            code = "already_connected_at_start(%s)" % code     # not on the list: unexplained
        if code == "done_not_connected" and a["concurrent_same_H"] and not a["conn_before_r0m1"]:
            detail = dict(detail or {}); detail["concurrent_same_H"] = a["concurrent_same_H"]
            code = "concurrent_start_collision"        # unexplained (16.3 item 3)
        a["code"] = code; a["detail"] = detail
    res["acts"] = acts
    # --- holds
    held = [e for e in L if e["ev"] == "reopen-held"]
    rel = [e for e in L if e["ev"] in ("reopen-sent", "reopen-drop")]
    holds = []
    # store words (S_REP slots 12, 13) of our team per round, arm game and counterfactual game: did the base send R_REOPEN for H around the hold round
    def rep_words(path):
        rows, _ = branch.state_rows(path)
        out = []
        for r in range(len(rows)):
            c = rows[r]["comm"].get(ours)
            out.append([c[i] for i in (12, 13)] if c else [None, None])
        return out
    RW_ARM = rep_words(g["path"]) if held else None
    RW_CF = rep_words(cfp) if (held and C is not None and C is not T and os.path.isfile(cfp)) else (RW_ARM if (held and C is T) else None)
    def reopen_for(RW, h, lo, hi):
        if RW is None:
            return None
        for r in range(lo, min(hi, len(RW) - 1) + 1):
            for v in RW[r]:
                if v is not None and (v >> 31) & 1 and ((v >> 12) & 15) == 14 and (v & 63, (v >> 6) & 63) == h:
                    return r
        return None
    for e in held:
        h = xy(e["h"]); r0 = e["r"]; pos = e["pos"]
        end = next((x for x in rel if x["h"] == e["h"] and x["u"] == e["u"] and x["r"] >= r0), None)
        al = T.alive(r0 - 1, h)
        vis = (h[0] - pos[0]) ** 2 + (h[1] - pos[1]) ** 2 <= VIS_R2_BUILDER
        d = {"r": r0, "u": e["u"], "h": list(h), "W": int(e.get("W", -1)), "k": int(e["k"]), "pos": list(pos), "end_r": end["r"] if end else None,
             "end_ev": end["ev"] if end else None, "end_why": end["why"].split("+")[0] if end else None,
             "h_alive_r0m1": al, "in_vision": vis, "conn_r0m1": T.conn(r0 - 1, h)}
        d["h_dead_hold"] = (not al)
        d["misfire_class"] = None if al else ("misfire_in_vision" if vis else "knowledge_branch_out_of_vision")
        if not al:
            dd = next((q for q in range(r0 - 1, -1, -1) if T.alive(q, h)), None)
            d["h_last_alive_round"] = dd
        # hold-miss (16.3 item 4): the counterfactual base reconnects H at r_b within 40 rounds of the hold, the arm is cut at r_b + 4
        d["base_rb"] = None
        if C is not None:
            d["base_rb"] = next((q for q in range(r0 + 1, min(r0 + HOR, C.last) + 1) if C.conn(q, h) and C.alive(q, h)), None)
        d["arm_conn_at_rb4"] = None; d["arm_alive_at_rb4"] = None
        if d["base_rb"] is not None:
            q = d["base_rb"] + STAY
            d["arm_conn_at_rb4"] = T.conn(q, h) if q <= last else None
            d["arm_alive_at_rb4"] = T.alive(q, h) if q <= last else None
            d["rb4_beyond_arm_end"] = q > last
            d["hold_miss_literal"] = (q <= last) and (not T.conn(q, h))
            d["hold_miss_alive_cut"] = (q <= last) and T.alive(q, h) and (not T.conn(q, h))
        d["base_reopen_word_for_H_r_to_r3"] = reopen_for(RW_CF, h, r0, r0 + 3)
        d["arm_reopen_word_for_H_r_to_r3"] = reopen_for(RW_ARM, h, r0, r0 + 3)
        d["arm_conn_in_40"] = next((q for q in range(r0 + 1, min(r0 + HOR, last) + 1) if T.conn(q, h)), None)
        holds.append(d)
    res["holds"] = holds
    # --- fires
    fa = min([a["r0"] for a in acts], default=None); fh = min([x["r"] for x in holds], default=None)
    res["first_act"] = fa; res["first_hold"] = fh
    res["r_fire"] = min([x for x in (fa, fh) if x is not None], default=None)
    res["n_acts"] = len(acts); res["n_holds"] = len(holds)
    res["holds_distinct_H"] = len({tuple(x["h"]) for x in holds})
    res["acts_distinct_H"] = len({tuple(a["h"]) for a in acts})
    res["hold_only"] = bool(holds) and not acts
    res["r_div_vs_r_fire"] = (None if (r_div is None or res["r_fire"] is None) else r_div - res["r_fire"])
    # --- first act (F4) summary, cost, reaction
    if acts:
        ordered = sorted(acts, key=lambda a: a["r0"])        # stable: ties keep the R3S line order
        a = ordered[0]
        res["first_act_ties"] = [[b["u"], list(b["h"]), b["code"], b["r_c"]] for b in ordered if b["r0"] == a["r0"]]
        fa_ = {"u": a["u"], "h": a["h"], "r0": a["r0"], "W": a["W"], "k": a["k"], "why": a["why"], "note": a["note"], "code": a["code"], "r_c": a["r_c"], "stay": a["stay"],
               "cf": a["cf"], "cf_conn_at_stop": a.get("cf_conn_at_stop"), "stop_r": a["stop_r"], "detail": a["detail"], "built": a["built"], "spent": a["spent"], "rounds": a["rounds"]}
        hit = bool(a["r_c"] is not None and a["stay"] and a["cf"] and a["cf"]["alive_rc4"] and not a["cf"]["conn_rc4"] and not a["cf"]["rc4_beyond_cf_end"])
        fa_["hit_cf_cut"] = hit
        fa_["hit_cf_dead"] = bool(a["r_c"] is not None and a["stay"] and a["cf"] and not a["cf"]["alive_rc4"] and not a["cf"]["rc4_beyond_cf_end"])
        fa_["not_distinguishable_cf_conn"] = bool(a["r_c"] is not None and a["stay"] and a["cf"] and a["cf"]["conn_rc4"])
        # cost (16.3 item 5)
        if a["r_c"] is not None and a["stay"]:
            hz = [last, a["r_c"] + 10 ** 6]
            cfre = None
            if C is not None:
                cfre = next((q for q in range(a["r0"], C.last + 1) if C.conn(q, a["h"]) and C.alive(q, a["h"])), None) if r_div is not None else None
            hd = T.h_death(a["h"], a["r_c"])
            ends = [x for x in (cfre, hd, (r_div + HOR) if r_div is not None else None, last) if x is not None]
            hz = min(ends)
            held_c = 0
            for q in range(a["r_c"], hz + 1):
                if T.conn(q, a["h"]) and T.alive(q, a["h"]):
                    held_c += 1
                else:
                    break
            held_any = sum(1 for q in range(a["r_c"], hz + 1) if T.conn(q, a["h"]) and T.alive(q, a["h"]))
            fa_["cost"] = {"horizon": hz, "horizon_parts": {"cf_reconnect": cfre, "h_death": hd, "r_div_plus_40": (r_div + HOR) if r_div is not None else None, "last": last},
                           "held_consecutive": held_c, "held_any": held_any, "delivered_ti": held_c * DELIV, "spent_ti": a["spent"], "act_rounds": a["rounds"],
                           "builder_delay_ti": a["rounds"] * DELIV, "cost_ti": a["spent"] + a["rounds"] * DELIV, "cost_gt_delivered": (a["spent"] + a["rounds"] * DELIV) > held_c * DELIV}
        # reaction facts in the scene after r_div (arm game and counterfactual game)
        old_tiles = set()
        rl = next((q for q in range(a["r0"] - 2, -1, -1) if T.conn(q, a["h"])), None)
        if rl is not None:
            pth = walk_path(T.G, rl, a["h"], ours)
            old_tiles = set(pth or [])
        lo = (r_div if r_div is not None else a["r0"])
        fa_["reaction_arm_40"] = reaction(T, a["h"], old_tiles | {tuple(t) for t in a["bundle"]}, lo + 1, lo + HOR)
        fa_["reaction_cf_40"] = reaction(C, a["h"], old_tiles | {tuple(t) for t in a["bundle"]}, lo + 1, lo + HOR) if (C is not None and C is not T) else None
        res["first_act_info"] = fa_
    # misfires at build moments (all acts) and hold moments
    B = [(a, b) for a in acts for b in a["builds"]]
    res["builds"] = len(B)
    res["build_misfire"] = [{"u": a["u"], "h": a["h"], "r": b["r"], "t": b["t"], "h_dead": not b["h_alive"], "spike_tile": b["spike_tile"], "spike_h": b["spike_h"],
                             "occupied": b["occ"], "spike_new_at_r": b["spike_new_at_r"]} for a, b in B if (not b["h_alive"] or b["spike_tile"] or b["spike_h"] or b["occ"] is not None)]
    res["build_new_at_r_only"] = sum(1 for a, b in B if b["spike_new_at_r"] and not (b["spike_tile"] or b["spike_h"]))
    res["hold_misfire_in_vision"] = [x for x in holds if x["misfire_class"] == "misfire_in_vision"]
    res["hold_knowledge_branch"] = [x for x in holds if x["misfire_class"] == "knowledge_branch_out_of_vision"]
    # hold-only scenes: reaction after r_div around the held H (first hold of each distinct H)
    seenh = set(); hr = []
    for x in sorted(holds, key=lambda x: x["r"]):
        k = tuple(x["h"])
        if k in seenh:
            continue
        seenh.add(k)
        rl = next((q for q in range(x["r"] - 2, -1, -1) if T.conn(q, tuple(x["h"]))), None)
        tl = set(walk_path(T.G, rl, tuple(x["h"]), ours) or []) if rl is not None else set()
        lo = (r_div if r_div is not None else x["r"])
        hr.append({"h": x["h"], "r": x["r"], "arm": reaction(T, tuple(x["h"]), tl, lo + 1, lo + HOR),
                   "cf": reaction(C, tuple(x["h"]), tl, lo + 1, lo + HOR) if (C is not None and C is not T) else None})
    res["hold_reactions"] = hr
    return res


def one(g):
    try:
        return analyze(g), None
    except Exception:
        return {"gid": g["gid"]}, traceback.format_exc()[-1200:]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    gs, _ = common.load10()
    gs = [g for g in gs if g["arm"] == "relay"]
    assert all(not g["holdout"] and g["map"] not in common.SEEN_FORBID for g in gs)
    if a.only:
        gs = [g for g in gs if any(g["gid"].startswith(o) for o in a.only)]
    print("$ python3 -I experiments/2026-11-26-arg9b-material/relay10.py (%d games)" % len(gs), flush=True)
    out = []
    with mp.Pool(a.jobs) as pool:
        for r, err in pool.imap_unordered(one, gs):
            if err:
                print("EXIT 1", r["gid"], err, flush=True)
            else:
                print("ok %s %s %s acts=%d holds=%d r_fire=%s" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], r["n_acts"], r["n_holds"], r["r_fire"]), flush=True)
                out.append(r)
    json.dump(sorted(out, key=lambda r: r["gid"]), open(os.path.join(HERE, "relay10.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
