"""Token breakdown and rough cost of an agent or session transcript (user 2026-11-29: "앞으로 장부에 한번 적어줘").
Usage: python3 -I ops/agent_cost.py FILE.jsonl [--since ISO] [--json]
Reads assistant messages' usage (deduplicated by message id) and sums per model:
input, cache write (cache_creation_input_tokens), cache read, output.
Prices: user-supplied API list 2026-11-29 (USD per 1M; input / cached / output), reference only:
  opus 4 / 0.20 / 20, sonnet 2 / 0.10 / 10, haiku 0.10 / 0.01 / 0.50.
Cache write is priced as input (not given by the user; assumption)."""
import json, sys
PRICE = {"opus": (4.0, 0.20, 20.0), "sonnet": (2.0, 0.10, 10.0), "haiku": (0.10, 0.01, 0.50)}
def fam(m):
    m = (m or "").lower()
    return next((k for k in PRICE if k in m), "opus")
def tally(path, since=None):
    seen, agg = {}, {}
    for line in open(path, errors="replace"):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        msg = d.get("message")
        if not isinstance(msg, dict) or not isinstance(msg.get("usage"), dict):
            continue
        if since and str(d.get("timestamp", "")) < since:
            continue
        seen[msg.get("id") or id(msg)] = (msg.get("model"), msg["usage"])   # last copy of each message wins
    for model, u in seen.values():
        f = fam(model)
        a = agg.setdefault(f, {"input": 0, "cache_write": 0, "cache_read": 0, "output": 0, "msgs": 0})
        a["input"] += u.get("input_tokens") or 0
        a["cache_write"] += u.get("cache_creation_input_tokens") or 0
        a["cache_read"] += u.get("cache_read_input_tokens") or 0
        a["output"] += u.get("output_tokens") or 0
        a["msgs"] += 1
    for f, a in agg.items():
        pi, pc, po = PRICE[f]
        a["usd"] = round(((a["input"] + a["cache_write"]) * pi + a["cache_read"] * pc + a["output"] * po) / 1e6, 2)
    return agg
if __name__ == "__main__":
    args = sys.argv[1:]
    since = args[args.index("--since") + 1] if "--since" in args else None
    r = tally(args[0], since)
    print(json.dumps(r) if "--json" in args else "\n".join("%s %s" % (k, v) for k, v in r.items()))
