"""Counts used by plan.md that are not already in summary.txt / extra.txt / refute_events.txt.
Reads only server_games.jsonl and local_measured.jsonl of this folder (set top5 and the local spike_raider games; no
replay is opened here, so no holdout game can be read).

Usage:
  python3 -I experiments/2026-11-20-v5b-transfer/plan_counts.py experiments/2026-11-20-v5b-transfer/server_games.jsonl \
      experiments/2026-11-20-v5b-transfer/local_measured.jsonl experiments/2026-11-20-v5b-transfer/read_events.txt \
      > experiments/2026-11-20-v5b-transfer/plan_counts.txt
"""
import json
import re
import statistics
import sys


def load(p):
    with open(p) as fh:
        return [json.loads(x) for x in fh if x.strip()]


def tag(g):
    return "v%d.%d" % (g["version"], g.get("run", 1)) if g.get("src") == "server" else "v%d" % g["version"]


def med(xs):
    return statistics.median(xs) if xs else None


def mean(xs):
    return round(sum(xs) / len(xs), 2) if xs else None


def at(series, r, col):
    """Value of column col in the last series row at or before round r; None when the game ended before r."""
    if not series or series[-1][0] < r:
        return None
    v = None
    for row in series:
        if row[0] <= r:
            v = row[col]
    return v


def main():
    S = load(sys.argv[1])
    L = load(sys.argv[2])
    war = [g for g in S if g["strike_mode"] == "war"]
    print("== A. server war-mode games (map != economy map), strike outcome against win")
    print("   games %d (v3 both runs %d, v6 %d); maps %s" % (
        len(war), sum(1 for g in war if g["version"] == 3), sum(1 for g in war if g["version"] == 6),
        sorted(set(g["map"] for g in war))))
    for ver in (3, 6, None):
        gs = [g for g in war if ver is None or g["version"] == ver]
        fire = [g for g in gs if g["strike_fire"] is not None]
        nofire = [g for g in gs if g["strike_fire"] is None]
        go_nofire = [g for g in nofire if g["strike_go"] is not None]
        print("   version %s: games %d, wins %d | fired %d -> wins %d | not fired %d -> wins %d | departed, never fired %d"
              " -> wins %d" % ("all" if ver is None else ver, len(gs), sum(g["won"] for g in gs), len(fire),
                               sum(g["won"] for g in fire), len(nofire), sum(g["won"] for g in nofire), len(go_nofire),
                               sum(g["won"] for g in go_nofire)))
    print("   wins by win_condition (war mode): %s" % json.dumps(
        {str(v): {wc: sum(1 for g in war if g["version"] == v and g["won"] and g["win_condition"] == wc)
                  for wc in sorted(set(g["win_condition"] for g in war))} for v in (3, 6)}))
    print("   losses by win_condition (war mode): %s" % json.dumps(
        {str(v): {wc: sum(1 for g in war if g["version"] == v and not g["won"] and g["win_condition"] == wc)
                  for wc in sorted(set(g["win_condition"] for g in war))} for v in (3, 6)}))
    print("   fired games that were lost:")
    for g in war:
        if g["strike_fire"] is not None and not g["won"]:
            print("     %s %-13s %-8s go %s fire %s end %s %s our_core_first_hit %s" % (
                tag(g), g["opponent"], g["map"], g["strike_go"], g["strike_fire"], g["end_round"], g["win_condition"],
                (g["our_core_first_hit"] or {}).get("round")))
    print("   departed and never fired:")
    for g in war:
        if g["strike_fire"] is None and g["strike_go"] is not None:
            us = g["spikes"]["us"]
            print("     %s %-13s %-8s go %s end %s %s won %d our spikes %d heals_on_own_spike %d ti100/200 %s/%s "
                  "our_core_first_hit %s" % (
                      tag(g), g["opponent"], g["map"], g["strike_go"], g["end_round"], g["win_condition"], g["won"],
                      us["spikes_built"], us["heals_on_own_spike"], g["ti"]["us"].get("100"), g["ti"]["us"].get("200"),
                      (g["our_core_first_hit"] or {}).get("round")))

    print("== B. senja (server), every game: version, opponent, go, fire, won, our spikes, our heals on own spikes")
    for g in sorted((g for g in S if g["map"] == "senja"), key=lambda g: (g["opponent"], g["version"], g.get("run", 1))):
        us = g["spikes"]["us"]
        print("   %-13s %s go %s fire %s won %d end %s %s spikes %d heals_spk %d ti100 %s" % (
            g["opponent"], tag(g), g["strike_go"], g["strike_fire"], g["won"], g["end_round"], g["win_condition"],
            us["spikes_built"], us["heals_on_own_spike"], g["ti"]["us"].get("100")))

    print("== C. departure and first-fire rounds (war mode), median over games where it happened")
    for name, gs in (("server v3", [g for g in war if g["version"] == 3]), ("server v6", [g for g in war if g["version"] == 6]),
                     ("local v3", [g for g in L if g["version"] == 3 and g["strike_mode"] == "war"]),
                     ("local v6", [g for g in L if g["version"] == 6 and g["strike_mode"] == "war"])):
        go = [g["strike_go"] for g in gs if g["strike_go"] is not None]
        fi = [g["strike_fire"] for g in gs if g["strike_fire"] is not None]
        lag = [g["strike_fire"] - g["strike_go"] for g in gs if g["strike_fire"] is not None and g["strike_go"] is not None]
        print("   %-10s games %d: departed %d (median round %s), fired %d (median round %s), median fire - go %s" % (
            name, len(gs), len(go), med(go), len(fi), med(fi), med(lag)))

    print("== D. builders spawned per game (war mode), us / them")
    for name, gs in (("server v3", [g for g in war if g["version"] == 3]), ("server v6", [g for g in war if g["version"] == 6]),
                     ("local v3", [g for g in L if g["version"] == 3 and g["strike_mode"] == "war"]),
                     ("local v6", [g for g in L if g["version"] == 6 and g["strike_mode"] == "war"])):
        print("   %-10s us %s them %s" % (name, mean([g["spikes"]["us"]["builders_spawned"] for g in gs]),
                                          mean([g["spikes"]["them"]["builders_spawned"] for g in gs])))

    print("== E. connected harvesters us / them (war mode, games still running at that round)")
    for name, gs in (("server v3", [g for g in war if g["version"] == 3]), ("server v6", [g for g in war if g["version"] == 6]),
                     ("local v6", [g for g in L if g["version"] == 6 and g["strike_mode"] == "war"])):
        out = []
        for r in (25, 50, 75, 100, 150, 200):
            u = [at(g["series"], r, 1) for g in gs]
            t = [at(g["series"], r, 2) for g in gs]
            u = [x for x in u if x is not None]
            t = [x for x in t if x is not None]
            out.append("r%d %s/%s (n %d)" % (r, mean(u), mean(t), len(u)))
        print("   %-10s %s" % (name, "; ".join(out)))
    print("   server v6 war games by peak of our connected harvesters up to r100: %s" % json.dumps(
        {str(k): v for k, v in sorted(_hist([max(row[1] for row in g["series"] if row[0] <= 100)
                                             for g in war if g["version"] == 6]).items())}))
    print("   server v6 war games: round of the first connected_drop2 (graphfeat), games with one %d of %d, median %s" % (
        sum(1 for g in war if g["version"] == 6 and g["graph_firsts"]["connected_drop2"]),
        sum(1 for g in war if g["version"] == 6),
        med([g["graph_firsts"]["connected_drop2"]["round"] for g in war
             if g["version"] == 6 and g["graph_firsts"]["connected_drop2"]])))

    print("== F. v6 war-mode losses on the server per opponent: win_condition, our core first hit")
    for opp in sorted(set(g["opponent"] for g in war)):
        gs = [g for g in war if g["version"] == 6 and g["opponent"] == opp and not g["won"]]
        cd = [g for g in gs if g["win_condition"] == "core_destroyed"]
        print("   %-13s losses %d: core_destroyed %d (end rounds %s; first hit by %s), titanium_collected %d" % (
            opp, len(gs), len(cd), sorted(g["end_round"] for g in cd),
            sorted((g["our_core_first_hit"] or {}).get("by", "-") for g in cd), len(gs) - len(cd)))
    if len(sys.argv) > 3:
        spike_lifetimes(sys.argv[3])


