"""
Trading swarm: 50 paper-trading agents, $100 CAD each, 3-6 month hold-and-sell strategies.

Pure-Python (no pandas). Reads Yahoo chart JSON from ./data, converts USD assets to CAD,
runs every agent on monthly decision points, applies the elimination rule on a TRAIN
period, then scores every agent (alive and dead) on an unseen TEST period.

Elimination rule (owner's): at each year-end checkpoint in TRAIN, an agent whose equity is
below its starting $100 has "failed to make money" and is terminated.
"""
import json, os, math, random, statistics, sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

START_CASH = 100.0
SLIPPAGE = 0.001        # per side, every trade
FX_FEE = float(os.environ.get("FX_FEE", "0.015"))  # per conversion, USD assets (Wealthsimple-style 1.5%)
TRAIN = ("2011-01", "2018-12")
TEST = ("2019-01", "2026-11")

# ---------------------------------------------------------------- data
def load(t):
    j = json.load(open(os.path.join(DATA, t + ".json")))["chart"]["result"][0]
    ts = j["timestamp"]
    adj = j["indicators"].get("adjclose", [{}])[0].get("adjclose") or j["indicators"]["quote"][0]["close"]
    cur = j["meta"].get("currency", "USD")
    out = []
    for s, p in zip(ts, adj):
        if p is None or p <= 0:
            continue
        d = datetime.fromtimestamp(s, tz=timezone.utc).strftime("%Y-%m-%d")
        out.append((d, float(p)))
    return out, cur

fx_raw, _ = load("USDCAD=X")
fx = dict(fx_raw)
fx_dates = sorted(fx)

def fx_on(d, _cache={}):
    if d in fx:
        return fx[d]
    if d in _cache:
        return _cache[d]
    import bisect
    i = bisect.bisect_right(fx_dates, d) - 1
    v = fx[fx_dates[max(i, 0)]]
    _cache[d] = v
    return v

META = {}   # ticker -> dict(country, kind)
ETF_US = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "GLD"]
SECTORS = ["XLK", "XLE", "XLF", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB"]
US_STK = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "XOM", "BRK-B", "COST", "UNH", "LLY", "AVGO"]
CA_ETF = ["XIU.TO", "XIC.TO", "ZEB.TO", "XEG.TO"]
CA_STK = ["RY.TO", "TD.TO", "BMO.TO", "BNS.TO", "ENB.TO", "CNQ.TO", "SU.TO", "CP.TO", "CNR.TO", "BN.TO",
          "ATD.TO", "SHOP.TO", "CSU.TO", "TRI.TO", "WCN.TO", "ABX.TO", "NTR.TO"]
for t in ETF_US + SECTORS: META[t] = ("US", "etf")
for t in US_STK: META[t] = ("US", "stock")
for t in CA_ETF: META[t] = ("CA", "etf")
for t in CA_STK: META[t] = ("CA", "stock")

DAILY = {}  # ticker -> list[(date, cad_price)]
for t in META:
    rows, cur = load(t)
    if cur == "USD":
        rows = [(d, p * fx_on(d)) for d, p in rows]
    DAILY[t] = rows

# month-end panel
months = sorted({d[:7] for rows in DAILY.values() for d, _ in rows})
months = [m for m in months if "2010-01" <= m <= "2026-11"]
MI = {m: i for i, m in enumerate(months)}
PX = {t: [None] * len(months) for t in META}     # month-end price
DIDX = {t: [None] * len(months) for t in META}   # index into DAILY at month end
for t, rows in DAILY.items():
    for k, (d, p) in enumerate(rows):
        m = d[:7]
        if m in MI:
            PX[t][MI[m]] = p
            DIDX[t][MI[m]] = k
PX["CASH"] = [1.0] * len(months)
META["CASH"] = ("CA", "cash")

# ---------------------------------------------------------------- features (at month index i)
def ret(t, i, n, skip=0):
    a, b = i - n, i - skip
    if a < 0 or PX[t][a] is None or PX[t][b] is None:
        return None
    return PX[t][b] / PX[t][a] - 1

def daily_window(t, i, n):
    k = DIDX[t][i]
    if k is None or k < n:
        return None
    return [p for _, p in DAILY[t][k - n:k + 1]]

def vol(t, i, n=126):
    w = daily_window(t, i, n)
    if not w: return None
    r = [w[j] / w[j - 1] - 1 for j in range(1, len(w))]
    return statistics.pstdev(r) * math.sqrt(252)

def near_high(t, i):
    w = daily_window(t, i, 252)
    if not w: return None
    return w[-1] / max(w)

