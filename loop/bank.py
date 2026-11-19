"""The map bank (maps/bank/, docs/loop-v0.md section 2): which maps are fresh, which are in the select bundle, which were used.
A map is *used* once a confirmation ran on it; used maps move down to the select bundle."""
import hashlib
import os

from loop import common


def load(paths):
    return common.read_json(paths.bank_index)["maps"]


def pool_maps(paths, phase):
    """The pool's select / confirm maps from the split file. The score list is never read here."""
    if phase not in ("select", "confirm"):
        raise ValueError("only select and confirm maps may be listed here")
    return list(common.read_json(paths.pool_split)["split"][phase])


def fresh_unused(paths, state):
    used = state["bank_used"]
    return [e["name"] for e in load(paths) if e["group"] == "fresh" and e["name"] not in used]


def pick_new(paths, state, n):
    names = fresh_unused(paths, state)
    names.sort(key=lambda s: hashlib.sha256(("florent-bank-pick-v1:" + s).encode()).hexdigest())
    return names[:n]


def select_bank_maps(paths, state, k):
    """Used maps, most recently used first, then the initial select group; at most k."""
    used = sorted(state["bank_used"].items(), key=lambda kv: (-kv[1], kv[0]))
    order = [name for name, _ in used]
    order += [e["name"] for e in load(paths) if e["group"] == "select" and e["name"] not in state["bank_used"]]
    return order[:k]


def select_maps(paths, state, cfg):
    return pool_maps(paths, "select") + select_bank_maps(paths, state, cfg["select_bank_max"])


def low(paths, state, cfg):
    """None, or the reason the loop must stop and ask for more maps."""
    have = len(fresh_unused(paths, state))
    need = cfg["bank_min_factor"] * cfg["n_new"]
    if have < need:
        return "map bank low: %d fresh unused maps, need at least %d (= %d x n_new %d); make more with tools/mapgen/gen_bank.py" % (
            have, need, cfg["bank_min_factor"], cfg["n_new"])
    return None
