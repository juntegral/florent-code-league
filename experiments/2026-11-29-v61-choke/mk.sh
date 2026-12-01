#!/bin/sh
# mk.sh NAME 'PYDICT' : an upload-shaped copy of up/v60log whose main.py plays V60+MARK+LOG with MAPCFG = PYDICT
S=/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/b61
rm -rf $S/up/$1; cp -r $S/up/v60log $S/up/$1
cat > $S/up/$1/main.py <<PY
from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa
_Base = make_map_player(make_player, as_cfg, (V60, MARK, LOG), $2)
class Player(_Base):
    pass
PY
