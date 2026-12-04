#!/bin/sh
# Re-download the price data (Yahoo chart API, dividend-adjusted, 2010 onward) into ./data
mkdir -p "$(dirname "$0")/data" && cd "$(dirname "$0")/data" || exit 1
for t in SPY QQQ IWM EFA EEM TLT IEF GLD XLK XLE XLF XLV XLY XLP XLI XLU XLB AAPL MSFT NVDA AMZN GOOGL META JPM XOM BRK-B COST UNH LLY AVGO XIU.TO XIC.TO ZEB.TO XEG.TO RY.TO TD.TO BMO.TO BNS.TO ENB.TO CNQ.TO SU.TO CP.TO CNR.TO BN.TO ATD.TO SHOP.TO CSU.TO TRI.TO WCN.TO ABX.TO NTR.TO USDCAD=X; do
  curl -s -m 30 -A "Mozilla/5.0" "https://query1.finance.yahoo.com/v8/finance/chart/$t?period1=1262304000&period2=1796000000&interval=1d&events=div%2Csplit" -o "$t.json"
done
