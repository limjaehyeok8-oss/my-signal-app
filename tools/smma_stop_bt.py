# 7SMMA 지지 터치 매수 + 손절=7SMMA 종가 이탈 (정보 제공용) / 반대: 7SMMA 아래서 저항 후 하락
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
def run(tf, HOLD):
    R = {"지지 터치 매수·손절=7SMMA 종가 이탈": [], "지지 터치 매수·손절 없이 보유": [], "지지 터치 매수·손절=7SMMA 아래 3%": [], "저항 후 하락(아래서 터치 후 마감 아래) → 그 뒤 하락 비율": []}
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
            sm = smma(c); last = -99; lastb = -99
            for j in range(30, n-HOLD-2):
                if np.isnan(sm[j]): continue
                up = all(c[j-10:j] > sm[j-10:j]) and sm[j] > sm[j-3]
                if up and l[j] <= sm[j]*1.005 and c[j] > sm[j] and j-last >= 5:
                    last = j; e = o[j+1]*(1+FEE)
                    def ex(mode):
                        for q in range(j+1, j+1+HOLD):
                            if mode == 1 and c[q] < sm[q]: return o[q+1]*(1-FEE)/e-1
                            if mode == 3 and c[q] < sm[q]*0.97: return o[q+1]*(1-FEE)/e-1
                        return c[j+1+HOLD]*(1-FEE)/e-1
                    R["지지 터치 매수·손절=7SMMA 종가 이탈"].append((ex(1), yr[j])); R["지지 터치 매수·손절 없이 보유"].append((ex(0), yr[j])); R["지지 터치 매수·손절=7SMMA 아래 3%"].append((ex(3), yr[j]))
                dn = all(c[j-10:j] < sm[j-10:j]) and sm[j] < sm[j-3]
                if dn and h[j] >= sm[j]*0.995 and c[j] < sm[j] and j-lastb >= 5:
                    lastb = j; R["저항 후 하락(아래서 터치 후 마감 아래) → 그 뒤 하락 비율"].append((float(c[j+HOLD] < c[j]), yr[j]))
    return R
for tf, HOLD, nm in (("d", 20, "일봉 · 최대 20일"), ("w", 13, "주봉 · 최대 13주")):
    R = run(tf, HOLD); print(f"\n==== {nm} ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in R.items():
            a = np.array(v); a = a[a[:, 1] >= lo]
            if len(a) < 50: print(f"  {k} n={len(a)}"); continue
            r = a[:, 0]
            if k.startswith("저항"): print(f"  {k:44s} n={len(a):6d} | 하락 {r.mean()*100:4.1f}%"); continue
            print(f"  {k:44s} n={len(a):6d} | 승률 {(r>0).mean()*100:4.1f}% 평균 {r.mean()*100:5.2f}% 중앙 {np.median(r)*100:5.2f}% | 평균이익 {r[r>0].mean()*100:5.1f}% 평균손실 {r[r<=0].mean()*100:5.1f}% | -10%↓ {np.mean(r<=-0.10)*100:4.1f}%")
