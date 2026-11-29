# var.sh NAME DICT_EXPR [LOG]: scratch variant folder $S/up/NAME from $S/up/v44 with main.py = as_cfg(DICT_EXPR, MARK[, LOG]) (S = scratch with up/ from mkup.py --src bots/v15)
set -e
cd "$S"
rm -rf up/$1; cp -r up/v44 up/$1; rm -rf up/$1/__pycache__
X=MARK; [ -n "${3:-}" ] && X="MARK, LOG"
cat > up/$1/main.py <<PY
from botcore import make_player
from params import as_cfg
from entries import *  # noqa
_Base = make_player(as_cfg($2, $X))
class Player(_Base):
    pass
PY
