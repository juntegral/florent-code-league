[한국어 문서 (Korean, full version)](README.ko.md)

<p align="center">
  <img src="./assets/readme/header.svg" width="100%" alt="Florent Code League: judgment-agent bot, server-tested, a testbed for MIT Battlecode">
</p>

# Florent Code League

## What this is

The competition repo for Florent Code League: Python bots on grid maps, with a CPU limit of 10 ms per unit per round
([`docs/florent-docs.md`](docs/florent-docs.md), "CPU time limit") and best-of-7 series (same file, constants table).
It holds the bot code, the strategy for this game, match experiments and observed numbers ([`CLAUDE.md`](CLAUDE.md)).

Florent is the practice ground for MIT Battlecode: what counts is whether the decision machinery here carries over
([`CLAUDE.md`](CLAUDE.md), 2026-11-20). Game-independent principles live in
[`juntegral/judgment-node-tree`](https://github.com/juntegral/judgment-node-tree); this repo keeps a copy of its harness core in
[`harness/core/`](harness/core/).

Ladder snapshot of 2026-11-21 23:33 UTC: rank 13, rating 2336
(`loop/ladder/20261121T233325Z-ladder.json`, quoted in [`docs/scout-method.md`](docs/scout-method.md); our team id is in
[`ops/config.json`](ops/config.json)).

## How it works

<p align="center">
  <img src="./assets/readme/loop.svg" width="100%" alt="Loop: diagnose, card and argument, implement, server test, verdict, back to the card">
</p>

1. **Diagnose.** Decode replays and read lost games for the reason, not only the numbers
   ([`tools/replay/`](tools/replay/), [`docs/replay-reading-draft.md`](docs/replay-reading-draft.md),
   [`docs/scout-method.md`](docs/scout-method.md) for other teams' games).
2. **Card & argument.** Choose a card (a family of methods with its purpose and background) from the judgment node tree and
   argue the choice in writing before any result, including the cards not chosen
   ([`docs/selection-argument-3.md`](docs/selection-argument-3.md) and its siblings).
3. **Implement.** One new bot version under [`bots/`](bots/) that applies the argument (latest folder: `bots/v12/`).
4. **Server test.** Play real opponents with unrated challenges ([`ops/challenge.py`](ops/challenge.py)).
5. **Verdict.** A rule written before the result decides; verdicts go to [`docs/decisions.md`](docs/decisions.md), and the
   outcome goes back to the card as hit, miss, or out of conditions.

A scheduled cycle runs the operations steps in [`ops/CYCLE.md`](ops/CYCLE.md) (sync, self-check, intel, cards, record).

## How to use

```bash
python3 -m venv .venv && .venv/bin/pip install fcode
.venv/bin/fcode run bots/v1 bots/starter maps/fano.map26 --seed 1 --tle 10 --json   # one local match
python3 -I -m unittest discover -s loop/tests -t .                                  # loop tests
python3 -I -B rules/run_probes.py                                                   # rule probes on the local engine
python3 -I ops/selfcheck.py --no-platform                                           # machine checks of the ops state
```

`ops/intel.py` and `ops/challenge.py` talk to the platform and need an `fcode` login. The local loop is
`loop/run_iteration.py` (contract: [`loop/PROTOCOL.md`](loop/PROTOCOL.md)). Always run local matches with `--tle 10`.

## Repo map

| Path | What |
|---|---|
| [`bots/`](bots/) | Bot versions, the starter bot, probe and judge bots (`_probe/`, `_judge/`) |
| [`loop/`](loop/) | Improvement loop: referee, ledger, opponent pool, ladder snapshots, release evaluation, tests |
| [`ops/`](ops/) | Operations: intel, opponent files, gap ledger, challenges, cycle order, daily digest |
| [`tools/`](tools/) | Replay decoder and dissection (`replay/`), map generation (`mapgen/`), README assets (`readme/`) |
| [`rules/`](rules/) | Rule register, engine probes, citation lint ([`rules/README.md`](rules/README.md)) |
| [`harness/`](harness/) | Copy of the harness core and this game's config |
| [`maps/`](maps/) | Contest map pool, dev maps (`dev/`), map bank (`bank/`) |
| [`docs/`](docs/) | Rules document, designs, selection arguments, decision log |
| [`experiments/`](experiments/) | Commands and outputs of match experiments |
| [`image/`](image/) | Game sprite set (used in the header) |
| [`assets/readme/`](assets/readme/) | README images, built by `tools/readme/build_header.py` |

## Limits

- The local machine is not the server machine; local timing needs a margin ([`CLAUDE.md`](CLAUDE.md)).
- Server tests are capped at 5 per 20 minutes per account ([`docs/florent-docs.md`](docs/florent-docs.md), line 479), so
  verdicts take time.
- The cards used for current decisions are stage-1 drafts; what they predict is a hypothesis
  ([`docs/selection-argument-3.md`](docs/selection-argument-3.md), header).
- The map bank is generated to resemble the contest pool, not to match it ([`README.ko.md`](README.ko.md), limits).
- The top of the ladder is well above us: rank 1 at 3205 against our 2336 in the same snapshot
  ([`docs/scout-method.md`](docs/scout-method.md)).

## Related

- [`juntegral/judgment-node-tree`](https://github.com/juntegral/judgment-node-tree): game-independent principles (the cards) and
  the original harness core.
- [`juntegral/battlecode-comparative-analysis`](https://github.com/juntegral/battlecode-comparative-analysis): UNSW Battlecode
  2026 comparison and the playbook for the next contest.
