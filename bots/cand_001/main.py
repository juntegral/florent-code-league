from botcore import make_player
from config import merged

Player = make_player(merged({"late": {"mode": "retake"}}))
