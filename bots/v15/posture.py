"""Named posture bundles of v14 (docs/selection-argument-7.md 5.1, 5.6, 11 item 3 as amended in 13.2 O3, O11 and 13.3).
Each bundle is a flat params set ({"<section>.<key>": value}, params.py) that the entry files lay on the base with
params.as_cfg(); the base itself is v13 SHIP3 (the params defaults). The card
conditions each bundle leans on and where it breaks are the argument's (section 4, 13.2); the cards are stage-1 cards, so
every line below is a hypothesis, not a finding.

SHIP3   the base (no override): v13's upload entry (v12 SHIP2 + line.duel3).

CLAIM   claim.first + claim.contest (arm A, argument 7 section 4.5 as amended in 13.3).
        Leans on: the rule count of P12 (a harvester standing on an ore costs no titanium and no extra action when it goes
        before its chain, R-HAR-03; it turns the enemy's one-action block of a free ore, R-BLD-01, into a fight for the
        tile, I8 H1/H4) and, for the contested ore, I8 H3 (the window before the ore is shut).
        Breaks where: the ore loss it aims at is a result of a cut, not its cause (argument 7 R1); an enemy conveyor next
        to the ore takes the harvester's stacks (R-HAR-04: kept "out" there); a lone harvester stands in reach of a
        forward spike before any line answer can see it (13.2 O12 item 3); walls make the Manhattan timing of the
        contested ore too short for the enemy (6.1: hence one contested ore, the nearest).

TIDEF   (5.6, withdrawn by 13.2 O11: four parts changed at once with the salvo machine untouched, so its result reopens no
        part.) Kept only as this note; no entry runs it.

TIDEF2  the titanium-first posture rebuilt after 13.2 O11 (arm C), the main dissect arm of 13.3:
        - every map: volt.first off (titanium ores sort before Voltium; the Voltium ores the core allows stay on the
          board, core_unit.key), builder numbers unchanged (13.2 O10: worker count waits for diagnosis D1);
        - near maps (posture.split, fixed at round 0, core_unit.posture_class): + claim.first + claim.contest. Defence by
          spikes and heals with gunners only once ammo exists is the existing defend.py gate (anti_turret "gunner" builds a
          gunner only at ammo >= ammo_reserve 24 and a spike otherwise, defend.py "use_gunner"; heal on): no new switch, the
          later Voltium line moves the same gate;
        - far maps: titanium first only (no claim.*);
        - gate.ahead, its own key: the salvo leaves PREP only while my titanium inflow is ahead of the enemy harvesters my
          units know (I7 H6 "strike only when the economy is ahead", map G4/G6; 13.2 O11).
        Leans on: G3 (d) (defence off the second resource), I7 H4 mirror (the later Voltium line delays the salvo clock),
        I7 H6, G6 (a posture fixed at game head because the line order cannot be undone). Breaks where: the near maps' early
        salvo wins against the band (argument 7 P10; 13.2 O2 says the top eight leave almost none of them); a map whose
        class the round-0 rule reads wrongly (walls, launchers: posture_class uses neither)."""

SHIP3 = {}
CLAIM = {"claim.first": True, "claim.contest": True}
TIDEF2 = {"volt.first": False, "claim.first": True, "claim.contest": True, "posture.split": True, "gate.ahead": True}
