"""exp-b analysis: JSONL rows from expb_run.py -> markdown tables (stdout).

Usage: python3 -I expb_analyze.py ROWS.jsonl [--win full|w500|w200] [--boot 1000]
All numbers are from our side (us = the row's 'us' bot). CI = 95%: means by 1.96 x SE; pooled ratios (lost / hit) and the
regression shares by bootstrap over games (seeded). The regression is a descriptive decomposition, not a causal mediation:
presence is itself an outcome of both teams' play (P2 4.2 caveat)."""
import argparse
import json
import random
from collections import defaultdict

import numpy as np

OPPS = ["v75", "rusht", "cutt", "spiker", "sentry"]
LEVELS = ["L0", "L1", "L2", "L3"]


def load(path):
    rows = []
    with open(path) as f:
        for ln in f:
            r = json.loads(ln)
            if "fail" in r or r.get("us_m") is None:
                continue
            rows.append(r)
    return rows


def g(r, side, k, win):
    m = r["us_m" if side == "us" else "opp_m"]
    return m[k if win == "full" else "%s_%s" % (k, win)]


def mci(xs):
    a = np.asarray(xs, float)
    if len(a) == 0:
        return float("nan"), float("nan")
    se = a.std(ddof=1) / np.sqrt(len(a)) if len(a) > 1 else float("nan")
    return a.mean(), 1.96 * se


def fmt(m, h, d=0):
    if m != m:
        return "-"
    return ("%.*f ± %.*f" % (d, m, d, h)) if h == h else "%.*f" % (d, m)


def ratio_ci(lost, hit, boot, rng):
    lost, hit = np.asarray(lost, float), np.asarray(hit, float)
    if hit.sum() == 0:
        return float("nan"), float("nan"), float("nan")
    r0 = lost.sum() / hit.sum()
    n = len(lost)
    bs = []
    for _ in range(boot):
        ix = rng.integers(0, n, n)
        h = hit[ix].sum()
        if h > 0:
            bs.append(lost[ix].sum() / h)
    return r0, np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def summary(rows, win, boot, rng):
    """One row of numbers for a set of games."""
    out = {"n": len(rows)}
    wins = [r["winner_us"] for r in rows if r["winner_us"] is not None]
    out["win"] = mci(wins)
    out["turns"] = mci([r["turns"] for r in rows])
    for k in ("away_wr", "opp_home_wr", "harv_hit", "harv_lost", "line_hit", "line_lost"):
        out[k] = mci([g(r, "us", k, win) for r in rows])
    out["pieces_lost"] = mci([g(r, "us", "harv_lost", win) + g(r, "us", "line_lost", win) for r in rows])
    out["pieces_hit"] = mci([g(r, "us", "harv_hit", win) + g(r, "us", "line_hit", win) for r in rows])
    out["hr"] = ratio_ci([g(r, "us", "harv_lost", win) for r in rows], [g(r, "us", "harv_hit", win) for r in rows], boot, rng)
    out["lr"] = ratio_ci([g(r, "us", "line_lost", win) for r in rows], [g(r, "us", "line_hit", win) for r in rows], boot, rng)
    out["pr"] = ratio_ci([g(r, "us", "harv_lost", win) + g(r, "us", "line_lost", win) for r in rows],
                         [g(r, "us", "harv_hit", win) + g(r, "us", "line_hit", win) for r in rows], boot, rng)
    # pieces hit per 1,000 enemy builder-rounds on our half (exposure-adjusted hit rate)
    out["hit_per_k"] = ratio_ci([1000 * (g(r, "us", "harv_hit", win) + g(r, "us", "line_hit", win)) for r in rows],
                                [g(r, "us", "opp_home_wr", win) for r in rows], boot, rng)
    out["tle"] = mci([r["us_m"]["tle"] for r in rows])
    out["err"] = sum(1 for r in rows if r.get("err"))
    return out


