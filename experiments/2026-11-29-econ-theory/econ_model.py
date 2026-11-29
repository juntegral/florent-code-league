"""Theory numbers for the economy note (README.md): shadow price, hazard-adjusted harvester value, stop time,
rush reserve, Voltium. Constants from the engine (fcode 2.6.0 _types.py:45-122, docs/florent-docs.md:1219,1334,1388-1395);
measured inputs from measure.py (sides.jsonl of the top-7 study) and killers.jsonl.
Usage: python3 -I experiments/2026-11-29-econ-theory/econ_model.py  ->  econ_model.txt"""
import json, math, os, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(HERE, "..", "2026-11-29-top7-study")
G = 10 / 4.0                 # Ti per connected harvester-round (doc:1219); measured 2.30-2.58 (measure.txt A)
T_END = 1000
C_H, C_C, C_SPK, C_SEN, C_GUN, C_MINE, C_BOT = 20, 3, 20, 30, 20, 6, 30
D_H, D_C, D_SPK, D_SEN, D_MINE, D_BOT = .05, .01, .10, .20, .01, .20   # additive scale per live entity (doc:1334)
# our median scale by round (scale.txt 'us': +137/163/177/200 %)
SCALE = [(0, 1.0), (50, 2.37), (100, 2.63), (200, 2.77), (400, 3.00), (1000, 3.0)]


def scale(t):
    for (a, sa), (b, sb) in zip(SCALE, SCALE[1:]):
        if a <= t <= b:
            return sa + (sb - sa) * (t - a) / float(b - a)
    return SCALE[-1][1]


def price(base, s):
    return math.floor(base * s)


def up_rounds(h, q, D, T, lag=0):
    """Expected connected rounds in the next T rounds of a harvester line that is cut with probability h per
    connected round; after a cut it is relinked after D rounds with probability q, else lost for good.
    First delivery after `lag` rounds (build + transit). Exact DP over rounds (모형)."""
    T = int(T) - int(lag)
    if T <= 0:
        return 0.0
    # state: up (u), down with k rounds left (d[k]), dead
    u, d, tot = 1.0, [0.0] * (D + 1), 0.0
    for _ in range(T):
        tot += u
        back = d[1] if D >= 1 else 0.0
        cut = u * h
        nd = [0.0] * (D + 1)
        for k in range(2, D + 1):
            nd[k - 1] = d[k]
        if D >= 1:
            nd[D] = cut * q
        u = u - cut + back
        d = nd
    return tot


def closed_form(h, T):
    return (1 - math.exp(-h * T)) / h if h > 0 else T


def approx(h, q, D, T):
    """Relink-aware closed form: effective loss hazard h(1-q), up share 1/(1+hqD) (모형, checked against up_rounds)."""
    he = h * (1 - q)
    if he <= 0:
        return T / (1 + h * q * D)
    return (1 - math.exp(-he * T)) / he / (1 + h * q * D)


out = []
P = out.append
P("constants: g=%.2f Ti/round per connected harvester; passive 2.5 Ti/round is not 'collected' (rules-audit R18)" % G)
P("")
P("1. hazard-adjusted harvester value at r100 (T_rem 900), our scale %.2f, belts per harvester 9.5 (ours) / 6.5 (Clankers)" % scale(100))
cases = [("us overall", 0.0053, 0.21, 30), ("us vs Clankers", 0.0137, 0.21, 30), ("us vs O(1)", 0.0183, 0.21, 30),
         ("us vs Fable", 0.0030, 0.21, 30), ("Clankers own", 0.0026, 0.70, 40), ("us, Clankers recovery", 0.0053, 0.70, 30),
         ("us vs Clankers, Clankers rec.", 0.0137, 0.70, 30), ("no cuts", 0.0, 0.0, 30)]
P("%-30s %7s %5s %4s %8s %8s %8s %8s %7s %7s %7s" % ("case", "h", "q", "D", "A(DP)", "A(cf)", "A(apx)", "V=gA", "C(9.5)", "rho9.5", "rho6.5"))
s = scale(100)
C95 = price(C_H, s) + 9.5 * price(C_C, s)
C65 = price(C_H, s) + 6.5 * price(C_C, s)
for name, h, q, D in cases:
    A = up_rounds(h, q, D, 900, lag=14)
    P("%-30s %7.4f %5.2f %4d %8.0f %8.0f %8.0f %8.0f %7.1f %7.2f %7.2f" % (
        name, h, q, D, A, closed_form(h, 886), approx(h, q, D, 886), G * A, C95, G * A / C95, G * A / C65))
