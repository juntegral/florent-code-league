"""Put the base games still needed to pair the arm's acted games (summ105.py --miss) at the front of the jobs file.
  python3 -I addbase105.py RES.jsonl JOBS.txt ARM"""
import subprocess
import sys

res, jf, arm = sys.argv[1:4]
here = __file__.rsplit("/", 1)[0]
out = subprocess.run([sys.executable, "-I", here + "/summ105.py", res, arm, "--miss"], capture_output=True, text=True).stdout
miss = [l for l in out.splitlines() if l.startswith("v75 ")]
L = open(jf).read().splitlines()
have = set(L)
add = [m for m in miss if m not in have]
i = 0
while i < len(L) and L[i].startswith("#"):
    i += 1
L[i:i] = add
open(jf, "w").write("\n".join(L) + "\n")
print("added", add)
