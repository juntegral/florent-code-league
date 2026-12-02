"""Turn a classify.py output into a section of experiments/2026-12-02-v16/loss_log.md.
  python3 -I experiments/2026-12-02-v16/losslog.py CLASS_TXT TITLE >> experiments/2026-12-02-v16/loss_log.md"""
import sys

M = {"no-ammo": "규칙이 안 켜짐: 탄약 < 30이라 반격 센티넬을 못 냄",
     "no-ti": "규칙이 안 켜짐: 탄약은 있으나 Ti가 센티넬 값 아래",
     "late": "늦게 켜짐: 반격이 16라운드 넘어 나감",
     "fired": "켜졌으나 모자람: 15라운드 안에 반격, 적이 코어 선 위에 센티넬을 더 놓음(소모전)",
     "econ": "규칙 없음: 닿지 않는 지도에서 모은 Ti로 짐(경제)"}
lines = [ln.rstrip("\n") for ln in open(sys.argv[1]) if ln.strip()]
body = [ln for ln in lines if not ln.startswith(("CLASSES", "FIRST"))]
out = ["## %s (진 판 %d)" % (sys.argv[2], len(body)), "", "| 판 | 분류 | 내용 |", "|---|---|---|"]
for ln in body:
    p = ln.split(None, 2)
    out.append("| %s | %s | %s |" % (p[0], M.get(p[1], p[1]), p[2] if len(p) > 2 else ""))
out.append("")
out += ["합: " + ln[8:] for ln in lines if ln.startswith("CLASSES")]
out += [ln for ln in lines if ln.startswith("FIRST")]
out.append("")
print("\n".join(out))