HDR = ("| 우리 | 상대 | 판 | 승률 % | 길이 | 우리 원정 (라) | 상대 체류 (가) | 맞은 하베 | 잃은 하베 | 맞은 줄 | 잃은 줄 | "
       "잃음/맞음 하베 (다) | 잃음/맞음 줄 | 잃음/맞음 전체 | 맞음/체류 1천 | TLE/판 |")


def line(us, opp, s):
    def rr(t, d=2):
        return "-" if t[0] != t[0] else "%.*f [%.*f, %.*f]" % (d, t[0], d, t[1], d, t[2])
    w = s["win"]
    return "| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        us, opp, s["n"], fmt(100 * w[0], 100 * w[1]), fmt(*s["turns"]), fmt(*s["away_wr"]), fmt(*s["opp_home_wr"]),
        fmt(*s["harv_hit"], d=1), fmt(*s["harv_lost"], d=1), fmt(*s["line_hit"], d=1), fmt(*s["line_lost"], d=1),
        rr(s["hr"]), rr(s["lr"]), rr(s["pr"]), rr(s["hit_per_k"], 1), fmt(*s["tle"], d=1))


def table(rows, pairs, win, boot, rng, title):
    by = defaultdict(list)
    for r in rows:
        by[(r["us"], r["opp"])].append(r)
    print("\n### %s (창: %s)\n" % (title, win))
    print(HDR)
    print("|" + "---|" * 16)
    for us, opp in pairs:
        if (us, opp) in by:
            print(line(us, opp, summary(by[(us, opp)], win, boot, rng)))


