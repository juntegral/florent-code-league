$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-count/reconn13b.py > experiments/2026-11-27-arg13-count/reconn13b.md

cases (cutting spike died while the cut harvester stood): 54
removed path tiles: 181 | per case median 3.0
state of removed tiles the round after the spike died: {'enemy_barrier': 11, 'empty': 160, 'ours_spike': 8, 'enemy_spike': 2}
  another enemy spike on its 8 neighbours then: 6 | tile in our core's vision: 176
cases where every removed tile was empty and free of enemy spikes: 37 | all those tiles in core vision: 36
  of them: our builder within Chebyshev 2 in [sd, sd+20]: 37 | we rebuilt >= 1 removed tile in (sd, sd+40]: 10 | reconnected after sd: 6
  free cases: moves of our nearest builder to a build stand at sd+1, median (Q1-Q3): 1 [0.0, 1.0, 2.0]
  free cases: the harvester stood after the spike died, median rounds: 92
  free cases whose cutting spike pre2 would have blocked (so K2 would not fire there under K1): 17
  free cases left under pre2: 20, in 16 games (pkg2 9, v20holdn 7), opponents ['Cookie SE', 'EMPEROR Tung', 'Erebus', 'Pantheon', 'Torsko']
  free cases (all): in 26 games (pkg2 14, v20holdn 12)
  EMPEROR Tung  free cases 11, builder near 11, rebuilt 5, reconnected 1
  Pantheon      free cases 3, builder near 3, rebuilt 0, reconnected 1
  Torsko        free cases 8, builder near 8, rebuilt 0, reconnected 1
  Cookie SE     free cases 6, builder near 6, rebuilt 3, reconnected 2
  Erebus        free cases 9, builder near 9, rebuilt 2, reconnected 1