def rsi(t, i, n=14):
    w = daily_window(t, i, n)
    if not w: return None
    g = sum(max(w[j] - w[j - 1], 0) for j in range(1, len(w)))
    l = sum(max(w[j - 1] - w[j], 0) for j in range(1, len(w)))
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)

def sma_ok(t, i, n=10):
    if i - n + 1 < 0: return None
    xs = PX[t][i - n + 1:i + 1]
    if any(x is None for x in xs): return None
    return PX[t][i] > sum(xs) / n

def pct_pos_months(t, i, n=12):
    rs = [ret(t, j, 1) for j in range(i - n + 1, i + 1)]
    if any(r is None for r in rs): return None
    return sum(r > 0 for r in rs) / n + 1e-6 * (ret(t, i, 12) or 0)

def eligible(univ, i):
    return [t for t in univ if i >= 13 and PX[t][i] is not None and PX[t][i - 13] is not None]

# ---------------------------------------------------------------- strategy builders
# A picker returns {ticker: weight} at month i.
def rank_pick(univ, score, n, reverse=True):
    def f(i, rng):
        pool = [(score(t, i), t) for t in eligible(univ, i)]
        pool = [(s, t) for s, t in pool if s is not None]
        if not pool: return {"CASH": 1.0}
        pool.sort(reverse=reverse)
        top = [t for _, t in pool[:n]]
        return {t: 1.0 / len(top) for t in top}
    return f

def with_trend_filter(picker, gauge="SPY", safe="IEF"):
    def f(i, rng):
        ok = sma_ok(gauge, i)
        return picker(i, rng) if ok else {safe: 1.0}
    return f

def fixed(weights):
    return lambda i, rng: dict(weights)

def random_pick(univ, n):
    def f(i, rng):
        e = eligible(univ, i)
        top = rng.sample(e, min(n, len(e)))
        return {t: 1.0 / len(top) for t in top}
    return f

def dual_momentum(risk=("SPY", "EFA", "XIU.TO"), safe="IEF"):
    def f(i, rng):
        best = max(risk, key=lambda t: ret(t, i, 12) or -9)
        return {best: 1.0} if (ret(best, i, 12) or -1) > 0 else {safe: 1.0}
    return f

def trend_single(t, safe="IEF"):
    return lambda i, rng: {t: 1.0} if sma_ok(t, i) else {safe: 1.0}

def halloween(eq="SPY", safe="IEF"):
    # in equities Nov-Apr, bonds May-Oct; decisions land on month ends of Oct / Apr
    def f(i, rng):
        mon = int(months[i][5:7])
        return {eq: 1.0} if mon in (10, 11, 12, 1, 2, 3) else {safe: 1.0}
    return f

ALL = ETF_US + SECTORS + US_STK + CA_ETF + CA_STK
STOCKS = US_STK + CA_STK
CA = CA_ETF + CA_STK
ETFS = ETF_US + CA_ETF
mom12 = lambda t, i: ret(t, i, 12, 1)
mom6 = lambda t, i: ret(t, i, 6)
mom3 = lambda t, i: ret(t, i, 3)
riskadj = lambda t, i: (ret(t, i, 12, 1) / vol(t, i)) if ret(t, i, 12, 1) is not None and vol(t, i) else None
lowvol = lambda t, i: (-vol(t, i)) if vol(t, i) else None
accel = lambda t, i: (ret(t, i, 3) - ret(t, i, 12) / 4) if ret(t, i, 12) is not None else None
dd = lambda t, i: (-near_high(t, i)) if near_high(t, i) else None

AGENTS = []  # (name, family, hold_months or None for buy&hold, picker)
def A(name, fam, hold, picker): AGENTS.append((name, fam, hold, picker))

# 1-6 benchmarks / buy & hold
A("B&H S&P 500 (SPY)", "benchmark", None, fixed({"SPY": 1}))
A("B&H TSX 60 (XIU)", "benchmark", None, fixed({"XIU.TO": 1}))
A("B&H Nasdaq (QQQ)", "benchmark", None, fixed({"QQQ": 1}))
A("B&H 60/40 SPY/IEF", "benchmark", None, fixed({"SPY": .6, "IEF": .4}))
A("B&H Gold (GLD)", "benchmark", None, fixed({"GLD": 1}))
A("B&H Big-5 CA banks", "benchmark", None, fixed({t: .2 for t in ["RY.TO", "TD.TO", "BMO.TO", "BNS.TO", "ZEB.TO"]}))
# 7-20 momentum family
for h in (3, 6):
    A(f"Momentum 12-1 top5 all H{h}", "momentum", h, rank_pick(ALL, mom12, 5))
    A(f"Momentum 12-1 top10 all H{h}", "momentum", h, rank_pick(ALL, mom12, 10))
    A(f"Momentum 6m top5 all H{h}", "momentum", h, rank_pick(ALL, mom6, 5))
    A(f"Momentum 12-1 top5 stocks H{h}", "momentum", h, rank_pick(STOCKS, mom12, 5))
    A(f"Momentum 12-1 top5 Canada-only H{h}", "momentum", h, rank_pick(CA, mom12, 5))
    A(f"Momentum top1 all-in H{h}", "momentum", h, rank_pick(ALL, mom12, 1))
    A(f"Sector rotation top3 H{h}", "momentum", h, rank_pick(SECTORS, mom12, 3))