def ols(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return beta


def design(rows, win, with_presence, levels, opps, lv_key="us"):
    X, y = [], []
    for r in rows:
        x = [1.0]
        x += [1.0 if r[lv_key] == L else 0.0 for L in levels[1:]]
        x += [1.0 if r["opp" if lv_key == "us" else "us"] == o else 0.0 for o in opps[1:]]
        if with_presence:
            x.append(g(r, "us", "opp_home_wr", win) / 1000.0)
        X.append(x)
        y.append(g(r, "us", "harv_lost", win) + g(r, "us", "line_lost", win))
    return np.asarray(X), np.asarray(y, float)


def regress(rows, win, boot, seed):
    """pieces lost ~ level dummies + opponent FE [+ presence]; share of the L3-L0 (and L2-L0) gap that presence carries."""
    rows = [r for r in rows if r["us"] in LEVELS and r["opp"] in OPPS]
    rs = random.Random(seed)

    def fit(rr):
        Xa, y = design(rr, win, False, LEVELS, OPPS)
        Xb, _ = design(rr, win, True, LEVELS, OPPS)
        a = ols(Xa, y)
        b = ols(Xb, y)
        return a, b

    a, b = fit(rows)
    bs = []
    for _ in range(boot):
        rr = [rows[rs.randrange(len(rows))] for _ in rows]
        bs.append(fit(rr))
    print("\n### 회귀: 잃은 조각(하베+줄) ~ 공격 수준 + 상대 고정효과 [+ 상대 체류/1천] (창: %s, 판 %d)\n" % (win, len(rows)))
    print("| 계수 | 체류 없이 | 체류 넣고 | 체류가 설명하는 몫 |")
    print("|---|---|---|---|")
    for i, L in enumerate(LEVELS[1:], start=1):
        sh = [1 - bb[i] / aa[i] if abs(aa[i]) > 1e-9 else np.nan for aa, bb in bs]
        sh = [s for s in sh if s == s]
        ca = [aa[i] for aa, bb in bs]
        cb = [bb[i] for aa, bb in bs]
        print("| %s − L0 | %.2f [%.2f, %.2f] | %.2f [%.2f, %.2f] | %s |" % (
            L, a[i], np.percentile(ca, 2.5), np.percentile(ca, 97.5), b[i], np.percentile(cb, 2.5), np.percentile(cb, 97.5),
            "%.0f%% [%.0f, %.0f]" % (100 * (1 - b[i] / a[i]), 100 * np.percentile(sh, 2.5), 100 * np.percentile(sh, 97.5))
            if abs(a[i]) > 1e-9 and sh else "-"))
    k = len(b) - 1
    cp = [bb[k] for aa, bb in bs]
    print("| 체류 1천 일꾼-라운드당 | - | %.2f [%.2f, %.2f] | |" % (b[k], np.percentile(cp, 2.5), np.percentile(cp, 97.5)))


def presence_fit(rows, win, title):
    """Across games: our pieces lost vs their builder-rounds on our half (slope, intercept, r)."""
    x = np.asarray([g(r, "us", "opp_home_wr", win) / 1000.0 for r in rows])
    y = np.asarray([g(r, "us", "harv_lost", win) + g(r, "us", "line_lost", win) for r in rows], float)
    if len(x) < 3:
        return
    A = np.vstack([np.ones_like(x), x]).T
    c = ols(A, y)
    rr = np.corrcoef(x, y)[0, 1]
    print("- %s: 판 %d, 잃은 조각 = %.2f + %.2f × (체류/1천), 상관 r = %.2f" % (title, len(rows), c[0], c[1], rr))


def gm(r, side, k, win="full"):
    m = r["us_m" if side == "us" else "opp_m"]
    kk = k if win == "full" or (k + "_" + win) not in m else "%s_%s" % (k, win)
    return m[kk]


def split_presence(rows, win, boot, rng):
    """Main-session review 12-11: split presence (= entries x dwell) and add our own home builder-rounds.
    Only pairs whose rows all carry the new keys (the runner restarted with them from pair 27)."""
    new = [r for r in rows if "entries_home" in r["us_m"]]
    have = defaultdict(int)
    for r in new:
        have[r["pair"]] += 1
    tot = defaultdict(int)
    for r in rows:
        tot[r["pair"]] += 1
    full = {p for p in have if have[p] == tot[p] and tot[p] >= 60}
    sub = [r for r in new if r["pair"] in full]
    print("\n### 5. 체류 쪼개기 (새 지표, 모든 칸이 새 지표를 가진 짝 %d개, 판 %d, 창 %s)\n" % (len(full), len(sub), win))
    if not sub:
        return
    print("| 우리 | 상대 | 판 | 상대 체류 | 상대 들어온 수 | 방문 길이 평균 | 방문 중 죽음 | 상대 일꾼-라운드 전체 | 상대 지은 일꾼 | 상대 일꾼/100라운드 | 우리 집 체류 | 우리 지은 하베 | 잃은 하베+줄 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    groups = [(L, o) for o in OPPS for L in LEVELS] + [(L, "5종") for L in LEVELS + ["D1", "D2"]] + [("L2", o) for o in LEVELS]
    for L, o in groups:
        rs = [r for r in sub if r["us"] == L and (r["opp"] == o or (o == "5종" and r["opp"] in OPPS))]
        if not rs:
            continue
        col = lambda f, d=0: fmt(*mci([f(r) for r in rs]), d=d)
        print("| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            L, o, len(rs), col(lambda r: gm(r, "us", "opp_home_wr", win)), col(lambda r: gm(r, "us", "entries_home", win), 1),
            col(lambda r: r["us_m"]["visit_mean"], 1), col(lambda r: r["us_m"]["visits_died"], 1),
            col(lambda r: r["opp_m"]["bot_wr"]), col(lambda r: r["opp_m"]["builders_built"], 1),
            col(lambda r: 100.0 * r["opp_m"]["builders_built"] / max(1, r["turns"]), 2),
            col(lambda r: gm(r, "us", "home_wr", win)), col(lambda r: r["us_m"]["harv_built"], 1),
            col(lambda r: gm(r, "us", "harv_lost", win) + gm(r, "us", "line_lost", win), 1)))
    rr = [r for r in sub if r["us"] in LEVELS and r["opp"] in OPPS]
    models = [("없음", []),
              ("체류", [lambda r: gm(r, "us", "opp_home_wr", win) / 1e3]),
              ("체류 + 우리 집 체류", [lambda r: gm(r, "us", "opp_home_wr", win) / 1e3, lambda r: gm(r, "us", "home_wr", win) / 1e3]),
              ("들어온 수 + 방문 길이", [lambda r: gm(r, "us", "entries_home", win) / 10, lambda r: r["us_m"]["visit_mean"] / 10]),
              ("체류 + 판 길이", [lambda r: gm(r, "us", "opp_home_wr", win) / 1e3, lambda r: r["turns"] / 100]),
              ("체류 + 우리 집 체류 + 판 길이", [lambda r: gm(r, "us", "opp_home_wr", win) / 1e3, lambda r: gm(r, "us", "home_wr", win) / 1e3, lambda r: r["turns"] / 100])]
    print("\n잃은 하베+줄 ~ 공격 수준 + 상대 고정효과 + 공변량 (판 %d). 칸: L1/L2/L3 − L0 계수, 그 뒤 공변량 계수\n" % len(rr))
    print("| 공변량 | L1 − L0 | L2 − L0 | L3 − L0 | 공변량 계수 |")
    print("|---|---|---|---|---|")
    y = np.asarray([gm(r, "us", "harv_lost", win) + gm(r, "us", "line_lost", win) for r in rr], float)
    for name, fs in models:
        X = np.asarray([[1.0] + [1.0 if r["us"] == L else 0.0 for L in LEVELS[1:]]
                        + [1.0 if r["opp"] == o else 0.0 for o in OPPS[1:]] + [f(r) for f in fs] for r in rr])
        c = ols(X, y)
        print("| %s | %.2f | %.2f | %.2f | %s |" % (name, c[1], c[2], c[3], ", ".join("%.2f" % v for v in c[len(c) - len(fs):]) if fs else "-"))


def where_opp(rows):
    """Where the opponent's builders stand per round, first 500 rounds (fixed window: no game-length confound).
    opp home = their builders on their own half, opp on ours = on our half. Pooled ratio sum / sum(min(500, turns)),
    CI by bootstrap over games. New-metric pairs only."""
    sub = [r for r in rows if "home_wr" in r["opp_m"]]
    print("\n### 6. 상대 일꾼은 어디에 있나 (500라운드 창, 라운드당 평균 일꾼 수, 판 %d)\n" % len(sub))
    print("| 우리 | 상대 | 판 | 상대 자기 쪽 | 상대 우리 쪽 | 우리 자기 쪽 | 우리 상대 쪽 |")
    print("|---|---|---|---|---|---|---|")
    rng = np.random.default_rng(3)
    for o in OPPS + ["5종"]:
        for L in LEVELS + ["D1", "D2"]:
            rs = [r for r in sub if r["us"] == L and (r["opp"] == o or (o == "5종" and r["opp"] in OPPS))]
            if not rs:
                continue
            den = np.asarray([min(500, r["turns"]) for r in rs], float)
            cells = []
            for side, k in (("opp_m", "home_wr_w500"), ("opp_m", "away_wr_w500"), ("us_m", "home_wr_w500"), ("us_m", "away_wr_w500")):
                num = np.asarray([r[side][k] for r in rs], float)
                bs = []
                for _ in range(300):
                    ix = rng.integers(0, len(rs), len(rs))
                    bs.append(num[ix].sum() / den[ix].sum())
                cells.append("%.2f [%.2f, %.2f]" % (num.sum() / den.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)))
            print("| %s | %s | %d | %s |" % (L, o, len(rs), " | ".join(cells)))


