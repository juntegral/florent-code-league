"""exp-b measurement: one .replay26 -> per-team presence / loss numbers (P2-FINDINGS 4.2 measures, rebuilt here).

Usage: python3 -I expb_metrics.py REPLAY [...]   (prints one JSON line per replay)
Library: metrics(path) -> {"turns", "winner", "win_condition", "A": {...}, "B": {...}}.

Definitions (team T = the defender, O = the other team):
  half         a tile is on T's half when its squared distance to T's core centre is smaller than to O's core centre
               (cores are 2x2, header position = top-left tile, so the centre is pos + 0.5). Ties count for neither.
  opp_home_wr  O builder-rounds on T's half: per round (state after that round's updates), the number of O builder bots
               standing on T's half, summed over the game.                                               (measure ga)
  away_wr      T builder-rounds on O's half (the same count the other way).                              (measure ra)
  harv_hit     T harvesters that took damage at least once (distinct entities).                          (measure na)
  harv_lost    T harvesters removed with hp <= 0 (killed; a harvester removed at hp > 0 = own destroy, not counted).
  line_hit / line_lost   the same for T conveyors + splitters.
  harv_lost_of_hit / line_lost_of_hit   lost / hit (per game; pooled ratios are computed in the analysis). (measure da)
  opp_spikes_home  O spikes placed on T's half.  core_dmg  damage taken by T's core.
  harv_built / line_built  T pieces placed (exposure).  builders_built  T builder bots placed.
  tle          T unit turns flagged tled in the replay.
  *_w200 / *_w500   opp_home_wr, away_wr, harv_hit, harv_lost, line_hit, line_lost counted only in rounds < 200 / < 500
               (fixed windows: a game that ends earlier contributes what happened before its end).
  (added 12-11, main-session review: split "pinned at home" / "built fewer, died" / "came and died fast")
  entries_home O builder entries into T's half (a visit = consecutive rounds an O builder stands on T's half;
               an entry is the first round of a visit, including a builder placed there).
  visits_died  O visits on T's half that ended with that O builder removed (killed while visiting).
  visit_med / visit_mean   median / mean visit length in rounds (O visits on T's half; open visits close at game end).
  bot_wr       T builder-rounds anywhere.   home_wr  T builder-rounds on T's own half.   builders_lost  T builders removed.
Win (measure ma) comes from the replay's winner field."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

LINE = ("conveyor", "splitter")


def metrics(path):
    rp = decode.read_replay(path)
    mp = rp.get("map", {})
    cores = {}
    for c in mp.get("cores", []):
        x, y = decode._pos(c.get("position"))
        cores[decode.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)
    ca, cb = cores["A"], cores["B"]

    def half(x, y):
        da = (x - ca[0]) ** 2 + (y - ca[1]) ** 2
        db = (x - cb[0]) ** 2 + (y - cb[1]) ** 2
        return "A" if da < db else "B" if db < da else None

    ents = {}       # id -> [team, kind, x, y, hp]
    bots = {}       # builder id -> team (live)
    hit = set()
    keys = ("opp_home_wr", "away_wr", "harv_hit", "harv_lost", "line_hit", "line_lost", "opp_spikes_home", "core_dmg",
            "harv_built", "line_built", "builders_built", "tle", "harv_lost_any", "line_lost_any",
            "visits_died", "bot_wr", "builders_lost", "entries_home", "home_wr")
    WK = ("opp_home_wr", "away_wr", "harv_hit", "harv_lost", "line_hit", "line_lost", "entries_home", "home_wr")
    keys = keys + tuple("%s_w%d" % (k, w) for w in (200, 500) for k in WK)
    out = {t: {k: 0 for k in keys} for t in ("A", "B")}
    visit = {}      # O builder id -> (defender half, start round) while visiting
    vlens = {"A": [], "B": []}  # keyed by defender

    def add(t, k, r):
        o = out[t]
        o[k] += 1
        if r < 500:
            o[k + "_w500"] += 1
            if r < 200:
                o[k + "_w200"] += 1
    for c in mp.get("cores", []):
        x, y = decode._pos(c.get("position"))
        ents[c.get("id", 0)] = [decode.team_name(c.get("team", 0)), "core", x, y, 500]
    turns = rp.get("turns", [])
    for r, turn in enumerate(turns):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = decode._kind_of(e)
                if kind is None:
                    continue
                i = e.get("id", 0)
                if i in ents:
                    continue
                x, y = decode._pos(e.get("position"))
                t = decode.team_name(e.get("team", 0))
                ents[i] = [t, kind, x, y, e.get("hp", 0)]
                o = out[t]
                if kind == "builder_bot":
                    bots[i] = t
                    o["builders_built"] += 1
                elif kind == "harvester":
                    o["harv_built"] += 1
                elif kind in LINE:
                    o["line_built"] += 1
                elif kind == "spike":
                    h = half(x, y)
                    if h is not None and h != t:
                        out[h]["opp_spikes_home"] += 1
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                e = ents.get(m.get("id", 0))
                if e:
                    e[2], e[3] = decode._pos(m.get("to"))
            elif "update_hp" in u:
                h = u["update_hp"]
                i = h.get("id", 0)
                e = ents.get(i)
                d = h.get("delta", 0)
                if e:
                    e[4] += d
                    if d < 0:
                        if e[1] == "core":
                            out[e[0]]["core_dmg"] += -d
                        elif e[1] == "harvester" or e[1] in LINE:
                            if i not in hit:
                                hit.add(i)
                                add(e[0], "harv_hit" if e[1] == "harvester" else "line_hit", r)
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                bt = bots.pop(i, None)
                if bt is not None:
                    out[bt]["builders_lost"] += 1
                    v = visit.pop(i, None)
                    if v is not None:
                        vlens[v[0]].append(r - v[1])
                        out[v[0]]["visits_died"] += 1
                if e and (e[1] == "harvester" or e[1] in LINE):
                    k = "harv" if e[1] == "harvester" else "line"
                    out[e[0]][k + "_lost_any"] += 1
                    if e[4] <= 0:
                        add(e[0], k + "_lost", r)
            elif "bot_output" in u:
                bo = u["bot_output"]
                if bo.get("tled"):
                    e = ents.get(bo.get("id", 0))
                    if e:
                        out[e[0]]["tle"] += 1
        for i, t in bots.items():
            e = ents[i]
            h = half(e[2], e[3])
            out[t]["bot_wr"] += 1
            v = visit.get(i)
            if v is not None and v[0] != h:
                vlens[v[0]].append(r - v[1])
                del visit[i]
                v = None
            if h is None:
                continue
            if h == t:
                add(t, "home_wr", r)
                continue
            if v is None:
                visit[i] = (h, r)
                add(h, "entries_home", r)
            add(t, "away_wr", r)
            add(h, "opp_home_wr", r)
    for i, v in visit.items():
        vlens[v[0]].append(len(turns) - v[1])
    for t in ("A", "B"):
        L = sorted(vlens[t])
        out[t]["visit_med"] = L[len(L) // 2] if L else 0
        out[t]["visit_mean"] = round(sum(L) / len(L), 2) if L else 0
    w = rp.get("winner")
    return {"turns": len(turns), "winner": decode.team_name(w) if w is not None else None,
            "win_condition": rp.get("win_condition"), "A": out["A"], "B": out["B"]}


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(json.dumps(metrics(p)))
