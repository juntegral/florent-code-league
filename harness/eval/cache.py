"""Game cache with a same-play ledger (DESIGN.md section 5).

Layout under the cache root (outside git):
  builds/<tree hash>/            materialized bots (tree.py)
  games/<tool key>/<game key>.json   one finished game; written atomically; errors are never written
  results/                       result files of runs
The tool key hashes the engine identity, the core's source and the adapter's source. A new tool key starts an empty
folder: older folders are set aside (kept, not read). The ledger (a file in the competition repo, not part of any hash,
so editing it keeps the cache) lists older tool keys whose games were replayed on a newer tool key with identical
results; only those older folders are read again, after the current one, and only for reproducible games.
"""
import json
import os
import tempfile
import time


def tool_key_dirs(games_root):
    if not os.path.isdir(games_root):
        return []
    return sorted(d for d in os.listdir(games_root) if os.path.isdir(os.path.join(games_root, d)))


def read_ledger(path):
    rows = []
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue        # a broken line trusts nothing
    return rows


def trusted_keys(ledger_rows, current):
    """[current, then older keys trusted for it]. A row trusts `old` for `new` only when every replayed game was
    identical (identical == checked > 0). Trust carries over: a key trusted for a key that is trusted is trusted."""
    out, todo = [current], [current]
    while todo:
        k = todo.pop(0)
        for r in ledger_rows:
            if r.get("new") == k and r.get("old") not in out and r.get("checked", 0) > 0 \
                    and r.get("identical") == r.get("checked"):
                out.append(r["old"])
                todo.append(r["old"])
    return out


class GameCache:
    def __init__(self, root, tool_key, ledger_path, read=True):
        self.root = root
        self.games_root = os.path.join(root, "games")
        self.tool_key = tool_key
        self.dir = os.path.join(self.games_root, tool_key)
        self.ledger_path = ledger_path
        self.trusted = trusted_keys(read_ledger(ledger_path), tool_key)
        self.read = read
        os.makedirs(self.dir, exist_ok=True)

    def get(self, key, old_ok=True):
        """The cached game, from the current key's folder or a trusted older one.
        Trust in an older key was earned only on reproducible games (DESIGN 5.3), so an older folder answers only when
        old_ok (the caller's current judgement that neither bot may vary by itself) and the entry itself was recorded as
        not load-sensitive (no time events, bots not may_vary then). Other games from older keys are misses."""
        if not self.read:
            return None
        for tk in self.trusted:
            if tk != self.tool_key and not old_ok:
                continue
            p = os.path.join(self.games_root, tk, key + ".json")
            try:
                with open(p, encoding="utf-8") as f:
                    e = json.load(f)
            except (OSError, ValueError):
                continue            # missing or unreadable: a miss, never an error
            if tk != self.tool_key and e.get("load_sensitive", True):
                continue            # a load-sensitive game was never checked by the same-play replay
            if e.get("key") == key and e.get("winner") in ("A", "B", "draw") and not e.get("error"):
                e["_from"] = tk
                return e
        return None

    def put(self, key, entry):
        if entry.get("error") or entry.get("winner") not in ("A", "B", "draw"):
            raise ValueError("errored games are never cached")
        entry = dict(entry, key=key, tool_key=self.tool_key)
        fd, tmp = tempfile.mkstemp(prefix=".g-", dir=self.dir)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(entry, f, sort_keys=True)
        os.replace(tmp, os.path.join(self.dir, key + ".json"))

    def entries(self, tool_key):
        d = os.path.join(self.games_root, tool_key)
        out = []
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if fn.endswith(".json") and not fn.startswith("."):
                try:
                    with open(os.path.join(d, fn), encoding="utf-8") as f:
                        out.append(json.load(f))
                except (OSError, ValueError):
                    continue
        return out

    def aside(self):
        """Tool-key folders that are neither current nor trusted: {key: number of games}."""
        return {k: len([f for f in os.listdir(os.path.join(self.games_root, k)) if f.endswith(".json")])
                for k in tool_key_dirs(self.games_root) if k not in self.trusted}

    def append_ledger(self, row):
        row = dict(row, utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        with open(self.ledger_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        self.trusted = trusted_keys(read_ledger(self.ledger_path), self.tool_key)
