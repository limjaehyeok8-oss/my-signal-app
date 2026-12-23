# 20이평선 지지받고 오르다 처음 이탈했을 때 이후 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
KEYS = ["기준(아무 날)", "20선 첫 이탈(상승 중이던 20선)", "…지지받고 오른 이력 있음(최근 30봉 내 터치 후 반등)", "…지지 이력 없음", "…이탈 다음 봉도 20선 아래(확인)", "…이탈이 장대음봉(-3%↓/주 -6%↓)"]
def run(tf, H, BIG):
    S = {k: [] for k in KEYS}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"High": "max", "Low": "min", "Close": "last"}).dropna()
                if len(x) < 300: continue
            except Exception: continue
            l, c = x["Low"].values, x["Close"].values; yr = x.index.year.values; n = len(c)
            ma = pd.Series(c).rolling(20).mean().values; last = -99
            for j in range(60, n-H-2):
                rec = lambda k: (c[k+H]/c[k]-1, (c[k+1:k+H+1]/c[k]-1).min() <= -0.10, (c[k+1:k+H+1]/c[k]-1).min() <= -0.05, yr[k])
                if j % 5 == 0: S[KEYS[0]].append(rec(j))
                if not (c[j] < ma[j] and c[j-1] >= ma[j-1] and ma[j-1] > ma[j-6] and all(c[j-8:j] > ma[j-8:j])) or j-last < 5: continue
                last = j; r = rec(j); S[KEYS[1]].append(r)
                sup = any(l[q] <= ma[q]*1.01 and c[q] > ma[q] and c[min(q+3, j-1)] > ma[min(q+3, j-1)] for q in range(j-30, j-1))
                S[KEYS[2] if sup else KEYS[3]].append(r)
                if c[j+1] < ma[j+1]: S[KEYS[4]].append(rec(j+1))
                if c[j]/c[j-1]-1 <= -BIG: S[KEYS[5]].append(r)
    return S
for tf, H, BIG, nm in (("d", 20, 0.03, "일봉 · 20일 뒤"), ("w", 13, 0.06, "주봉 · 13주 뒤")):
    S = run(tf, H, BIG); print(f"\n==== {nm} ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in S.items():
            a = np.array(v, dtype=float); a = a[a[:, 3] >= lo] if len(a) else a
            if len(a) < 50: print(f"  {k:46s} n={len(a)}(적음)"); continue
            r = a[:, 0]; print(f"  {k:46s} n={len(a):6d} | 내림 {(r<0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% | 중간 -10%↓ {a[:,1].mean()*100:4.1f}% -5%↓ {a[:,2].mean()*100:4.1f}%")
