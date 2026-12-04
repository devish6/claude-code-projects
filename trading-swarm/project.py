"""$100 start + $100/month into the winning agents: backtest (2019-2026) and Monte Carlo projections.

Each strategy's monthly returns come from its staggered-tranche equity curve, which already pays rotation costs.
Each deposit pays the strategy's average entry cost. Projections use a 12-month block bootstrap of
2011-2026 monthly returns: 10,000 paths, nominal CAD, before tax.
"""
import random, statistics, swarm as S
from bias_check import ALL_NO, ETF_ONLY

DEP = 100.0
W = [  # (label, hold, picker, avg deposit cost)
 ("B&H S&P 500 (SPY)", None, S.fixed({"SPY": 1}), .016),
 ("B&H TSX 60 (XIU)", None, S.fixed({"XIU.TO": 1}), .001),
 ("WIN1 Momentum top1 all-in H6 [hindsight]", 6, S.rank_pick(S.ALL, S.mom12, 1), .01),
 ("WIN2 Momentum top5 H6 [hindsight]", 6, S.rank_pick(S.ALL, S.mom12, 5), .01),
 ("WIN3 Momentum top5 + trend H6 [hindsight]", 6, S.with_trend_filter(S.rank_pick(S.ALL, S.mom12, 5)), .01),
 ("WIN2 Momentum top5 H6  - hindsight removed", 6, S.rank_pick(ALL_NO, S.mom12, 5), .01),
 ("WIN3 Mom top5+trend H6 - hindsight removed", 6, S.with_trend_filter(S.rank_pick(ALL_NO, S.mom12, 5)), .01),
 ("WIN1 Momentum top1 H6  - ETFs only", 6, S.rank_pick(ETF_ONLY, S.mom12, 1), .01),
]

def monthly(pick, hold, m0, m1):
    c, _ = S.run(pick, hold, m0, m1)
    return [c[k + 1] / c[k] - 1 for k in range(len(c) - 1)]

def dca(rets, cost):
    v = DEP * (1 - cost)
    for r in rets:
        v = v * (1 + r) + DEP * (1 - cost)
    return v

def pct(xs, p):
    xs = sorted(xs); return xs[int(p * (len(xs) - 1))]

H = [1, 3, 5, 10, 20]
rng = random.Random(42)
print(f"Backtest 2019-01..2026-11: $100 start + $100/month = ${DEP*(1+94):,.0f} deposited\n")
rows = []
for name, hold, pick, cost in W:
    test = monthly(pick, hold, *S.TEST)
    full = monthly(pick, hold, S.TRAIN[0], S.TEST[1])
    bt = dca(test, cost)
    proj = {}
    for y in H:
        n = 12 * y; ends = []
        for _ in range(10000):
            path = []
            while len(path) < n:
                s = rng.randrange(0, len(full) - 12); path += full[s:s + 12]
            ends.append(dca(path[:n], cost))
        proj[y] = (pct(ends, .1), pct(ends, .5), pct(ends, .9))
    g = (statistics.fmean(full) - statistics.pvariance(full) / 2) * 12
    rows.append((name, bt, proj))
    print(f"{name:44} backtest end ${bt:>9,.0f}   (full-history growth ~{g*100:.1f}%/yr)")
print("\nProjections, $100/month (10th pct / MEDIAN / 90th pct)")
for y in H:
    print(f"\n{y:>2} yr - deposited ${DEP*(12*y+1):,.0f}")
    for name, bt, proj in rows:
        lo, md, hi = proj[y]
        print(f"   {name:44} ${lo:>10,.0f}  ${md:>11,.0f}  ${hi:>12,.0f}")
