from botcore import make_player
from config import merged

# development only: same behaviour as main.py plus event logging on stderr
Player = make_player(merged({"debug": {"report": True, "log": True}}))
