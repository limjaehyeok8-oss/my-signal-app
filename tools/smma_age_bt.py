# 7SMMA 위에 머문 기간(연속 일수)별 지지 터치 매수 + 손절=7SMMA 종가 이탈 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
B = [(2, 4), (4, 7), (7, 10), (10, 20), (20, 40), (40, 999)]
def run(tf, HOLD):
    R = {b: {"stop": [], "hold": []} for b in B}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                if len(x) < 300: continue
            except Exception: continue
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; yr = x.index.year.values; n = len(c)
            sm = smma(c); age = 0; last = -99
            for j in range(30, n-HOLD-2):
                if np.isnan(sm[j]): continue
                touch = l[j] <= sm[j]*1.005 and c[j] > sm[j] and sm[j] > sm[j-3]
                if touch and age >= 2 and j-last >= 3:
                    last = j; e = o[j+1]*(1+FEE)
                    for b in B:
                        if b[0] <= age < b[1]: break
                    else: b = None
                    if b:
                        r1 = None
                        for q in range(j+1, j+1+HOLD):
                            if c[q] < sm[q]: r1 = o[q+1]*(1-FEE)/e-1; break
                        if r1 is None: r1 = c[j+1+HOLD]*(1-FEE)/e-1
                        R[b]["stop"].append((r1, yr[j])); R[b]["hold"].append((c[j+1+HOLD]*(1-FEE)/e-1, yr[j]))
                age = age+1 if c[j] > sm[j] else 0
    return R
for tf, HOLD, nm in (("d", 20, "일봉(최대 20일)"), ("w", 13, "주봉(최대 13주)")):
    R = run(tf, HOLD); print(f"\n==== {nm} · 터치 직전까지 7SMMA 위에 연속으로 머문 봉 수별 ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for b in B:
            a = np.array(R[b]["stop"]); h = np.array(R[b]["hold"])
            if len(a) < 100: continue
            a = a[a[:, 1] >= lo]; h = h[h[:, 1] >= lo]
            if len(a) < 100: continue
            lab = f"{b[0]}~{b[1]-1}봉" if b[1] < 999 else f"{b[0]}봉↑"
            print(f"  {lab:8s} n={len(a):6d} | 손절 포함: 승률 {(a[:,0]>0).mean()*100:4.1f}% 평균 {a[:,0].mean()*100:5.2f}% 중앙 {np.median(a[:,0])*100:5.2f}% | 손절 없이: 승률 {(h[:,0]>0).mean()*100:4.1f}% 평균 {h[:,0].mean()*100:5.2f}%")
