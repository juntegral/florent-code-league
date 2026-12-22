# 원격에 없던 가지 묶음 (2026-12-22)

12-04 막판 스프린트 때 에이전트들이 작업 폴더에서 만든 커밋 가운데 원격에 올라가지 않은 것이다. 컨테이너가 사라지면 없어지므로 파일 하나로 묶었다. 대부분은 고쳐서 본 가지에 합쳤거나 버린 시도로 보이지만, 하나씩 확인하지는 않았다(미확인).

푸는 법(이 레포 안에서):

```
git fetch docs/archive/unpushed-branches-2026-12-22.bundle 'refs/heads/*:refs/heads/old/*'
```

| 가지 | 새 커밋 | 마지막 커밋 |
|---|---|---|
| `dspeed` | 1 | v16 defense: a builder that waits for the side spike's titanium waits on the site's safe stand (DEF.prewalk) |
| `h11p` | 1 | v16 econ: H11' payback gate on new Ti ore lines (ECON.nopay, threshold G < C x 10 / hc) |
| `h12` | 2 | v16 s_safety H12: multi-step walk out only in an enemy spike's reach (not launcher / turret-line danger) |
| `health2-econ` | 1 | v16 econ: relink under enemy spike reach does not keep the spike price (reserve spike=True) |
| `integ3` | 1 | v16 def: enemy builder / site near our core keeps the spike price (batch15 H14); D-hop budget keeps the counter-sentinel reserve ( |
| `opt2` | 2 | v16 nav: expose_ctx keeps our walk field as soon as it is done, so a turn cut off in the enemy field does not walk ours again (mar |
| `standmine-r3` | 1 | v16 DEF.standmine: walking in = closer to the stand on both of the last two rounds (eprev_last2 kept by s_trap) |
| `worktree-agent-a0eac01324fc89627` | 1 | v16 raid: cut enemy lines like TF (build and walk on, raid all game, late raider) |
| `worktree-agent-a13b8f66635562597` | 1 | v16 prune: destroy own spikes idle 100 rounds (50 after their enemy spike died); no home holes while pulsing or from r600; raid mi |
| `worktree-agent-a212ce8c664c83af0` | 1 | v16 defense: first-line builder keeps its chain while a core-line turret has not hit the core; tf137 puppets |
| `worktree-agent-a21927462f2223b39` | 1 | v16 siege: pause siege work while our core is under fire (heal need >= 3); siege builders heal and defend home |
| `worktree-agent-a2af5d5ec0e0f47a9` | 6 | v16 builder: detour_len walks the unblocked field once a round and stops the blocked walk at the first tile beside v (same result; |
| `worktree-agent-a36467bf8fe6067ec` | 1 | v16: answer core-hitting sentinels instead of healing under them |
| `worktree-agent-a39668e747e7eb4e1` | 1 | v16 defense: heal our hurt harvester / line piece in an enemy spike's reach from a safe stand (heal_piece); fablepup: Fable Maximu |
| `worktree-agent-a3b980047bf321472` | 2 | experiments/2026-12-04-selfblock: own defence pieces on own conveyor tiles, before/after feeds_into |
| `worktree-agent-a40368d5080f27c60` | 1 | v16 econ: lines clear our idle spikes/barriers, check the whole route, refuse loops |
| `worktree-agent-a43b793fdf99ac585` | 1 | v16: seat frame for tie-breaks (seat A/B asymmetry) |
| `worktree-agent-a447a59611ba2caea` | 5 | experiments/2026-12-04-h1: 62-game v75 check of H1/H1+/H6 (35-27 -> 31-31, 0 TLE/ERR), spiker and money mark checks |
| `worktree-agent-a4633e38e8d9ad07f` | 2 | experiments: threshold audit of v16 defense / core / turret (defense_core.md) |
| `worktree-agent-a4da12a2a6b0e59c1` | 1 | v16 core: sentinel heal need only after a hit; spawn when the core is shot and no builder is home; tf136 puppets |
| `worktree-agent-a524f3ea32a7a8c5c` | 2 | v16 ledger: sentry_pays weighs the threat's life (side-spike answer) and the harvesters the same Ti buys on free own-half ore; lat |
| `worktree-agent-a5771a7e9ee6d5d9b` | 1 | v16 raid: the raider goes back to and heals a raid spike an enemy spike contests (Clankers counter-spiked 84 of 97, rebuilt the cu |
| `worktree-agent-a57d92eb0c0cef02d` | 1 | v16 def: the zero-income hold lifts while the stock shows a delivery (raider held a harvester's price all game vs TF A) |
| `worktree-agent-a5b36dccf2470656c` | 1 | v16 defense: a builder that would only wait (no Ti for the side spike, no chain it can lay) walks up to 3 steps to heal a harveste |
| `worktree-agent-a603cec5966a984d1` | 1 | v16 econ: share ore hints in the free claim-word bits; a builder with no ore to pick walks to a teammate's hinted cell (r>=60) |
| `worktree-agent-a6163132e615c4d11` | 1 | v16 defense: sentinel on our core: gunner counter (gunner price, idle ammo; first vs a healed sentinel), inlet tiles allowed as la |
| `worktree-agent-a62cfa352c5be3d71` | 1 | v16 defense: faster side spike vs enemy spike on our harvester (near_done 2-round bound, build from current tile, siege member ans |
| `worktree-agent-a67abc5390b122838` | 1 | v16 econ: chain conveyors and linked-ore harvesters no longer wait for the spike share; relinks weighed against new ore |
| `worktree-agent-a696ec854e9c2d54b` | 5 | H2/H4 local check: scripts, logs, results (29 paired games 14-15 vs HEAD 14-15, 0 TLE/ERR) |
| `worktree-agent-a6c7e6f05639e81fb` | 2 | v16 core: heal a damaged core back while nothing shoots it (heal need 1, a builder within 8 only); server v139/v140 TF lofoten A k |
| `worktree-agent-a7196e1be2a43e4dd` | 18 | ideas batch16: Ti spend by category v153 and I9 (no general overspend; r101-300 home launchers excess in losses; H14 leaks via spa |
| `worktree-agent-a7803d1c3c12fcd85` | 1 | v16 siege: even builders siege only while they have siege work; SIEGE can be left |
| `worktree-agent-a791062e365afb2e9` | 1 | v16 econ: relink cut harvesters without a seen gap; find gaps from stalled stacks |
| `worktree-agent-a8fee07d61842a5b9` | 1 | v16: enemy launcher reach as danger, throw ban, home pocket stay, young-death spawn hold, idle recall |
| `worktree-agent-a91e8fe627a0a6a61` | 4 | experiments/2026-12-04-sentdef: enemy sentinels on our core (server), DEF.sentsite / DEF.sentspike local check, site_now reverted |
| `worktree-agent-aa628c047d8218586` | 1 | v16: income ledger (ledger.py) and sentry builders (sentry.py): a builder whose ledger says the harvesters an enemy builder or spi |
| `worktree-agent-aa68e87ceccea4954` | 1 | v16 defense: a core sealed by enemy barriers (no inlet a line can reach) is opened first |
| `worktree-agent-ab28793112453b89a` | 1 | v16 econ: with no income a cut line is relinked round the spikes before answering them; no false ECON.linked; no harvester rebuild |
| `worktree-agent-ab55f97e30f55e4a4` | 2 | thresholds audit: econ / raid / builder / hop / nav table (a 20, b 23, b/c 4, c 59) |
| `worktree-agent-aba2d013b3f08d4b7` | 12 | experiments/2026-12-04-perf: profile tools, CPU before/after, H3 checks, partial 62-sets (a06c902 vs HEAD 12-13 both, 0 flips in 2 |
| `worktree-agent-abdbd26bd1b930ae5` | 2 | v16 econ/builder: with no income, an unanswered enemy spike on our pieces (spike_need) keeps its price from the chain (unless a ch |
| `worktree-agent-ac930487b10e853cf` | 1 | v16 defense: a side-spike tile inside the enemy spike's reach is no walk cut (lofoten v75: home-ore spike (6,6) answered at r59, w |
| `worktree-agent-ad3da3176816c4e7a` | 2 | experiments/2026-12-04-unbox: boxed-in counts (105 server games, local 62 base/cand), mark check, stub cases, results |
| `worktree-agent-ad82ed44bccb7c01b` | 4 | experiments 2026-12-04-raidroute: DEF.mob server scenes, RAID.reroute local check (93 fires, 73 right, 2 wrong; 32-30 v75, 0 TLE) |
| `worktree-agent-adc466108a805f46b` | 2 | v16 defense: a healer of the shot core crosses an enemy spike's reach to a safe ring tile (server v137 Merch dovre A r332-386: rin |
| `worktree-agent-ade9b06baae36bd5f` | 1 | v16 econ: lay a new ore's chain out from the core before its harvester |
| `worktree-agent-ae265b6ff4e616e2b` | 4 | experiments: raider barriers 1 and 3 - mark checks, box count, local set vs v75 (48 of 62, disk full) |
| `worktree-agent-ae29c76f42f7dedec` | 2 | v16 sentry: all sentry behaviour in sentry.py behind s_sentry / want_sentry / sentry_check / core_post; triggers as small function |
| `worktree-agent-aeaaa9ee8c1cca384` | 1 | v16 spikes: answer enemy spikes holding our lost pieces, no step into spike reach on fallback walks, side spikes on corridor tiles |
| `worktree-agent-af0e3b72f292c4ed4` | 1 | v16 core/defense: before r900 on a reachable map, pulses and home mines leave the price of a sentinel answer (counter-sentinel + s |
| `worktree-agent-af1f2c73393cdf4cd` | 1 | v16 spikes: answer an enemy spike holding our lost pieces even while not earning; no line rebuild under an enemy spike that cannot |
| `worktree-agent-af951ead7f669c390` | 1 | v16 econ: relink_first and instant orphans only for a line that fed the core; no duel left for a relink; harvester rebuild waits o |
| `worktree-agent-afee24698f53bdc8d` | 2 | H9 results: local 62 set 35-27 both (0 TLE, 0 ERR); inlet-spike answer within 30r in losses 11->13 of 38; 27/28 DEF.inletspike mar |