P("  A(cf) = (1-e^{-hT})/h, no relink. q = recovery share, D = recovery rounds (measure.txt A).")
P("")
P("1b. the scale externality: a live entity adds d to the scale, so every later purchase costs d x its base more.")
for name, spend in (("us (1020 base-Ti / game)", 1020 / 1000.0), ("Clankers (1534)", 1534 / 1000.0)):
    for ent, d, life in (("harvester", D_H, 400), ("conveyor", D_C, 400), ("spike", D_SPK, 25), ("builder", D_BOT, 800),
                         ("sentinel", D_SEN, 300), ("mine", D_MINE, 600)):
        P("  %-26s %-9s d=%.2f life %4d -> extra later cost %6.1f base-Ti x scale-free (= d x spend/round x life)" % (
            name, ent, d, life, d * spend * life))
P("  Only matters while Ti is binding (lambda > 0); with a slack stock it is free.")
P("")
P("2. payback and stop time (us overall h=0.0053, q=.21, D=30; lag 14 rounds)")
P("%6s %6s %7s %8s %8s %8s %9s" % ("round", "scale", "C9.5", "T_pb0", "T_pbH", "rho", "stop?"))
for t in (50, 100, 200, 300, 400, 500, 600, 700, 800, 850, 900, 950, 970, 980):
    s = scale(t)
    C = price(C_H, s) + 9.5 * price(C_C, s)
    tpb0 = C / G + 14
    tpbH = None
    for T in range(1, 1001):
        if G * up_rounds(0.0053, 0.21, 30, T, lag=14) >= C:
            tpbH = T
            break
    rho = G * up_rounds(0.0053, 0.21, 30, T_END - t, lag=14) / C
    P("%6d %6.2f %7.1f %8.0f %8s %8.2f %9s" % (t, s, C, tpb0, tpbH, rho,
                                              "build" if rho >= 1 else ("pulse-level" if rho >= 0.14 else "stop")))
P("  T_pb0 = C/g + lag (no cuts); T_pbH = rounds until expected delivery covers C with hazard.")
P("  rho >= 1: the harvester delivers more collected Ti than its price; rho >= 0.14: beats the pulse (7.5 per 55 Ti).")
for h in (0.0026, 0.0053, 0.0137, 0.0183):
    C = price(C_H, 3.0) + 9.5 * price(C_C, 3.0)
    lim = None
    for t in range(1000, 0, -1):
        if G * up_rounds(h, 0.21, 30, T_END - t, lag=14) >= C:
            lim = t
            break
    P("  payback-stop round t* (rho=1, scale 3.0, C=%.0f) at h=%.4f: r%s" % (C, h, lim))
P("")
P("3. shadow price candidates at r200 (scale %.2f), value in collected-Ti units, game = M Ti" % scale(200))
s = scale(200)
M = 20000
A = up_rounds(0.0053, 0.21, 30, 800, lag=14)
cands = [
    ("relink 2 cut belts, 1.5 harvesters on the line", 1.5 * G * up_rounds(0.0053, 0.21, 30, 800, lag=2), 2 * price(C_C, s)),
    ("new Ti harvester + 9.5 belts", G * A, price(C_H, s) + 9.5 * price(C_C, s)),
    ("new Ti harvester + 4 belts", G * A, price(C_H, s) + 4 * price(C_C, s)),
    ("siege spike (1.5 belts killed, enemy 1.5 harv/line, 70% relink in 40, else lost 300)",
     1.5 * 1.5 * G * (0.7 * 40 + 0.3 * 300), price(C_SPK, s)),
    ("siege spike vs a 21%-recovery enemy", 1.5 * 1.5 * G * (0.21 * 30 + 0.79 * 300), price(C_SPK, s)),
    ("mine beside line (p_kill .025, kill saves 1 cut of 1.5 harv)", .025 * 1.5 * G * up_rounds(0.0053, 0.21, 30, 800), price(C_MINE, s)),
    ("mine beside line (p_kill .10)", .10 * 1.5 * G * up_rounds(0.0053, 0.21, 30, 800), price(C_MINE, s)),
    ("counter sentinel in a rush (dP survive .3)", .3 * M, price(C_SEN, s)),
    ("core heal under fire, core needs the HP (dP .002 per 4 HP)", .002 * M, 1),
    ("gunner rotate onto the attacker (dP .05)", .05 * M, 10),
    ("pulse a core-side harvester (7.5 delivered)", 7.5, price(C_H, s)),
]
P("%-82s %8s %6s %8s" % ("action", "value", "cost", "rho"))
for n, v, c in sorted(cands, key=lambda x: -x[1] / x[2]):
    P("%-82s %8.0f %6d %8.2f" % (n, v, c, v / c))
