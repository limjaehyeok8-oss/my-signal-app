# 7SMMA 접촉 시점의 가격대를 '고정 손절선'으로 둘 때 (정보 제공용)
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
K = ["고정 손절=접촉 봉의 저가(장중 이탈 시 청산)", "고정 손절=접촉 시점 7SMMA 값(장중 이탈)", "고정 손절=접촉 봉 저가, 종가 기준 이탈", "손절 없이 보유", "(참고) 손절=움직이는 7SMMA 종가 이탈"]
def run(tf, HOLD):
    R = {k: [] for k in K}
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
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; yr = x.index.year.values; n = len(c); sm = smma(c); age = 0; last = -99
            for j in range(30, n-HOLD-2):
                age = age+1 if c[j-1] > sm[j-1] else 0
                if not (age >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j]) or j-last < 5: continue
                last = j; e = o[j+1]*(1+FEE)
                def intrabar(level):
                    for q in range(j+1, j+1+HOLD):
                        if l[q] <= level: return min(o[q], level)*(1-FEE)/e-1
                    return c[j+1+HOLD]*(1-FEE)/e-1
                def close_fix(level):
                    for q in range(j+1, j+1+HOLD):
                        if c[q] < level: return o[q+1]*(1-FEE)/e-1
                    return c[j+1+HOLD]*(1-FEE)/e-1
                def close_sm():
                    for q in range(j+1, j+1+HOLD):
                        if c[q] < sm[q]: return o[q+1]*(1-FEE)/e-1
                    return c[j+1+HOLD]*(1-FEE)/e-1
                if o[j+1] <= l[j]: continue
                R[K[0]].append((intrabar(l[j]), yr[j])); R[K[1]].append((intrabar(sm[j]), yr[j])); R[K[2]].append((close_fix(l[j]), yr[j]))
                R[K[3]].append((c[j+1+HOLD]*(1-FEE)/e-1, yr[j])); R[K[4]].append((close_sm(), yr[j]))
    return R
for tf, HOLD, nm in (("d", 20, "일봉 · 최대 20일"), ("w", 13, "주봉 · 최대 13주")):
    R = run(tf, HOLD); print(f"\n==== {nm} ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in R.items():
            a = np.array(v); a = a[a[:, 1] >= lo]; r = a[:, 0]
            print(f"  {k:36s} n={len(a):6d} | 승률 {(r>0).mean()*100:4.1f}% 평균 {r.mean()*100:5.2f}% 중앙 {np.median(r)*100:5.2f}% | 평균이익 {r[r>0].mean()*100:5.2f}% 평균손실 {r[r<=0].mean()*100:6.2f}% | 하위1% {np.quantile(r,0.01)*100:6.1f}% -10%↓ {np.mean(r<=-0.10)*100:4.1f}%")
