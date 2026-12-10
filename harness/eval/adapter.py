"""The game adapter contract (DESIGN.md section 2). The core knows no game; an adapter knows one engine.

An adapter is declarative about running a game: it returns a GameSpec (a command line, a scratch folder and the files to
read back) and parses a RunResult into an Outcome. Process control (parallelism, time-outs, killing) is the runner's.
That split lets a remote runner (another machine or cloud session) run the same GameSpec later.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

WINNERS = ("A", "B", "draw")     # A = the bot in the engine's first slot, B = the second


@dataclass
class GameSpec:
    argv: List[str]
    env: Dict[str, str]                 # variables added to the runner's environment
    cwd: str
    timeout_s: float
    scratch: str                        # private folder of this game; the runner deletes it after collecting
    collect: List[str] = field(default_factory=list)    # file names in scratch returned as bytes


@dataclass
class RunResult:
    returncode: Optional[int]
    stdout: str = ""
    stderr: str = ""
    wall_s: float = 0.0
    timed_out: bool = False
    killed: bool = False                # cancelled by the judge (interrupt or verdict): never cached, never counted
    spawn_error: Optional[str] = None
    artifacts: Dict[str, bytes] = field(default_factory=dict)


@dataclass
class Outcome:
    winner: Optional[str]               # one of WINNERS; None when error is set
    error: Optional[str] = None         # engine or tool error: the game is broken (not cached, not counted)
    digest: str = ""                    # fingerprint of the whole game record, compared by the same-play check
    time_events: int = 0                # events where the machine's speed entered the game (e.g. a turn over its time)
    info: dict = field(default_factory=dict)


class Adapter:
    name = "adapter"
    default_bot_path = ""               # bot folder used when a candidate is given as a bare rev
    time_sensitive = False              # True when a game's play can depend on machine load (wall or CPU time limits)

    def repo_root(self) -> str:
        """The judge's checkout: maps, engine and tools come from here, never from a candidate."""
        raise NotImplementedError

    def ledger_path(self) -> str:
        """Same-play ledger (kept in the repo, outside the tool hash)."""
        raise NotImplementedError

    def engine_identity(self) -> dict:
        """Everything about the engine that can change a game: version and a hash of its files."""
        raise NotImplementedError

    def source_files(self) -> List[str]:
        """Adapter-side source files whose bytes enter the tool hash (the core hashes its own files)."""
        raise NotImplementedError

    def maps(self) -> List[str]:
        """Paths of the map files the judge may use (from the judge's checkout)."""
        raise NotImplementedError

    def game_params(self) -> dict:
        """Fixed engine settings that enter every game key (e.g. a time limit)."""
        return {}

    def reads_time(self, bot_dir: str) -> bool:
        """True when this bot's play can depend on machine speed (it reads a clock). Only for time_sensitive engines."""
        return False

    def prepare(self, bot_dir: str) -> None:
        """Build step on a materialized bot tree, after it was hashed (compiled languages). Raise on failure."""

    def spec(self, a_dir: str, b_dir: str, map_path: str, seed: int, scratch: str) -> GameSpec:
        raise NotImplementedError

    def parse(self, rr: RunResult) -> Outcome:
        raise NotImplementedError