P("")
P("3b. the same actions per builder-round (value - lambda x Ti cost, lambda = 4.4 = the marginal harvester), 모형 travel")
lam = G * A / (price(C_H, s) + 9.5 * price(C_C, s))
for n, v, c, br in (("relink 2 belts (10 travel + 2 builds)", cands[0][1], cands[0][2], 12),
                    ("new harvester + 9.5 belts (10 travel + 10.5 builds)", cands[1][1], cands[1][2], 21),
                    ("new harvester + 4 belts (6 travel + 5 builds)", cands[2][1], cands[2][2], 11),
                    ("siege spike (20 travel + 1)", cands[3][1], cands[3][2], 21),
                    ("mine beside line, builder already there, p_kill .025", cands[5][1], cands[5][2], 1),
                    ("core heal 1 round (dP .002)", .002 * M, 1, 1)):
    P("  %-58s net %7.0f  per builder-round %6.1f" % (n, v - lam * c, (v - lam * c) / br))
P("")
P("4. rush reserve (newsvendor)")
sides = [json.loads(l) for l in open(os.path.join(TOP, "sides.jsonl"))]
att = [r for r in sides if r["opp"] == "us" and r["map"] != "oresund"]
hits = [r["first_dmg_enemy_core_r"] for r in att if r["first_dmg_enemy_core_r"]]
expo = sum((r["first_dmg_enemy_core_r"] or r["rounds"]) for r in att)
lam_r = len(hits) / float(expo)
lost = sum(1 for r in sides if r["team"] == "us" and r["map"] != "oresund" and not r["won"] and r["cond"] == "core_destroyed")
P("  attacks on our core: %d of %d games, first damage rounds median %s; onset hazard %.5f /round -> p(50 rounds) %.3f" % (
    len(hits), len(att), statistics.median(hits), lam_r, 1 - math.exp(-50 * lam_r)))
P("  core lost %d -> P(loss | attacked) = %.2f with the bots of v33-v40" % (lost, lost / float(len(hits))))
K = [json.loads(l) for l in open(os.path.join(TOP, "killers.jsonl"))]
ttk = [k["kill_r"] - k["first_core_dmg_r"] for k in K if k.get("kill_r") and k.get("first_core_dmg_r")]
stk = [k["def_ti_stock_at_first"] for k in K if k.get("def_ti_stock_at_first") is not None]
P("  all 140 core kills: rounds from first damage to kill p25/p50/p75 %s / %s / %s; defender Ti at first damage p50 %s" % (
    sorted(ttk)[len(ttk) // 4], statistics.median(ttk), sorted(ttk)[3 * len(ttk) // 4], statistics.median(stk)))
for t in (100, 200, 400, 600):
    s = scale(t)
    Dspk = 2 * price(C_SPK, s)
    Dsen = price(C_SEN, s)
    P("  r%-4d scale %.2f: answer price sentinel %d (+30 ammo), 2 spikes %d, sentinel+heal 60 HP %d" % (
        t, s, Dsen, Dspk, Dsen + 15))
tau, CH = 50, price(C_H, scale(200)) + 9.5 * price(C_C, scale(200))
for R in (60, 100, 150):
    c_o = G * tau * R / CH          # delay of R Ti of harvester investment by tau rounds (collected Ti)
    for p_rush, pi in ((0.04, 0.5), (0.15, 0.5), (1.0, 0.5)):
        c_u = p_rush * pi * M
        P("  R=%3d tau=%d: overage %.0f Ti-eq; p_rush %.2f pi %.1f -> shortage %.0f Ti-eq, fractile %.2f, hold=%s" % (
            R, tau, c_o, p_rush, pi, c_u, c_u / (c_u + c_o), c_u > c_o))
P("  break-even p_rush (R=100, tau=50, pi=.5, M=%d): %.4f per 50 rounds" % (M, G * tau * 100 / CH / (0.5 * M)))
P("")
P("5. Voltium")
P("  1 Voltium -> 2 ammo; a Voltium harvester gives 2.5 V = 5 ammo per connected round.")
for nm, hp, dmg, cost, cd in (("enemy sentinel 40 HP by our sentinel", 40, 18, 10, 2), ("enemy sentinel by gunner", 40, 7, 4, 1),
                               ("enemy spike 40 HP by our sentinel", 40, 18, 10, 2), ("enemy core 500 HP by sentinel", 500, 18, 10, 2)):
    shots = math.ceil(hp / float(dmg))
    P("  %-38s shots %3d ammo %4d Voltium %4d rounds-of-V-line %5.1f" % (nm, shots, shots * cost, shots * cost / 2, shots * cost / 5.0))
for b in (0, 1, 2):
    net = 18 - 2 * 4 * b    # per 2 rounds: one sentinel volley 18 vs b healers 4 HP each round
    P("  core kill, 1 sentinel vs %d healers: net %+d HP / 2 rounds -> %s" % (
        b, net, ("%d shots, %d ammo, defender heal Ti %d" % (math.ceil(500 / net), 10 * math.ceil(500 / net),
                                                            b * 2 * math.ceil(500 / net))) if net > 0 else "never"))
print("\n".join(out))
