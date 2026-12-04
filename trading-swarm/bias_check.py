"""Hindsight check: rerun the leaders on universes that do not contain today's known winners."""
import swarm as S
HINDSIGHT = {"NVDA", "AVGO", "LLY", "SHOP.TO", "CSU.TO", "META", "ATD.TO", "WCN.TO", "COST", "MSFT", "AAPL", "AMZN"}
ALL_NO = [t for t in S.ALL if t not in HINDSIGHT]
ETF_ONLY = S.ETF_US + S.SECTORS + S.CA_ETF
tests = [
 ("B&H SPY", None, S.fixed({"SPY": 1})),
 ("B&H XIU", None, S.fixed({"XIU.TO": 1})),
 ("Mom 12-1 top5 H6  full universe", 6, S.rank_pick(S.ALL, S.mom12, 5)),
 ("Mom 12-1 top5 H6  minus 12 hindsight winners", 6, S.rank_pick(ALL_NO, S.mom12, 5)),
 ("Mom 12-1 top5 H6  ETFs only", 6, S.rank_pick(ETF_ONLY, S.mom12, 5)),
 ("Mom 12-1 top3 H6  ETFs only", 6, S.rank_pick(ETF_ONLY, S.mom12, 3)),
 ("Mom top1 H6       minus hindsight", 6, S.rank_pick(ALL_NO, S.mom12, 1)),
 ("Mom top1 H6       ETFs only", 6, S.rank_pick(ETF_ONLY, S.mom12, 1)),
 ("Mom top5+trend H6 minus hindsight", 6, S.with_trend_filter(S.rank_pick(ALL_NO, S.mom12, 5))),
 ("Mom top5+trend H6 ETFs only", 6, S.with_trend_filter(S.rank_pick(ETF_ONLY, S.mom12, 5))),
 ("Random 5 H6       minus hindsight", 6, S.random_pick(ALL_NO, 5)),
]
if __name__ == "__main__":
  for name, h, p in tests:
    out = []
    for per in (S.TRAIN, S.TEST):
        c, hl = S.run(p, h, *per); st = S.stats(c, hl); out.append(f"{st['cagr']*100:6.1f}% mdd{st['mdd']*100:6.1f}%")
    print(f"{name:46} train {out[0]}   test {out[1]}")
