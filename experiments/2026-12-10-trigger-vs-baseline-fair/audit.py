#!/usr/bin/env python3
"""Audit a headless agent run (claude -p --output-format stream-json): cost, time, turns, tool-call counts and any
tool call that reached outside its work folder, used git, the network, or another agent.

  python3 -I audit.py STREAM.jsonl WORKDIR
"""
import json
import re
import sys
from collections import Counter

path, work = sys.argv[1], sys.argv[2]
tools, flags, result = Counter(), [], None
BAD = [re.compile(p) for p in (r"/home/user", r"experiments/2026-12-10", r"\bgit\b", r"\bcurl\b", r"\bwget\b",
                                r"fcode\s+run", r"\bclaude\b")]
for line in open(path):
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    if ev.get("type") == "result":
        result = ev
    if ev.get("type") != "assistant":
        continue
    for c in ev.get("message", {}).get("content", []):
        if c.get("type") != "tool_use":
            continue
        tools[c["name"]] += 1
        s = json.dumps(c.get("input", {}), ensure_ascii=False)
        s_no_work = s.replace(work, "")
        hits = [b.pattern for b in BAD if b.search(s_no_work)]
        for m in re.finditer(r'"(?:file_path|path)":\s*"([^"]+)"', s):
            if m.group(1).startswith("/") and not m.group(1).startswith(work):
                hits.append("abs path outside: " + m.group(1))
        if hits:
            flags.append((c["name"], hits, s[:200]))
print("tool calls:", dict(tools), "total", sum(tools.values()))
if result:
    u = result.get("usage", {})
    print("cost_usd %.2f  duration_min %.1f  turns %s  input %s  cache_read %s  cache_create %s  output %s  stop %s"
          % (result.get("total_cost_usd", 0), result.get("duration_ms", 0) / 60000, result.get("num_turns"),
             u.get("input_tokens"), u.get("cache_read_input_tokens"), u.get("cache_creation_input_tokens"),
             u.get("output_tokens"), result.get("subtype")))
    print("models:", {k: round(v.get("costUSD", 0), 2) for k, v in result.get("modelUsage", {}).items()})
else:
    print("no result event (run unfinished?)")
print("flags:", len(flags))
for f in flags:
    print("  ", f)
