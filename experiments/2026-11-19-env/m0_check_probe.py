"""M0: the probe bot wraps an unchanged copy of the starter bot.
Run: python3 experiments/2026-11-19-env/m0_check_probe.py
"""
import hashlib
import os
import sys

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
a = open(os.path.join(root, "bots/starter/main.py"), "rb").read()
b = open(os.path.join(root, "bots/_probe/starter_copy.py"), "rb").read()
print("sha256 bots/starter/main.py        ", hashlib.sha256(a).hexdigest())
print("sha256 bots/_probe/starter_copy.py ", hashlib.sha256(b).hexdigest())
print("identical:", a == b)
if a != b:
    print("EXIT 1")
    sys.exit(1)
