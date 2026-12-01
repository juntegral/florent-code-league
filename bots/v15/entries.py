"""Entry settings of v15: small named params sets (docs/architecture-v15.md 5). Each set is a flat dict
{"<section>.<key>": value} over the params defaults (the base: v20's settings since the cleanup of 2026-11-26); an entry
file builds its player with make_player(params.as_cfg(<set>, <set>, ...)), later sets winning. bots/v14/entries.py layered
DEFAULT (all off) -> V4D -> BASE -> SHIP -> SHIP2 -> SHIP3; that history is in the 출처 lines of params.py. Until the
cleanup every set gave, through as_cfg, the same nested dict as the bots/v14 set of the same name
(experiments/2026-11-22-v15-step12/params_eq.py); the baked-in keys are gone, so that equality ends there.

  BASE26         the base since the cleanup of 2026-11-26 (docs/cleanup-r1-2026-11-26.md, docs/build-r1clean-2026-11-26.md):
                 v20's settings. The defaults of params.py carry them (the four values v20 set apart from SHIP3, rng.seed
                 spawn, rng.yield tile, line.hold chain, line.duel.in_vision clocked, are baked into the code), so the set is
                 empty; the decision log is MARK: main_base26.py = BASE26 + MARK is the upload entry.
  SHIP3 / SHIP   v13's names for the defaults: main_base.py. Since the cleanup the defaults are BASE26, so this no longer
                 plays v13 (v13's seeding by unit id and line.hold off are gone from the code; git history has them).
  SHIP3D         SHIP3 with deterministic seeding (architecture 6; experiments/2026-11-25-v15-step45): an alias of BASE26
                 since the cleanup (the uploads of v15-v19 on SHIP3D had line.hold off: their trees are in git history)
  PKG1           package 1 (argument 10 14, 16): BASE26 + line.relay "act" (P1) + claim.ghost "core" (P5); main_pkg1.py (upload
                 entry, + MARK). PKG1_NOP5 = P1 only (the first PKG1), PKG1_NOP1 = P5 only: the per-part counterfactuals
  PKG2           package 2 (argument 11 3, 8, 12, 13): BASE26 + claim.ghost "core" (P5, the base of both arms) + chain.ring
                 "mine" (M1) + claim.rekill "open" (M2); main_pkg2.py (upload entry, + MARK). PKG2_BASE = P5 only,
                 PKG2_NOM1 = M1 off, PKG2_NOM2 = M2 off: the references and per-part counterfactuals
  PKG3           package 3 "공격 가시" (argument 12 3, 12.10, 13): BASE26 + raid.off (C1, the raider) + raid.pass (C2, a spike on
                 the way) + nav.launcher (C3, launcher-adjacent avoidance); main_pkg3.py (upload entry, + MARK). PKG3_BASE =
                 BASE26 (the bundle off), PKG3_NOC1 / NOC2 / NOC3 = one part off: the per-part counterfactuals; c_log_pkg3*.py
                 (+ LOG) are the local counting copies
  PKG4           package 4 "코어 입구 지킴" (argument 13 3, 12.10, 13, 14): PKG4_BASE (= BASE26) + ring.cover "mine_any" (K1) +
                 line.relink "core" (K2); main_pkg4.py (+ MARK). PKG4_NOK1 / NOK2 = one part off, PKG4_K1B26 = BASE26 + K1,
                 PKG4_ON3 = PKG3 + K1 + K2 (main_pkg4on3.py); c_log_pkg4*.py, c_log_base26.py (+ LOG) the counting copies
  ARMA           arm A = SHIP3 + claim.first + claim.contest (docs/selection-argument-7.md 4.5, 13.3): main.py
  FIRSTONLY      claim.first alone (local behaviour scenes only)
  REPORT, LOG, MARK, DEFX   the debug sets: MARK (the decision log, run_dlog.py) is on in the upload-facing entries and
                 off in the base reference (main_base)
The add-ons of earlier arguments (all off) are kept as sets so that an entry can still turn one on."""
from posture import CLAIM, TIDEF2, SHIP3  # noqa: F401
from mapcfg import MAPCFG  # noqa: F401  (v57: per-map override sets)

