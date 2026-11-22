#!/usr/bin/env python3
"""ops/selfcheck.py - mechanical self-check of the operation (ops/AUDIT.md). No language model, a few seconds.

Usage:  python3 -I ops/selfcheck.py [--no-platform]      exit 0 = no anomaly, 1 = anomalies (printed one per line)

Checks (each prints OK or ANOMALY with the evidence):
  queue      ops/losses_pending.jsonl is drained by ops/process_losses.py (backlog size and age)
  gaps       ops/gaps.jsonl and ops/loss_tags.jsonl were updated since the last loss was queued
  git        both repos have no uncommitted or untracked paths, and nothing unpushed
  active     the platform's active submission equals ops/state.json "expected_active" (set when the operator activates)
  epoch      rules/epoch.py reports no change of fcode or the rulebook
  protect    loop/protect.py check has no violation
  loop       loop/STATUS.md is not halted
  channel    the newest R entry of judgment-node-tree RESEARCH-CHANNEL.md is acknowledged by a later main-session entry
  ladder     every ladder series we lost since our active version went up has a line in ops/loss_tags.jsonl
  confirm    every decision line marked "확인 대기" in docs/decisions.md has a matching "확인 끝" line
  deep       no item of ops/deep_queue.jsonl (ops/deep_queue.py) has been open for more than DEEP_AGE_H hours
Standard library only."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("OPS_ROOT") or os.path.dirname(HERE)
JNT = os.environ.get("JNT_ROOT") or os.path.join(os.path.dirname(ROOT), "judgment-node-tree")
QUEUE_MAX = 40            # design value: more pending losses than this is a backlog
QUEUE_AGE_H = 2.0         # design value: a pending loss older than this (hours) is a backlog
DEEP_AGE_H = 6.0          # design value: a deep-reading item open longer than this (hours) is late (task spec 2026-11-20)


def p(*a):
    return os.path.join(ROOT, *a)


def read_jsonl(path):
    out = []
    if os.path.isfile(path):
        for line in open(path):
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def mtime(path):
    return os.path.getmtime(path) if os.path.exists(path) else 0.0


def sh(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    return r.returncode, (r.stdout + r.stderr).rstrip()


def parse_t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def check_queue():
    rows = read_jsonl(p("ops", "losses_pending.jsonl"))
    done = {(r.get("match_id"), r.get("game")) for r in read_jsonl(p("ops", "loss_tags.jsonl"))}
    open_rows = [r for r in rows if (r.get("match_id"), r.get("game")) not in done]
    if not open_rows:
        return []
    ages = []
    for r in open_rows:
        t = r.get("completed_at") or r.get("queued_at")
        if t:
            try:
                ages.append((datetime.now(timezone.utc) - parse_t(t)).total_seconds() / 3600.0)
            except ValueError:
                pass
    oldest = max(ages) if ages else None
    if len(open_rows) > QUEUE_MAX or (oldest is not None and oldest > QUEUE_AGE_H):
        return ["queue: %d lost games not tagged (oldest %.1f h); run python3 -I ops/process_losses.py" % (
            len(open_rows), oldest if oldest is not None else -1)]
    return []


def check_gaps():
    q, tags, gaps = mtime(p("ops", "losses_pending.jsonl")), mtime(p("ops", "loss_tags.jsonl")), mtime(p("ops", "gaps.jsonl"))
    if q and q > max(tags, gaps) + 2 * 3600:
        return ["gaps: losses were queued %.1f h after the last tag or gap update" % ((q - max(tags, gaps)) / 3600.0)]
    return []


def check_git():
    out = []
    for repo in (ROOT, JNT):
        if not os.path.isdir(os.path.join(repo, ".git")):
            continue
        rc, s = sh(["git", "status", "--porcelain"], repo)
        if s:
            out.append("git: %s has %d uncommitted or untracked path(s), e.g. %s" % (
                os.path.basename(repo), len(s.splitlines()), s.splitlines()[0][3:]))
        rc, remote = sh(["git", "ls-remote", "origin", "refs/heads/main"], repo)
        rc2, head = sh(["git", "rev-parse", "HEAD"], repo)
        if rc != 0 or not remote:
            out.append("git: %s: cannot read origin main (%s)" % (os.path.basename(repo), remote[:80]))
        elif remote.split()[0] != head.strip():
            rc3, _ = sh(["git", "merge-base", "--is-ancestor", "HEAD", remote.split()[0]], repo)
            if rc3 != 0:
                out.append("git: %s: HEAD %s is not on origin main %s (unpushed commits)" % (os.path.basename(repo), head.strip()[:7], remote.split()[0][:7]))
    return out


def check_active(platform):
    if not platform:
        return ["SKIP"]
    want = (json.load(open(p("ops", "state.json"))) if os.path.isfile(p("ops", "state.json")) else {}).get("expected_active")
    rc, s = sh([p(".venv", "bin", "fcode"), "submission", "list", "--json"], ROOT)
    if rc != 0:
        return ["active: cannot read the submission list (%s)" % s[:120]]
    act = [x.get("version") for x in json.loads(s) if x.get("isActive")]
    if want is None:
        return ["active: ops/state.json has no expected_active (platform active is %s)" % act]
    if act != [want]:
        return ["active: platform active %s but expected_active is %s" % (act, want)]
    return []


def check_epoch():
    rc, s = sh([sys.executable, "-I", p("rules", "epoch.py")], ROOT)
    return [] if "unchanged" in s else ["epoch: %s" % s.splitlines()[-1] if s else "epoch: no output"]


def check_protect():
    rc, s = sh([sys.executable, "-I", p("loop", "protect.py"), "check"], ROOT)
    return [] if rc == 0 else ["protect: %s" % s.splitlines()[-1]]


def check_loop():
    s = open(p("loop", "STATUS.md")).read() if os.path.isfile(p("loop", "STATUS.md")) else ""
    m = re.search(r"멈춤:\s*(.+)", s)
    return [] if (m and m.group(1).strip().startswith("없음")) else ["loop: STATUS.md says halted: %s" % (m.group(1) if m else "?")]


def check_channel():
    path = os.path.join(JNT, "RESEARCH-CHANNEL.md")
    if not os.path.isfile(path):
        return []
    s = open(path).read()
    rs = [m.start() for m in re.finditer(r"^### R-\d+", s, re.M)]
    acks = [m.start() for m in re.finditer(r"^### M-\d+(?:·M-\d+)* 받음|^### M-\d+(?:·M-\d+)* .*\(메인 세션", s, re.M)]  # one heading may acknowledge several M items ("M-006·M-009 받음")
    if rs and (not acks or max(acks) < max(rs)):
        last = re.findall(r"^### (R-\d+)", s, re.M)[-1]
        return ["channel: %s has no later main-session acknowledgement" % last]
    return check_heartbeat(s)


HEARTBEAT_HOURS = 1.5  # the research prompt asks for a heartbeat at least every 30 minutes (judgment-node-tree RESEARCH-SESSION-PROMPT.md)


def check_heartbeat(channel_text, now=None):
    """Open or in-progress M items and a research heartbeat older than HEARTBEAT_HOURS (or missing) -> anomaly."""
    blocks = re.split(r"^### ", channel_text, flags=re.M)
    open_m = [b.split("\n", 1)[0].split(" ")[0] for b in blocks
              if re.match(r"M-\d+ ", b) and re.search(r"^상태:\s*(열림|진행 중)", b, re.M)]
    if not open_m:
        return []
    path = os.path.join(JNT, "research", "SESSION-STATUS.md")
    s = open(path).read() if os.path.isfile(path) else ""
    m = re.search(r"살아 있음:\s*(\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?Z)", s)
    if not m:
        return ["channel: %d open M item(s) (%s) and no research heartbeat in research/SESSION-STATUS.md" % (len(open_m), ", ".join(open_m))]
    age = ((now or datetime.now(timezone.utc)) - parse_t(m.group(1))).total_seconds() / 3600.0
    if age > HEARTBEAT_HOURS:
        return ["channel: research heartbeat is %.1f h old with %d open M item(s) (%s)" % (age, len(open_m), ", ".join(open_m))]
    return []


def check_ladder():
    st = json.load(open(p("ops", "state.json"))) if os.path.isfile(p("ops", "state.json")) else {}
    since = st.get("expected_active_since")
    tagged = {r.get("match_id") for r in read_jsonl(p("ops", "loss_tags.jsonl"))}
    miss = [r for r in read_jsonl(p("ops", "results.jsonl"))
            if r.get("kind") == "ladder" and not r.get("won") and (since is None or r.get("completed_at", "") >= since)
            and r.get("match_id") not in tagged]
    return ["ladder: %d lost ladder series without loss tags, e.g. %s vs %s" % (
        len(miss), miss[0]["match_id"][:8], miss[0]["opponent"]["team_name"])] if miss else []


def check_server_cpu():
    """Our time-outs on the server, from the decoded feature files of games played by our active version."""
    st = json.load(open(p("ops", "state.json"))) if os.path.isfile(p("ops", "state.json")) else {}
    since = st.get("expected_active_since", "")
    bad, n = [], 0
    import glob
    for f in glob.glob(p("ops", "features", "*.json")):
        try:
            d = json.load(open(f))
        except ValueError:
            continue
        if d.get("completed_at", "") < since:
            continue
        for side, t in (d.get("teams") or {}).items():
            if (t.get("team_name") or "") == "meowsaurus":
                n += 1
                tle = ((d.get("features") or {}).get(side) or {}).get("tle_turns") or 0
                if tle:
                    bad.append(os.path.basename(f))
    return ["server_cpu: %d of %d decoded games of our active version had time-outs, e.g. %s" % (len(bad), n, bad[0])] if bad else []


def check_scored():
    """Sealed-map ladder games are never dissected; alarm only when our ACTIVE version loses clearly more often on them than
    on the other maps (audit 2026-11-20 finding 14; recalibrated 2026-11-20 09:00: an absolute 1/3 threshold fired on the
    ordinary loss rate against a stronger band)."""
    st = json.load(open(p("ops", "state.json"))) if os.path.isfile(p("ops", "state.json")) else {}
    ver = st.get("expected_active")
    s, o = [0, 0], [0, 0]
    for r in read_jsonl(p("ops", "results.jsonl")):
        if r.get("kind") != "ladder" or r.get("our_version") != ver:
            continue
        for g in r.get("games", []):
            t = s if g.get("scored_map") else o
            t[0] += 0 if g.get("we_won") else 1
            t[1] += 1
    if s[1] < 10 or o[1] < 10:
        return []
    ls, lo = s[0] / float(s[1]), o[0] / float(o[1])
    if ls - lo > 0.15:
        return ["scored_maps: version %s loses %.0f%% on the sealed maps (%d/%d) against %.0f%% elsewhere (%d/%d)" % (
            ver, 100 * ls, s[0], s[1], 100 * lo, o[0], o[1])]
    return []


def check_deep(now=None):
    now = now or datetime.now(timezone.utc)
    late = []
    for r in read_jsonl(p("ops", "deep_queue.jsonl")):
        if r.get("status") != "open" or not r.get("created"):
            continue
        try:
            age = (now - parse_t(r["created"])).total_seconds() / 3600.0
        except ValueError:
            continue
        if age > DEEP_AGE_H:
            late.append((age, r))
    if not late:
        return []
    age, r = max(late, key=lambda x: x[0])
    return ["deep: %d deep-reading item(s) open more than %.0f h (oldest %.1f h: %s game %s); read and close with "
            "python3 -I ops/deep_queue.py close" % (len(late), DEEP_AGE_H, age, (r.get("match_id") or "?")[:8], r.get("game"))]


def check_confirm():
    s = open(p("docs", "decisions.md")).read() if os.path.isfile(p("docs", "decisions.md")) else ""
    waits = re.findall(r"확인 대기\s*\[([^\]]+)\]", s)
    ends = set(re.findall(r"확인 끝\s*\[([^\]]+)\]", s))
    return ["confirm: pending confirmation [%s] has no '확인 끝 [%s]' line" % (w, w) for w in waits if w not in ends]


def check_research():
    """research/issue-* branch heads the main session has not reviewed (judgment-node-tree tools/research_pr_check.py
    keeps research/REVIEWED.jsonl). Replaces the v2 channel check (RESEARCH-SESSION-PROMPT.md v4, 2026-11-22)."""
    out = subprocess.run(["git", "-C", JNT, "ls-remote", "origin", "refs/heads/research/issue-*"],
                         capture_output=True, text=True, timeout=60).stdout
    log = os.path.join(JNT, "research", "REVIEWED.jsonl")
    seen = set()
    if os.path.isfile(log):
        seen = {(json.loads(x)["branch"], json.loads(x)["sha"]) for x in open(log) if x.strip()}
    new = []
    for line in out.splitlines():
        sha, ref = line.split("\t")
        br = ref[len("refs/heads/"):]
        if (br, sha) not in seen:
            new.append(br)
    return ["research: %d branch head(s) not reviewed (%s); run judgment-node-tree tools/research_pr_check.py" % (
        len(new), ", ".join(new))] if new else []


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-platform", action="store_true")
    a = ap.parse_args()
    checks = [("queue", check_queue), ("gaps", check_gaps), ("git", check_git), ("active", lambda: check_active(not a.no_platform)),
              ("epoch", check_epoch), ("protect", check_protect), ("loop", check_loop), ("research", check_research),
              ("ladder", check_ladder), ("confirm", check_confirm), ("server_cpu", check_server_cpu), ("scored", check_scored), ("deep", check_deep)]
    bad = []
    for name, fn in checks:
        try:
            r = fn()
        except Exception as e:  # noqa: BLE001  (one broken check must not hide the others)
            r = ["%s: check failed: %s" % (name, e)]
        if r == ["SKIP"]:
            print("SKIP    %s" % name)
            continue
        print(("ANOMALY " + "\nANOMALY ".join(r)) if r else "OK      %s" % name)
        bad += r
    print("selfcheck: %d anomal%s at %s" % (len(bad), "y" if len(bad) == 1 else "ies", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
