"""W->L cause check for the top-7 cells of ops/regressions.md. Read-only: fcode match replay only, no sealed/held-out map is decoded.
Usage: python3 -I experiments/2026-11-29-regressions/analyze.py SCRATCH_DIR  -> prints TSV, writes SCRATCH_DIR/table.json"""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402
S = sys.argv[1]; os.makedirs(S, exist_ok=True)
H = holdout.Holdout(ROOT)
CELLS = {"TF": "senja", "O(1)": "fano", "Clankers": "dovre", "Merch Trader": "tjorn", "Erebus": "hallands"}
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops/scoreboard_rows.jsonl"))]
rows = [r for r in rows if r.get("ver") is not None and CELLS.get(r.get("opp")) == r["map"]]
sel = [r for r in rows if int(r["ver"]) >= 38 or (r["opp"] == "Erebus" and int(r["ver"]) >= 31)]
sel.sort(key=lambda r: (r["opp"], int(r["ver"]), r["gid"]))
out = []
for r in sel:
    why = H.why(r["match_id"], r["map"], r["opp_id"])
    if why:
        print("SKIP held-out", r["gid"], why); continue
    rp = os.path.join(S, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    if not os.path.isfile(rp):
        subprocess.run([os.path.join(ROOT, ".venv/bin/fcode"), "match", "replay", r["match_id"], "-g", str(r["game"]), "-o", rp], capture_output=True, text=True, timeout=180)
    if not os.path.isfile(rp):
        print("NOREPLAY", r["gid"]); continue
    dj = os.path.join(S, r["gid"] + ".json")
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/decode.py"), rp, "--out", dj, "--entities"], capture_output=True, text=True)
    d = json.load(open(dj)); us = r["seat"]; op = "B" if us == "A" else "A"
    core = [e for e in d["lifetimes"] if e["kind"] == "core" and e["team"] == us][0]
    dead = core["died"]; last = d["result"]["turns"]
    win_ev = [e for e in d["events"] if dead is not None and dead - 12 <= e[0] <= dead]
    fire = {}
    for e in win_ev:
        if e[1] == "fire" and e[2] == op: fire[e[3]] = fire.get(e[3], 0) + 1
    att = sum(1 for e in win_ev if e[1] == "attack" and e[3] == op)
    def gf(rd):
        if rd > last - 1: return None
        p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/graphfeat.py"), rp, "--team", us, "--round", str(rd)], capture_output=True, text=True)
        try: j = json.loads(p.stdout)
        except ValueError: return None
        return [j["flow"]["connected_ti"], j["flow"]["connected_v"], j["them"]["connected"]]
    b = d["result"]["built"]
    out.append({"opp": r["opp"], "ver": int(r["ver"]), "gid": r["gid"][:8], "seat": us, "W": r["result"] > .5, "rounds": last,
                "first_cut": r.get("first_cut_r"), "cut_cause": r.get("first_cut_cause"), "core_dead": dead,
                "last12_opp_fire": fire, "last12_opp_attacks": att, "conn_r100": gf(100), "conn_r200": gf(200),
                "built_us": {k: v for k, v in b[us].items() if k in ("spike", "sentinel", "gunner", "barrier", "launcher", "harvester", "builder_bot")},
                "built_opp": {k: v for k, v in b[op].items() if k in ("spike", "sentinel", "gunner", "barrier", "launcher", "harvester", "builder_bot")},
                "mines": r.get("mines"), "spikes_scoreboard": r.get("spikes")})
    print(json.dumps(out[-1]), flush=True)
json.dump(out, open(os.path.join(S, "table.json"), "w"))
