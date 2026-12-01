#!/usr/bin/env python3
"""v109 table: per (map, seat, opp, seed) the base and arm games side by side (us-W/L, Ti us/them, first arrival round at
the enemy core's Chebyshev-3 ring, raiders that arrived, their (born, arrived, died), launchers built / standing at the end,
siege spikes / barriers, Tracebacks, TLE).  Usage: python3 -I sum109.py RES.jsonl"""
import json
import sys


def cell(d):
    if d is None:
        return "-"
    sg = d.get("siege", {})
    return "%s %s/%s arr%s n%s lau%s/%s sp%s bar%s tb%s tle%s rdr%s" % (
        "W" if d.get("us_w") else "L", d.get("us_ti"), d.get("op_ti"), d.get("arr1"), d.get("n_arr"), d.get("lau"),
        d.get("lau_end"), sg.get("throw.siege spike", 0), sg.get("throw.siege barrier", 0), d.get("tb"), d.get("tle"),
        d.get("rdr", [])[:3])


def main():
    rows = {}
    for line in open(sys.argv[1]):
        d = json.loads(line)
        k = (d["map"], d["seat"], d["opp"], d["seed"])
        rows.setdefault(k, {})[d["us"]] = d
    for k in sorted(rows):
        v = rows[k]
        for us in sorted(v):
            print("%-10s %s %-26s s%d %-5s %s" % (k[0], k[1], k[2], k[3], us, cell(v[us])))


if __name__ == "__main__":
    main()