A("Momentum 3m top5 all H3", "momentum", 3, rank_pick(ALL, mom3, 5))
# 22-27 risk-managed momentum
for h in (3, 6):
    A(f"Risk-adj momentum top5 H{h}", "risk-managed", h, rank_pick(ALL, riskadj, 5))
    A(f"Momentum top5 + SPY trend filter H{h}", "risk-managed", h, with_trend_filter(rank_pick(ALL, mom12, 5)))
    A(f"Dual momentum SPY/EFA/XIU H{h}", "risk-managed", h, dual_momentum())
A("Trend: SPY>10mSMA else IEF H3", "risk-managed", 3, trend_single("SPY"))
A("Trend: XIU>10mSMA else IEF H3", "risk-managed", 3, trend_single("XIU.TO"))
A("Canada momentum + XIU trend filter H3", "risk-managed", 3, with_trend_filter(rank_pick(CA, mom12, 5), "XIU.TO", "CASH"))
# 31-34 quality / low vol / near-high
for h in (3, 6):
    A(f"Low volatility top5 H{h}", "defensive", h, rank_pick(ALL, lowvol, 5))
    A(f"Near 52w high top5 H{h}", "trend-strength", h, rank_pick(STOCKS, near_high, 5))
A("Consistency (most up-months) top5 H6", "trend-strength", 6, rank_pick(STOCKS, pct_pos_months, 5))
A("Acceleration top5 H3", "trend-strength", 3, rank_pick(ALL, accel, 5))
A("High volatility top5 H3", "aggressive", 3, rank_pick(STOCKS, lambda t, i: vol(t, i), 5))
# 38-44 contrarian
for h in (3, 6):
    A(f"12m losers top5 H{h}", "contrarian", h, rank_pick(STOCKS, mom12, 5, reverse=False))
    A(f"3m losers top5 H{h}", "contrarian", h, rank_pick(STOCKS, mom3, 5, reverse=False))
    A(f"Deepest off 52w high top5 H{h}", "contrarian", h, rank_pick(STOCKS, dd, 5))
A("RSI-14 oversold top5 H3", "contrarian", 3, rank_pick(STOCKS, lambda t, i: -rsi(t, i) if rsi(t, i) is not None else None, 5))
# 45-46 calendar
A("Halloween SPY Nov-Apr / IEF H6", "calendar", 6, halloween("SPY"))
A("Halloween XIU Nov-Apr / IEF H6", "calendar", 6, halloween("XIU.TO"))
# 47-50 controls: dart-throwing monkeys
A("Random 5 stocks H3 (control)", "control", 3, random_pick(STOCKS, 5))
A("Random 5 stocks H6 (control)", "control", 6, random_pick(STOCKS, 5))
A("Random 5 any H3 (control)", "control", 3, random_pick(ALL, 5))
A("Random 5 any H6 (control)", "control", 6, random_pick(ALL, 5))
assert len(AGENTS) == 50, len(AGENTS)

# ---------------------------------------------------------------- simulator
def side_cost(t):
    return SLIPPAGE + (FX_FEE if META[t][0] == "US" else 0.0)

def price(t, i):
    return PX[t][i]

def run_tranche(picker, hold, i0, i1, seed):
    """Equity curve (list over months i0..i1) for one tranche starting at i0 with $100.
    Returns (curve, list of hold returns)."""
    rng = random.Random(seed)
    cash = START_CASH
    curve = [cash]
    holds = []
    i = i0
    pos = {}   # ticker -> units
    entry_val = None
    exit_at = None
    while i <= i1:
        if not pos:
            w = picker(i, rng)
            w = {t: x for t, x in w.items() if price(t, i) is not None}
            if not w: w = {"CASH": 1.0}
            tot = sum(w.values())
            entry_val = cash
            for t, x in w.items():
                alloc = cash * x / tot
                pos[t] = alloc * (1 - side_cost(t)) / price(t, i)
            cash = 0.0
            exit_at = i + hold if hold else None
            if i > i0: curve[-1] = mark(pos, i)
        i += 1
        if i > i1: break
        val = mark(pos, i)
        if exit_at is not None and i >= exit_at:
            cash = sum(u * price(t, i) * (1 - side_cost(t)) for t, u in pos.items())
            holds.append(cash / entry_val - 1)
            pos = {}
            val = cash
        curve.append(val)
    return curve, holds