SHIP = SHIP3
BASE26 = {}                                      # v20's settings: the params defaults (the cleanup of 2026-11-26)
SHIP3D = BASE26                                  # the name of the seeding step's base (main_ship3d*.py); = BASE26 now
# the hypotheses of 2026-11-25 (docs/hypotheses-2026-11-25.md top 6), each a switch off in BASE26, on in its own entry
# (main_ship3d_<name>.py = SHIP3D + the set + MARK; experiments/2026-11-25-hyp-build). C1 (line.hold True) is gone: its
# C1n form, line.hold chain, is the base's plain code (verdict-arg9: v20)
RING = {"chain.ring": True}                      # B1+E4: cover the first harvester's 8-tile ring (dec_claim)
SENTINEL = {"defense.sentinel_first": True}      # A4+C5: the core's sentinel first, answered off its line (defend)
RISK = {"chain.path": "risk"}                    # A2: the chain path pays for spike reach (dec_claim, nav.chain_risk)
FOLD = {"strike.depart": "fold"}                 # E3+A3: fold the strike preparation while our economy test fails
RELAY_SHADOW = {"line.relay": "shadow"}          # R3 shadow: log what R3 would do, no action (dec_line.relay_eval)
RELAY = {"line.relay": True}                     # R3: lay the lost bundle back on the old path (dec_line.relay_site)
# the arms built on v20 (2026-11-25, docs/build-b1e3fix-2026-11-25.md): v20 = BASE26 + MARK (it was SHIP3D + line.hold chain +
# MARK) is the live version, so a new arm is BASE20 plus one switch (main_ship3d_<name>20.py = the set + MARK)
BASE20 = BASE26
RING20 = dict(BASE20, **RING)                    # B1 fixed: the ring on the team's first titanium plan only (dec_claim)
FOLD20 = dict(BASE20, **FOLD)                    # E3 fixed: exit at once, standing harvesters counted, base store (dec_strike)
RELAY20 = dict(BASE20, **RELAY)                  # R3 acting (dec_line.relay_site)
# the state-slot build (2026-11-26, docs/build-stateslot-2026-11-26.md): the builder's state slot and commit_step change
# nothing; with debug.log on, a builder prints one stderr line `DL task_drop ...` per task end (Builder.task_drop_dl).
# TASKLOG20 = v20 + debug.log: diagnosis only (main_ship3d_tasklog20.py), never an upload entry
TASKLOG = {"debug.log": True}
TASKLOG20 = dict(BASE20, **TASKLOG)
# package 1, part P1 (docs/selection-argument-10.md 14, docs/build-pkg1-2026-11-26.md): R3 acts only (no hold), owns H's re-link,
# pauses when another branch takes the turn, ends when H delivers (deliv) or another line of mine took a tile (race_lost).
# main_pkg1.py = PKG1 + MARK is the upload entry; c_log_pkg1.py = PKG1 + MARK + LOG is the local counting copy (never uploaded)
PKG1_NOP5 = dict(BASE26, **{"line.relay": "act"})                          # P1 only: the first PKG1 (build-pkg1-2026-11-26)
PKG1_NOP1 = dict(BASE26, **{"claim.ghost": "core"})                        # P5 only (counterfactual of the P1 part)
PKG1 = dict(BASE26, **{"line.relay": "act", "claim.ghost": "core"})        # P1 + P5 (docs/selection-argument-10.md 14, 16)
# package 2 "가시 막기" (docs/selection-argument-11.md 3, 8, 12, 13; docs/build-pkg2-2026-11-26.md): M1 chain.ring "mine" (mines on the
# ring of every titanium task) + M2 claim.rekill "open" (reopen a killed titanium tile seen empty with no spike beside), on P5
# (claim.ghost "core") in every arm (12.5). PKG2_BASE = BASE26 + P5 only: the reference of the identity check 2 and of the (ㄱ)
# tool (13.3). main_pkg2.py = PKG2 + MARK is the upload entry; c_log_pkg2*.py (+ LOG) are the local counting copies
PKG2_BASE = dict(BASE26, **{"claim.ghost": "core"})                                     # P5 only
PKG2 = dict(PKG2_BASE, **{"chain.ring": "mine", "claim.rekill": "open"})                # P5 + M1 + M2
PKG2_NOM1 = dict(PKG2, **{"chain.ring": False})                                         # M1 off (P5 + M2)
PKG2_NOM2 = dict(PKG2, **{"claim.rekill": False})                                       # M2 off (P5 + M1): the (ㄱ) arm
# package 3 "공격 가시" (docs/selection-argument-12.md 3, 12.10, 13; docs/build-pkg3-2026-11-27.md): C1 raid.off (one idle worker is
# the raider), C2 raid.pass (a spike placed on the way in the enemy half), C3 nav.launcher (no walk or stand beside a known
# enemy launcher, step off first), on BASE26 (the live v20; argument 12 5, 12.12). main_pkg3.py = PKG3 + MARK is the upload
# entry; c_log_pkg3*.py (+ LOG) are the local counting copies
PKG3_BASE = BASE26                                                                      # the bundle off
PKG3 = dict(BASE26, **{"raid.off": True, "raid.pass": True, "nav.launcher": True})       # C1 + C2 + C3
PKG3_NOC1 = dict(PKG3, **{"raid.off": False})                                           # C1 off (C2 + C3)
PKG3_NOC2 = dict(PKG3, **{"raid.pass": False})                                          # C2 off (C1 + C3)
PKG3_NOC3 = dict(PKG3, **{"nav.launcher": False})                                       # C3 off (C1 + C2)
ACT30 = dict(BASE26, **{"nav.launcher": True})                                          # v30: base26 + C3 (argument 12 verdict, docs/verdict-arg12.md)
V31 = dict(ACT30, **{"raid.off": True, "ring.cover": "mine_any", "line.relink": "core"})        # v31: v30 + C1 + K1 + K2 (2026-11-29, free-hand ruling)
V32 = dict(V31, **{"claim.chain_only": True, "line.live": "stack", "chain.path": "risk"})   # v32: v31 + chain-first harvesters + live-line K1/K2 + spike-reach detour of (re)planned chains (docs/build-v32-2026-11-29.md)
V32B = dict(V31, **{"line.live": "stack", "chain.path": "risk"})                           # v32 without claim.chain_only (2026-11-29: chain_only lowered the local lever)
V33 = dict(V32B, **{"raid.pick": "spawn", "raid.order": "ring", "raid.sd": 190})          # v33: v32b + a spawned raider, ring-first targets, self-destruct at its end or r190 (docs/build-v33-2026-11-29.md)
V33B = dict(V33, **{"raid.spawn_after": (3, 80)})                                       # v33b: v33, the raider spawned at >= 3 live Ti lines into the core or r80
V33R = dict(V32B, **{"line.relink_fix": True, "claim.backoff": 30, "claim.far_gate": True})  # v33r: v32b + the three fixes of experiments/2026-11-29-zero-conn (docs/build-v33r-2026-11-29.md)
V33S = dict(V32B, **{"line.relink_fix": True, "claim.backoff": 30})                          # V33R without claim.far_gate (hallands)
V33T = dict(V32B, **{"line.relink_fix": True})                                            # relink fix alone
V33X = dict(V32B, **{"raid.pass": True, "raid.again": 300, "raid.order": "ring"})          # v33x: v32b + C2 spike-on-the-way + re-named roam raiders until r300 + ring-first targets (docs/build-v33x-2026-11-29.md)
V34E = dict(V33X, **{"unspike.on": True})                                                # v34e: v33x + spike.unspike (my spike + heal beside a blocking enemy spike; c3.narrow alone was worse locally) (docs/build-v34e-2026-11-29.md)
V34D = dict(V34E, **{"defense.rush": True, "defense.sentinel_first": True})                  # v34d: v34e + the anti-sentinel-rush answer (spikes beside, builder attacks, promise slot) + sentinel_first (docs/build-v34d-2026-11-29.md)
V35B = dict(V34D, **{"defense.heal_hold": 300})                                               # v35b: v34d + defense.heal_hold 300 (no core heal above 300 HP while a rush target is known and Ti is below the rush answer price) (docs/build-v35b-2026-11-29.md)
V35T = dict(V34D, **{"push.from": 600, "push.reopen": 50, "push.raid_stop": True})          # v35t: v34d + the late Ti push from r600 (pulse gated on core HP loss, not the alarm; run starts whenever the stock pays; closed Ti ores reopened every 50 rounds; raid name back, no raid.pass spike) (docs/build-v35t-2026-11-29.md)
V36 = dict(V34D, **{"bots.lean": 3})                                                     # v36: v34d + bots.lean 3 (builder target = builders with work + 1 for untaken open ores, floor 3; sustained explorers report idle and take the cull) (docs/build-v36-2026-11-29.md)
V37 = dict(V34D, **{"defense.sen_face": True, "ring.cover_early": True})  # v37: v34d + sen_face (a rush target counts as answered only on my sentinel's facing line) + ring.cover_early (K1 covers standing Ti lines before they deliver); defense.watch stays 0 (local harm, docs/build-v37-2026-11-29.md)
V38 = dict(V35T, **{"defense.sen_face": True, "ring.cover_early": True})  # v38: v35t + v37 switches (sen_face, ring.cover_early)
V39 = dict(V38, **{"volt.retry": (20, 20, 8), "volt.keep": 40, "line.live_volt": True})  # v39: v38 + Voltium home: early Voltium reopen while ammo < 40 + Voltium lines live for K2 relink; ring.cover_volt built but off (local harm, docs/build-v39-2026-11-29.md)
V40 = dict(V39, **{"ring.cover_band": 4})  # v40: v39 + K1 cover band d 2-4 (mines beside my lines out to Chebyshev 4 of my core, not only d 2) (docs/build-v40-2026-11-29.md)
V41 = dict(V39, **{"defense.bank": 100})  # v41: v39 + defense.bank 100 (task builds leave the rush answer price while an enemy turret stands within rush_r2 of my core, 100 rounds after; banked counter-sentinel without heal keep) (docs/build-v41-2026-11-29.md)
V42 = dict(V39, **{"ring.cover_band": 4, "defense.bank": 100})  # v42: v39 + v40 cover band + v41 rush bank (docs/build-v40-2026-11-29.md, docs/build-v41-2026-11-29.md)
V43 = dict(V39, **{"ring.cover_band": 4, "defense.bank": 100, "defense.heal_free": True, "defense.rush_free": True})  # v43: v42 + defense.heal_free (core-heal walk to ring tiles free of my builders, rush healers stay) + defense.rush_free (rush spike/sentinel tiles without a builder on them); v42 vs rusht heimaey A (docs/build-v43-2026-11-29.md)
V44 = dict(V43, **{"ring.cover_near": True})  # v44: v43 + ring.cover_near (K1 cover tiles nearest band first: v43 fano A vs rusht named the d = 2 tile late and lost its r34 raid.pass) (docs/build-v44-2026-11-29.md)
V45 = dict(V44, **{"turret.rotate": True})  # v45: v44 + turret.rotate (a gunner with no enemy on its line turns, 10 Ti, to a line whose first target is an enemy turret in its vision; v44 vs rusht heimaey B: my gunner faced south beside the enemy sentinel that shot my core r141-551) (docs/build-v45-2026-11-29.md)
V45HB = dict(V45, **{"defense.heal_budget": True})  # tried, not in v45: + defense.heal_budget (heimaey B r217 vs r551: the counter-sentinel killed (17,9) r179, rusht had two more by r185)
V46 = dict(V44, **{"regrow.on": True})  # v46: v44 + econ.regrow (regrow.reuse: a cut line's dead conveyors are laid over; regrow.reopen: closed Ti ores reopen every 20 rounds while delivering harvesters < 1 + r/40) (docs/build-v46-2026-11-29.md)
V47 = dict(V44, **{"raid.order": "entrance", "siege.keep": (2, 20, 400, 3, 0)})  # v47: v44 + core-entrance siege (spec B, experiments/2026-11-29-top7-study): the roam raider spikes Chebyshev 2 (then 3) of the enemy core and keeps >= 2 alive r20-r400, re-named when dead (docs/build-v47-2026-11-29.md)
V47S = dict(V47, **{"raid.pick": "spawn", "raid.sd": 400, "raid.spawn_after": (2, 10)})  # tried, not in v47: the siege raider spawned at r10 (local 2/12 vs v44; r40 spawn 4/12; roam 5/12)
V48 = dict(V44, **{"regrow.on": True, "volt.first": False, "lam.on": True, "lam.gate": ("cover", "pulse", "raid"), "lam.tier": True, "lam.r_from": 990, "lam.relink": True, "lam.volt": True})  # v48: v44 + econ.lambda (lambda gate on K1 cover mines, late pulse, raider naming; econ.tier R* = two spikes while a threat is seen, no calm R*; relink first with v46 regrow; Voltium just in time) (docs/build-v48-2026-11-29.md)
V48R = dict(V48, **{"lam.r_from": 80})  # tried, not in v48: the calm R* (two spikes - 40 from r80): local 8-4 / 5-1 / 3-3 vs v44 / cutt / rusht against v48's 9-3 / 5-1 / 5-1
V48H = dict(V48R, **{"lam.gate": ("cover", "pulse", "raid", "heal")})  # tried, not in v48: + the heal gate (a core heal above half HP, rho 2): v48h vs rusht heimaey A core lost r176 (without it r638)
V47H = dict(V47, **{"siege.keep": (2, 20, 400, 3, 1)})  # tried, not in v47: below 2 alive the siege spike also leaves a harvester's Ti (local seed 2 4/12 vs v44, entrance spikes by r200 2.7 a game)
V49 = dict(V44, **{"raid.order": "entrance", "siege.keep": (2, 20, 400, 3, 0), "strike.finish": (200, 140, 2, 40), "turret.face_multi": True, "turret.rotate_cover": True})  # v49: v44 + v47 siege under a finish gate (strike.finish: enemy core seen and no enemy sentinel/gunner within r2 64 -> finishing sentinels at Chebyshev 3-4, healer first; closed -> light siege unless Ti slack) + turret.face_multi + turret.rotate_cover (docs/build-v49-2026-11-29.md)
V50 = dict(V48, **{"raid.order": "entrance", "siege.keep": (2, 20, 400, 3, 0), "strike.finish": (200, 140, 2, 40), "turret.face_multi": True, "turret.rotate_cover": True})  # v50: v48 (econ.lambda) + v49 switches (strike.finish, turret.face_multi, turret.rotate_cover)
V51 = dict(V50, **{"rewatch.on": True, "rewatch.drop": 4, "rewatch.unmapped": True})  # v51: v50 + econ.rewatch (the core watches its entrances; one that went quiet or lost a harvester's stacks reopens its delivered Ti ores as cut lines, first on the board) (docs/build-v51-2026-11-29.md)
V51F = dict(V51, **{"medic.on": "cut", "medic.n": 1, "claim.cut_idle": True})  # tried, not in v51: + medic "cut" + claim.cut_idle (local vs cutt recovery 45% / 38% seed 1 / 2, blackout 42% / 42%)
V51D = dict(V51, **{"claim.cut_idle": True})  # tried, not in v51: + claim.cut_idle (vs cutt blackout 42% / 33% against v51 25% / 25%)
V51B = dict(V50, **{"rewatch.on": True, "medic.on": "cut", "medic.n": 1, "claim.cut_idle": True})  # tried: rewatch quiet only + medic cut + cut_idle (local recovery 39% / 39% vs cutt / v50)
V51A = dict(V50, **{"rewatch.on": True, "medic.on": "cut", "medic.n": 1})  # tried: rewatch quiet + medic cut (local recovery 27% / 29%)
V51R = dict(V50, **{"rewatch.on": True})  # tried: rewatch quiet only (local recovery 35% / 35%: 32 of 52 fires reopened nothing)
V51M = dict(V50, **{"medic.on": True})  # tried: econ.medic inflow form (2 extra builders while the Ti inflow is below target; local recovery 23% / 26% vs v50 38% / 35%)
V54 = dict(V50, **{"volt.first": True, "lam.volt": False})  # v54: v50 with early Voltium back (server v41 losses had ammo 0: TF senja, O(1) senja, Fable dovre; experiments/2026-11-29-regressions, docs/build-v53-2026-11-29.md)
V55 = dict(V54, **{"push.busy": (400, 900), "race.pit_explore": True})  # v55: v54 + push.busy (from r900 a worker with a task may pulse while the stock is >= keep + 400 + kk harvester prices) + race.pit_explore (economy map: no exploration points in or across the pit) (docs/build-v55-2026-11-29.md)
V56 = dict(V54, **{"rewatch.on": True, "rewatch.drop": 4, "rewatch.unmapped": True, "raid.ferry": 60, "lau.snatch": (3, 20, 2)})  # v56: v54 + v51 rewatch + v52 ferry/snatch (docs/build-v51-2026-11-29.md, docs/build-v52-2026-11-29.md)
V57 = V56  # v57: v56 + map identification (mapid.py) with the per-map override sets of mapcfg.MAPCFG (main_v57.py; docs/build-v57-2026-11-29.md)
V58 = dict(V54, **{"rewatch.on": True, "rewatch.drop": 4, "rewatch.unmapped": True, "lau.snatch": (3, 20, 2)})  # v58: v56 without raid.ferry (ferry alone lost the core vs RUSHT on heimaey r187 and samso r125 where v54 wins)
V59 = dict(V58, **{"push.busy": (400, 900), "race.pit_explore": True})  # v59: v58 (rewatch + snatch) + v55 race switches
V60 = V59  # v60: v59 + map identification with per-map overrides (mapcfg.MAPCFG), main_v60.py
V65 = dict(V60, **{"cpu.hard_us": 6000})  # v65: v60 + a walk that gives way past 6 ms of the turn (docs/build-v65-cpu-2026-11-29.md), main_v65.py
V74 = dict(V65, **{"end.dump": True})  # v74: v65 + end.dump, the endgame harvester dump (docs/build-v74-endgame-harvesters-2026-11-30.md), main_v74.py
V75 = dict(V74, **{"tl.plan": (30, 120, 3, 10, 400)})  # v75: v74 (end.dump) + v69 tl.plan (anti-turretless finish)
V95 = dict(V75, **{"mines.raid": True})  # v95: v75 + mines.raid, the mine check on the walks without map memory (docs/build-v95-clankers-mines-2026-12-01.md), main_v95.py
V99 = dict(V75, **{"mines.react": (8, 10, 3, 1)})  # v99: v75 + mines.react, a mine on the next tile of an enemy builder within Chebyshev 8 of my core (docs/build-v99-reactive-mines-2026-12-01.md), main_v99.py
V99F = dict(V99, **{"unspike.radius": 8})  # v99f: v99 + the fast clear (unspike targets enemy spikes within Chebyshev 8 of my core, not 5), main_v99f.py
V76H = dict(V75, **{"lam.hold_all": True})  # tried, not in v76: the hold alone (tjorn A vs CUTT 6/6 -> 3/6)
V76S = dict(V75, **{"lam.size": (1, 64, 100, 40, 100)})  # tried, not in v75: the sizing on every map (hallands B mirror 6/6 -> 0/6; on tjorn only through MAPCFG, build v85)
HOLD_NORAID = ("raid_heal", "siege_heal", "finish", "strike", "throw_spawn", "throw_lau", "throw_spike", "ferry_lau",
               "snatch_lau", "ring_barrier", "cover_mine", "unspike", "sweep", "raid_spawn", "respawn")
