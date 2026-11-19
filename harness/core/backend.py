"""Backend contract (spec section 2). A backend knows the game / the external runner; the core does not."""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PairResult:
    """d = (cand score - base score) / 2 over two games with seats swapped, in [-1, 1]; None if the run failed.
    m = the second score, the margin, in [-0.5, 0.5]: (cand share in game 1 + cand share in game 2) / 2 - 0.5; None if the
    backend has no margin or the run failed."""
    d: Optional[float]
    cost: dict = field(default_factory=dict)     # currency name -> amount
    flags: List[str] = field(default_factory=list)
    detail: str = ""                             # free text, never used for decisions
    m: Optional[float] = None


class Backend:
    name = "backend"
    parallel_safe = False    # True: play_pair may be called from several threads at once (the core then honours `workers`)
    timing_currencies = ()   # currencies that are wall-clock values: kept out of decisions and out of pairs.jsonl

    def canonical(self, cand: str) -> str:
        """Canonical text of a candidate; ValueError if it is not in the grammar."""
        raise NotImplementedError

    def units(self, phase: str, n: int, exclude: set) -> list:
        """Up to n distinct unit ids for phase in {select, confirm, score}, none in exclude."""
        raise NotImplementedError

    def play_pair(self, cand: str, base: str, unit: str, budget: str) -> PairResult:
        raise NotImplementedError

    def cluster_of(self, unit: str) -> str:
        """Cluster key of a unit (units of one cluster are not independent: same map, same position family). Default: the unit."""
        return unit

    def currencies(self) -> list:
        raise NotImplementedError

    def game_name(self) -> str:
        return ""
