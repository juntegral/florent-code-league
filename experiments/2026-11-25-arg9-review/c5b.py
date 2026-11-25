import gzip, json, sys, collections
rows=[json.loads(l) for l in gzip.open(sys.argv[1],'rt')]
def rate(S):
    S=[r for r in S if r["res"]["c5"] and r["res"]["c5"].get("hid")]
    k=sum(1 for r in S if r["res"]["c5"]["first_beside"] is not None and r["res"]["c5"]["first_beside"]<=150)
    return k,len(S)
for m in ("dovre",):
    for b in ("r1-8","r9-25","r26+"):
        print(m,b,rate([r for r in rows if r["map"]==m and r["band"]==b]))
print("all no oresund r1-8",rate([r for r in rows if r["map"]!="oresund" and r["band"]=="r1-8"]))
print("all no oresund",rate([r for r in rows if r["map"]!="oresund"]))
# win rate when early spike vs not, r1-8
for b in ("r1-8",):
    S=[r for r in rows if r["band"]==b and r["res"]["c5"] and r["res"]["c5"].get("hid")]
    e=[r for r in S if r["res"]["c5"]["first_beside"] is not None and r["res"]["c5"]["first_beside"]<=150]
    ne=[r for r in S if r not in e]
    print(b,"win early",sum(r["we_won"] for r in e),len(e),"win no-early",sum(r["we_won"] for r in ne),len(ne))