V76N = dict(V75, **{"lam.hold_all": tuple(k for k in HOLD_NORAID if k != "respawn")})  # tried, not in v76: hold without raid spikes and respawns (CUTT 6/6 -> 5/6, clankers61 end Ti 2,725 -> 1,875)
V76R = dict(V75, **{"lam.hold_all": HOLD_NORAID})  # tried, not in v76: = V76N without lam.size (no class-1 R*, so no respawn hold): the same games
V76A = dict(V76S, **{"lam.hold_all": HOLD_NORAID})  # built, not run
V76B = dict(V76S, **{"lam.hold_all": tuple(k for k in HOLD_NORAID if k != "respawn")})  # built, not run
V69 = dict(V65, **{"tl.plan": (30, 120, 3, 10, 400)})  # v69: v65 + tl.plan, the anti-turretless plan (from r30 while no enemy sentinel / gunner is known: Voltium first to 400 ammo, the raider's finishing sentinels at ammo 120, up to 3; docs/build-v69-anticlankers-2026-11-30.md), main_v69.py
V54R = dict(V54, **{"rewatch.on": True, "rewatch.drop": 4, "rewatch.unmapped": True})  # v56 component check
V54S = dict(V54, **{"lau.snatch": (3, 20, 2)})  # v56 component check
V54F = dict(V54, **{"raid.ferry": 60})  # v56 component check
V49NF = dict(V49, **{"turret.face_multi": False, "turret.rotate_cover": False})  # diagnosis: v49 without the facing switches
V52 = dict(V50, **{"raid.ferry": 60, "lau.snatch": (3, 20, 2)})  # v52: v50 + raid.ferry (the raider named by r60 builds a launcher, is thrown toward the enemy core, the launcher self-destructs) + lau.snatch (a launcher beside an enemy builder near my core throws it onto my mine / across a wide pit / away) (docs/build-v52-2026-11-29.md)
V53 = dict(V50, **{"lam.rush_volt": True})  # v53: v50 + the answer's ammo (lam.rush_volt: under a threat with ammo + 2 V < 60 and no Voltium ore claimed, one Voltium ore first on the board, no adjacency wait, and its line keeps no R*) (docs/build-v53-2026-11-29.md)
V53S = dict(V53, **{"lam.rush_seen": 80})  # tried, not in v53: + lam.rush_seen (an enemy sentinel/gunner seen by r80 latches the threat R*): local vs rusht heimaey A core lost r888 / r339 (v50: none / r500)
CUTT = dict(V39, **{"raid.pick": "spawn", "raid.order": "core"})  # local test opponent only: v39 whose spawned raider walks to my core and spikes my entrance lines first (server cut shape r4-70, docs/build-v40-2026-11-29.md); never an upload
CLXT = dict(V65, **{"raid.pick": "spawn", "raid.order": "core", "strike.finish": False, "siege.keep": False, "strike.depart_volt": 100000, "volt.first": False})  # local test opponent only: the Clankers proxy (c_log_clxt.py: no sentinel / gunner ever built, CUTT's spawned raider spiking my lines nearest my core, no squad departure); never an upload
RUSHT = dict(V33X, **{"strike.depart_volt": 10, "strike.fire_volt": 25, "strike.fire_ti": 140, "strike.arrive_wait": 30})  # local test opponent only: v33x whose sentinel squad leaves and places early (a rusher); never an upload
# package 4 "코어 입구 지킴" (docs/selection-argument-13.md 3, 12.10, 13, 14; docs/build-pkg4-2026-11-27.md): K1 ring.cover "mine_any"
# (one cover tile at a time at Chebyshev 2 of my core beside a line delivering titanium, the nearest home builder lays my mine)
# + K2 line.relink "core" (the core names a conveyor lost beside an enemy spike for re-laying once the spike is gone and the
# line upstream stands), on the base of the live version at the build (12.10 0: v20 = BASE26; PKG3 is not live).
# PKG4_K1B26 = BASE26 + K1: the (ㄱ) arm on the v20 records (12.1, 12.10 0). PKG4_ON3 = PKG3 + K1 + K2 (the bundle on PKG3, if
# PKG3 is put in first: argument 13 9, 12.10 0). main_pkg4.py / main_pkg4on3.py (+ MARK) are the upload entries;
# c_log_pkg4*.py, c_log_base26.py (+ LOG) the local counting copies
PKG4_BASE = BASE26                                                                      # the bundle off
PKG4 = dict(PKG4_BASE, **{"ring.cover": "mine_any", "line.relink": "core"})              # K1 + K2
PKG4_NOK1 = dict(PKG4, **{"ring.cover": False})                                         # K1 off (K2 alone)
PKG4_NOK2 = dict(PKG4, **{"line.relink": False})                                        # K2 off (K1 alone)
PKG4_K1B26 = dict(BASE26, **{"ring.cover": "mine_any"})                                 # K1 on v20 (12.1 (ㄱ) arm)
PKG4_ON3 = dict(PKG3, **{"ring.cover": "mine_any", "line.relink": "core"})              # PKG3 + K1 + K2
ARMA = dict(CLAIM)
ARMC = dict(TIDEF2)
FIRSTONLY = {"claim.first": True}

REPORT = {"debug.report": True}
MARK = {"debug.mark": True}
LOG = {"debug.report": True, "debug.log": True}
DEFX = {"debug.defx": True}

# add-ons of earlier arguments, each off in the base (params.py 출처 lines say why each stayed out). The sets of the switches
# removed 2026-11-26 (salvo.first4, home.replace, chain.avoid + chain.duel_pay, turret.verify, salvo.reserve) and the diagnosis
# sets of the duel's old in_vision values (NODUEL2, DUEL_CLEAN_OFF) are gone with them
RECALL = {"gate.recall": True}
HOLD2 = {"ring.hold2": True}
CLOCK = {"gate.clock": True}
CORNERS = {"ring.corners": True}
RAID = {"raid.dry": True}
KEEP = {"raid.keep": True}
