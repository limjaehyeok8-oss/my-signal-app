# 시장 국면(S&P500 200일선 위/아래)별 7SMMA 이탈·지지 이후 (정보 제공용)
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
sp = yf.download("^GSPC", period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze()
reg = (sp < sp.rolling(200).mean()).astype(float); reg[sp.rolling(200).mean().isna()] = np.nan
KEYS = ["기준", "7SMMA 첫 이탈", "7SMMA 지지 터치"]; H = 20
S = {(k, r): [] for k in KEYS for r in ("강세장", "약세장")}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Low", "Close"])
            if len(x) < 400: continue
        except Exception: continue
        l, c = x["Low"].values, x["Close"].values; idx = x.index; n = len(c); sm = smma(c)
        rg = reg.reindex(idx).values; age = 0; last = -99
        for j in range(30, n-H-1):
            age = age+1 if c[j-1] > sm[j-1] else 0
            if np.isnan(rg[j]) or np.isnan(sm[j]): continue
            nm = "약세장" if rg[j] == 1 else "강세장"; seg = c[j+1:j+H+1]/c[j]-1; rec = (c[j+H]/c[j]-1, seg.min() <= -0.10, seg.min() <= -0.05)
            if j % 5 == 0: S[("기준", nm)].append(rec)
            if age >= 10 and c[j] < sm[j] and j-last >= 5: S[("7SMMA 첫 이탈", nm)].append(rec); last = j
            if age >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j] and j-last >= 5: S[("7SMMA 지지 터치", nm)].append(rec); last = j
print("국면 = S&P500이 200일선 아래면 약세장 · 일봉 · 20일 뒤")
for (k, nm), v in S.items():
    a = np.array(v, dtype=float)
    if len(a) < 50: print(k, nm, "n", len(a)); continue
    r = a[:, 0]; print(f"  [{nm}] {k:12s} n={len(a):6d} | 오름 {(r>0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% 평균 {r.mean()*100:5.2f}% | -5%↓ {a[:,2].mean()*100:4.1f}% -10%↓ {a[:,1].mean()*100:4.1f}%")
# 연도별 약세 대표 구간
for nm, a_, b_ in (("2000-2002 닷컴", "2000-03-01", "2002-10-31"), ("2008 금융위기", "2008-01-01", "2009-03-31"), ("2022 긴축", "2022-01-01", "2022-12-31")):
    for k in ("기준", "7SMMA 첫 이탈"):
        pass
