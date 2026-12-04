# Trading swarm — 50 paper-trading agents, $100 CAD each

Backtest tournament to find a 3–6 month hold-and-sell strategy. Not financial advice.

```
./fetch.sh                 # download prices (Yahoo, adjusted, 2010–2026-11)
python3 swarm.py           # 50 agents, 1.5% FX fee per USD conversion (Canadian retail)
FX_FEE=0 python3 swarm.py  # same, USD already held / Norbert's gambit
python3 bias_check.py      # leaders re-run without hindsight-picked winners
```

## Rules
- 50 agents, $100 CAD each. Each one buys, holds 3 or 6 months (H3/H6), sells, and repeats. USD assets are valued in CAD.
- Costs: 0.1% slippage per side, plus 1.5% FX on each USD buy and each USD sell.
- Each agent runs as staggered tranches, so the start month doesn't decide the result.
- **Termination (owner's rule):** at each year-end of TRAIN (2011–2018), an agent below $100 is killed.
- Every agent, alive or dead, is then scored on TEST (2019 – Nov 2026), which it never saw.

## Result (2026-12-04)
- 28 of 50 survived TRAIN (39 of 50 with no FX fee). Most deaths came in 2011, a single bad year.
- Top survivor on TEST: *Momentum top1 all-in H6*, 45% CAGR, $100 → $1,870. **Don't trust it.**
- **Hindsight bias:** the stock list was chosen in 2026, so it already contains NVDA, AVGO, LLY, SHOP, CSU…
  Re-run without those names (bias_check.py), 12-1 momentum top5 H6 drops from 33.7% to 18.7% TEST CAGR,
  and in TRAIN it *lost* to SPY buy-and-hold (7.1% vs 15.1%).
- On ETFs only (no stock picking, so no hindsight), momentum rotation does not reliably beat
  buying SPY and holding it.
- With $100 in a CAD account, **FX fees decide the outcome.** Rotating US stocks every 3 months
  costs about 12%/yr in conversions. Use CAD-listed ETFs or hold USD.
- The termination rule is noisy. It killed *Momentum 6m top5 H6* in 2011, and that agent later made 28.6%/yr in TEST.

## What would make this trustworthy
A point-in-time universe (index members *as of* each date, including companies that were later
delisted) and live paper trading forward from today.

## $100 start + $100/month (project.py)
Backtest 2019 – Nov 2026, with $9,500 deposited:
- S&P 500 held: $18.0k
- TSX 60 held: $17.9k
- Momentum top5 H6, hindsight removed: $20.3k
- The hindsight-inflated "winners": $26.7k–$49.6k

Monte Carlo medians at 10 years ($12.1k deposited):
- S&P 500: $29k
- Momentum top5 H6, hindsight removed: $26k
- Momentum top1, ETFs only: $25k
- TSX 60: $20k

These projections assume 2011–2026 repeats. That was an unusually strong stretch for the S&P (about 15%/yr, against roughly 10% long-run).
They are nominal CAD, before tax and inflation.
