# 한국 ETF 티커 확인: 야후에서 이름·가격·거래대금·수익률이 제대로 나오는지
import yfinance as yf, pandas as pd, warnings
warnings.filterwarnings("ignore")
C = {
 "나스닥100": ["133690","379810","367380","368590","449180"],
 "나스닥100 커버드콜": ["441680","494300","486290","472150","476260","0000Y0"],
 "S&P500": ["360750","379800","360200","433330","449180"],
 "미국 배당·커버드콜": ["458730","446720","441640","458760","0036D0","498410","492540"],
 "반도체·테크": ["381180","390390","381170","469150","395160"],
 "한국 대표": ["069500","229200","305720","091160","396500"],
 "채권·금": ["304660","411060","453850","476550"],
}
for g, L in C.items():
    print("##", g)
    for c in L:
        t = c + ".KS"
        try:
            tk = yf.Ticker(t); h = tk.history(period="14mo", auto_adjust=False)
            if len(h) < 30: print(" ", t, "데이터 없음"); continue
            nm = (tk.info or {}).get("shortName") or (tk.info or {}).get("longName") or "?"
            p = h.Close.iloc[-1]; r = lambda n: (p / h.Close.iloc[-1-n] - 1) * 100 if len(h) > n else float("nan")
            div = h.Dividends[h.index >= h.index[-1] - pd.Timedelta(days=365)].sum() if "Dividends" in h else 0
            print(f"  {t} {nm} | {p:,.0f}원 | 거래대금 {(h.Close*h.Volume).tail(20).mean()/1e8:,.0f}억/일 | 1M {r(21):.1f}% 3M {r(63):.1f}% | 12M분배율 {div/p*100:.1f}% | 상장 {h.index[0].date()}")
        except Exception as e: print(" ", t, "오류", str(e)[:60])
