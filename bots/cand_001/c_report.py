from botcore import make_player
from config import merged

# same behaviour as main.py, with the per-unit CPU/error summary lines on stderr
Player = make_player(merged({"debug": {"report": True}}))