def tle_check(rows, win):
    """Do time-out flags differ by our offence level?  And do they track loss?"""
    print("\n### 4. 시간 초과 표시(TLE)가 공격 수준마다 다른가\n")
    print("| 우리 | 판 | 우리 TLE/판 | TLE>0 판 % | 상대 TLE/판 | 잃은 조각/판 (TLE=0) | 잃은 조각/판 (TLE>0) |")
    print("|---|---|---|---|---|---|---|")
    for L in LEVELS + ["D1", "D2"]:
        rs = [r for r in rows if r["us"] == L and r["opp"] in OPPS]
        if not rs:
            continue
        t = np.asarray([r["us_m"]["tle"] for r in rs], float)
        ot = np.asarray([r["opp_m"]["tle"] for r in rs], float)
        lost = np.asarray([g(r, "us", "harv_lost", win) + g(r, "us", "line_lost", win) for r in rs], float)
        z, p = lost[t == 0], lost[t > 0]
        print("| %s | %d | %s | %.0f | %s | %s | %s |" % (
            L, len(rs), fmt(*mci(t), d=2), 100 * (t > 0).mean(), fmt(*mci(ot), d=2),
            "%.2f" % z.mean() if len(z) else "-", "%.2f" % p.mean() if len(p) else "-"))
    rs = [r for r in rows if r["us"] in LEVELS and r["opp"] in OPPS]
    if len(rs) > 3:
        lv = np.asarray([LEVELS.index(r["us"]) for r in rs], float)
        t = np.asarray([r["us_m"]["tle"] for r in rs], float)
        print("\n- 공격 수준(0–3)과 우리 TLE 수의 상관 r = %.3f (판 %d)" % (np.corrcoef(lv, t)[0, 1], len(rs)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rows")
    ap.add_argument("--win", default="full")
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    rng = np.random.default_rng(7)
    rows = load(a.rows)
    print("## exp-b 표 (행 %d, 창 %s)" % (len(rows), a.win))
    pairs = [(L, o) for o in OPPS for L in LEVELS]
    table(rows, pairs, a.win, a.boot, rng, "1. 공격 수준 × 상대 (예측 1)")
    by = defaultdict(list)
    for r in rows:
        if r["opp"] in OPPS:
            by[r["us"]].append(r)
    print("\n### 1b. 상대 5종 합침\n")
    print(HDR)
    print("|" + "---|" * 16)
    for L in LEVELS + ["D1", "D2"]:
        if by[L]:
            print(line(L, "5종", summary(by[L], a.win, a.boot, rng)))
    regress(rows, a.win, max(200, a.boot // 5), 11)
    table(rows, [(L, o) for o in OPPS for L in ("L2", "D1", "D2")], a.win, a.boot, rng, "2. 수비 변경 × 상대 (예측 2)")
    table(rows, [("L2", o) for o in LEVELS], a.win, a.boot, rng, "3. 반대 방향: 우리 L2 고정, 상대 공격 수준")
    print("\n### 3b. 판마다 잃은 조각과 상대 체류의 관계\n")
    rev = [r for r in rows if r["us"] == "L2" and r["opp"] in LEVELS]
    for o in LEVELS:
        presence_fit([r for r in rev if r["opp"] == o], a.win, "우리 L2 대 상대 %s" % o)
    presence_fit(rev, a.win, "우리 L2 대 상대 L0–L3 합침")
    for o in OPPS:
        presence_fit([r for r in rows if r["us"] in LEVELS and r["opp"] == o], a.win, "우리 L0–L3 대 %s" % o)
    tle_check(rows, a.win)
    split_presence(rows, a.win, a.boot, rng)
    where_opp(rows)
    errs = [r for r in rows if r.get("err")]
    print("\n- 오류(stderr에 Traceback/V16ERR/Error) 판: %d / %d" % (len(errs), len(rows)))
    for r in errs[:5]:
        print("  - %s %s %s %s" % (r["cell"], r["map"], r["seat"], r["err"][:2]))


if __name__ == "__main__":
    main()
