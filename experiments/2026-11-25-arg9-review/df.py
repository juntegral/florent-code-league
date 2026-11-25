import gzip, json, sys, collections
rows=[json.loads(l) for l in gzip.open(sys.argv[1],'rt')]
print("versions", collections.Counter(r["version"] for r in rows))
C3=[dict(c, version=r["version"], opp=r["opp"]) for r in rows for c in r["res"]["c3"]]
yes=[c for c in C3 if c["conn_t0"] is True]
df=[c for c in yes if c["death"] is not None and (c["cut_t"] is None or c["death"]<=c["cut_t"])]
print("death-first T", collections.Counter(c["death"]-c["t0"] for c in df).most_common(8))
print("death-first and cut same round", sum(1 for c in df if c["cut_t"]==c["death"]))
cf=[c for c in yes if c["cut_t"] is not None and (c["death"] is None or c["cut_t"]<c["death"])]
print("cut-first T", collections.Counter(c["cut_t"]-c["t0"] for c in cf).most_common(8))
# what happened to H after cut: died later?
print("cut-first then H died later", sum(1 for c in cf if c["death"] is not None), "of", len(cf))
print("after cut, H death delay", collections.Counter((c["death"]-c["cut_t"]) for c in cf if c["death"] is not None).most_common(6))
by=collections.Counter(c["version"] for c in yes); print("conn by version", by)
print("res keys", list(rows[0]["res"].keys()))
