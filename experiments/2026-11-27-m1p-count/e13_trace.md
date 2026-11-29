$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/e13_trace.py > experiments/2026-11-27-m1p-count/e13_trace.md

seat A map hallands

DL ring lines on the ore (pkg2log copy, ring job/pause omitted):
  DL pkg2 ring start r18 b1@2 u728835754 13,5 k=6 tiles=14:4;12:5;14:5;12:6;13:6;14:6 r0=18
  DL pkg2 ring mine r51 b1@2 u728835754 13,5 at=14,4 n=1 early=1 h=0 ti=52 hc=46
  DL pkg2 ring head r51 b1@2 u728835754 13,5 kind=early
  DL task_drop pick_board_gone r168 b1@2 u728835754 13,5 st=task@90 h=0 conn=- placed=0 jobs=6 left=1 co=0 rp=1 sq=0 bd=1:7
  DL pkg2 ring end r168 b1@2 u728835754 13,5 why=task k=6 laid=1 early=1 used=1 paused=36 pauses=1 left=6 h=0 r0=18
  DL pkg2 ring start r305 b2@3 u83731444 13,5 k=5 tiles=13:4;14:4;12:5;14:5;14:6 r0=305
  DL pkg2 ring start r489 b3@280 u522573735 13,5 k=3 tiles=12:5;12:6;13:6 r0=489
  DL pkg2 ring end r528 b3@280 u522573735 13,5 why=done k=3 laid=0 early=0 used=0 paused=3 pauses=1 left=0 h=0 r0=489
  DL task_drop finish_blocked:plan_far r558 b3@280 u522573735 13,5 st=task@504 h=1 conn=0 placed=1 jobs=- left=- co=0 rp=1 sq=0 bd=2:3

building history [r_place, r_remove, kind, team(0=A,1=B), id]:
  (12, 4) empty [[176, 649, 'spike', 0, 607533823]]
  (13, 4) empty [[53, 57, 'conveyor', 0, 798359062], [97, 103, 'conveyor', 0, 303881492], [538, 641, 'conveyor', 0, 811526033], [652, None, 'spike', 1, 240921993]]
  (14, 4) empty [[51, 134, 'mine', 0, 700944375], [312, 657, 'conveyor', 0, 16467900]]
  (12, 5) empty [[500, 657, 'conveyor', 0, 775453404]]
  (13, 5) ore_titanium [[556, 657, 'harvester', 0, 539193571], [707, 745, 'harvester', 1, 759548447], [745, None, 'harvester', 1, 712810428]]
  (14, 5) empty [[316, 657, 'conveyor', 0, 285287135]]
  (12, 6) empty [[497, 624, 'conveyor', 0, 101029541], [708, 806, 'mine', 1, 522672934]]
  (13, 6) empty [[495, 624, 'conveyor', 0, 955123577], [710, None, 'conveyor', 1, 753531147]]
  (14, 6) empty [[320, 624, 'conveyor', 0, 270887163], [713, 811, 'mine', 1, 405956348]]

builds on the 9 tiles in [480, 560] (round, builder id, tile, builder team):
   495 797258617 (13, 6) 0
   497 797258617 (12, 6) 0
   500 797258617 (12, 5) 0
   538 522573735 (13, 4) 0
   556 522573735 (13, 5) 0

fires at the 9 tiles in [600, 660] (round, from, to):
   620 (13, 7) (12, 6)
   620 (13, 7) (13, 6)
   620 (13, 7) (14, 6)
   624 (13, 7) (12, 6)
   624 (13, 7) (13, 6)
   624 (13, 7) (14, 6)
   637 (12, 3) (12, 4)
   637 (12, 3) (13, 4)
   641 (12, 3) (12, 4)
   641 (12, 3) (13, 4)
   645 (12, 3) (12, 4)
   649 (12, 3) (12, 4)
   653 (13, 4) (14, 4)
   653 (13, 4) (12, 5)
   653 (13, 4) (13, 5)
   653 (13, 4) (14, 5)
   657 (13, 4) (14, 4)
   657 (13, 4) (12, 5)
   657 (13, 4) (13, 5)
   657 (13, 4) (14, 5)