def mark(pos, i):
    return sum(u * (price(t, i) if price(t, i) is not None else 0) for t, u in pos.items())

def run(picker, hold, m0, m1, seed=7):
    """Average of `hold` staggered tranches so the start month doesn't decide the result."""
    i0, i1 = MI[m0], MI[m1]
    n = hold or 1
    curves, holds = [], []
    for o in range(n):
        c, h = run_tranche(picker, hold, i0 + o, i1, seed + o)
        c = [START_CASH] * o + c            # tranche sits in cash before its start
        curves.append(c)
        holds += h
    curve = [sum(c[k] for c in curves) / n for k in range(len(curves[0]))]
    return curve, holds

def stats(curve, holds):
    yrs = (len(curve) - 1) / 12
    cagr = (curve[-1] / curve[0]) ** (1 / yrs) - 1
    peak, mdd = curve[0], 0
    for v in curve:
        peak = max(peak, v); mdd = min(mdd, v / peak - 1)
    win = (sum(h > 0 for h in holds) / len(holds)) if holds else None
    return dict(final=curve[-1] * START_CASH / curve[0], cagr=cagr, mdd=mdd, win=win, nholds=len(holds))

# ---------------------------------------------------------------- tournament
def tournament():
    res = []
    for name, fam, hold, pick in AGENTS:
        tr_curve, tr_holds = run(pick, hold, *TRAIN)
        died = None
        for k in range(12, len(tr_curve), 12):       # year-end checkpoints
            if tr_curve[k] < START_CASH:
                died = int(TRAIN[0][:4]) + k // 12 - 1
                break
        te_curve, te_holds = run(pick, hold, *TEST)
        full_curve, full_holds = run(pick, hold, TRAIN[0], TEST[1])
        res.append(dict(name=name, fam=fam, hold=hold, died=died,
                        train=stats(tr_curve, tr_holds), test=stats(te_curve, te_holds),
                        full=stats(full_curve, full_holds), test_curve=te_curve))
    return res

def spearman(a, b):
    def rk(x):
        o = sorted(range(len(x)), key=lambda k: x[k])
        r = [0] * len(x)
        for p, k in enumerate(o): r[k] = p
        return r
    ra, rb = rk(a), rk(b)
    n = len(a)
    return 1 - 6 * sum((x - y) ** 2 for x, y in zip(ra, rb)) / (n * (n * n - 1))

if __name__ == "__main__":
    res = tournament()
    json.dump([{k: v for k, v in r.items()} for r in res], open(os.path.join(HERE, f"results_fx{FX_FEE}.json"), "w"), indent=1)
    pct = lambda x: f"{x*100:6.1f}%" if x is not None else "    - "
    alive = [r for r in res if r["died"] is None]
    print(f"FX fee per conversion: {FX_FEE*100:.1f}%   slippage/side: {SLIPPAGE*100:.1f}%")
    print(f"TRAIN {TRAIN[0]}..{TRAIN[1]}  ->  {len(alive)} of 50 survived, {50-len(alive)} terminated\n")
    hdr = f"{'agent':40} {'fam':14} {'status':10} {'trainCAGR':>9} {'testCAGR':>9} {'test$100->':>10} {'testMDD':>8} {'win%':>6}"
    print(hdr); print("-" * len(hdr))
    for r in sorted(res, key=lambda r: -r["test"]["cagr"]):
        st = "alive" if r["died"] is None else f"dead {r['died']}"
        print(f"{r['name'][:40]:40} {r['fam']:14} {st:10} {pct(r['train']['cagr']):>9} {pct(r['test']['cagr']):>9} "
              f"{'$'+format(r['test']['final'],'.0f'):>10} {pct(r['test']['mdd']):>8} {pct(r['test']['win']):>6}")
    rho = spearman([r["train"]["cagr"] for r in res], [r["test"]["cagr"] for r in res])
    print(f"\nRank correlation train->test CAGR (all 50): {rho:+.2f}")
    a = [r["test"]["cagr"] for r in alive]; d = [r["test"]["cagr"] for r in res if r["died"] is not None]
    if a: print(f"Median test CAGR  survivors: {statistics.median(a)*100:.1f}%", end="")
    if d: print(f"   terminated: {statistics.median(d)*100:.1f}%")
    else: print()