def spike_lifetimes(path):
    """Section G: lifetimes of our (team A) spikes that were rebuilt on the same tile, from the 'A spike (x,y) born a
    died b' lines of read_events.txt (the three games read in read.md). guard_rounds is 40 (bots/v5b/config.py:48)."""
    print("== G. read_events.txt: lifetimes (died - born) of our spikes on tiles where we built more than one")
    game = None
    per = {}
    with open(path) as fh:
        for line in fh:
            if line.startswith("== ") and "game" in line:
                game = line[3:].split(" 3")[0].split(" 0")[0].split(" 8")[0].strip()
            m = re.match(r"\s+A spike\s+\((\d+),(\d+)\) born (\d+) died (\d+|None)", line)
            if m and game:
                per.setdefault(game, {}).setdefault((int(m.group(1)), int(m.group(2))), []).append(
                    None if m.group(4) == "None" else int(m.group(4)) - int(m.group(3)))
    for game in per:
        rep = {t: v for t, v in per[game].items() if len(v) > 1}
        lives = [x for v in rep.values() for x in v if x is not None]
        print("   %-22s tiles %s: spikes %d, died %d, lifetimes %s; in 50-54 rounds %d, median %s" % (
            game, sorted(rep), sum(len(v) for v in rep.values()), len(lives), sorted(lives),
            sum(1 for x in lives if 50 <= x <= 54), med(lives)))


def _hist(xs):
    h = {}
    for x in xs:
        h[x] = h.get(x, 0) + 1
    return h


if __name__ == "__main__":
    main()
