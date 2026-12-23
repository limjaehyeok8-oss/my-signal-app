# 7SMMA 이탈 횟수별(첫 이탈/두번째/세번째+) 이후 하락 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
KEYS = ["기준(아무 날)", "첫 이탈(10봉↑ 위에 있다가)", "두번째 이탈", "세번째 이후 이탈"]
def run(tf, H, CH):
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
            c = x["Close"].values; yr = x.index.year.values; n = len(c); sm = smma(c)
            age = 0; k = 0; lastbrk = -999
            for j in range(40, n-H-1):
                if np.isnan(sm[j]): continue
                seg = c[j+1:j+H+1]/c[j]-1; rec = (c[j+H]/c[j]-1, seg.min() <= -0.10, seg.min() <= -0.05, yr[j])
                if j % 5 == 0: S[KEYS[0]].append(rec)
                brk = c[j] < sm[j] and c[j-1] >= sm[j-1]
                if brk:
                    if j-lastbrk > CH: k = 0
                    if k == 0 and age >= 10: S[KEYS[1]].append(rec); k = 1; lastbrk = j
                    elif k >= 1 and j-lastbrk <= CH:
                        S[KEYS[2] if k == 1 else KEYS[3]].append(rec); k += 1; lastbrk = j
                    age = 0
                age = age+1 if c[j] > sm[j] else age if c[j] > sm[j] else 0 if c[j] < sm[j] and not brk else age
                if c[j] > sm[j] and not brk: pass
    return S
for tf, H, CH, nm in (("d", 20, 25, "일봉 · 20일 뒤 · 같은 흐름은 25봉 안 재이탈"), ("w", 13, 13, "주봉 · 13주 뒤 · 13주 안 재이탈")):
    S = run(tf, H, CH); print(f"\n==== {nm} ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in S.items():
            a = np.array(v, dtype=float); a = a[a[:, 3] >= lo] if len(a) else a
            if len(a) < 50: print(f"  {k:30s} n={len(a)}(적음)"); continue
            r = a[:, 0]; print(f"  {k:30s} n={len(a):6d} | 내림 {(r<0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% | 중간 -5%↓ {a[:,2].mean()*100:4.1f}% -10%↓ {a[:,1].mean()*100:4.1f}%")
