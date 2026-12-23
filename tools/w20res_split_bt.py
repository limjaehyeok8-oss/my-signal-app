# 주봉 20선 저항 신호를 조건별로 쪼개 보기 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = 13
KEYS = ["기준(아무 주)", "저항 신호 전체", "20선 하락 중(4주 전보다 낮음)", "20선 상승 중", "직전 8주 안에 20선 위에 있었음(이탈 후 되돌림)", "계속 아래에 있었음(8주 내내)", "20선 하락 중 + 이탈 후 되돌림", "신호 주 음봉이 큼(-4%↓)", "S&P500 200일선 아래(약세장)"]
S = {k: [] for k in KEYS}
sp = yf.download("^GSPC", period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze()
spw = sp.resample("W-FRI").last(); regw = (spw < spw.rolling(40).mean())
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open", "High", "Low", "Close"]).resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            if len(x) < 150: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; n = len(c); idx = x.index
        ma = pd.Series(c).rolling(20).mean().values; rg = regw.reindex(idx).values; last = -99
        for j in range(60, n-H-1):
            e = o[j+1]; seg = l[j+1:j+H+1]/e-1; rec = (c[j+H]/e-1, seg.min() <= -0.10, seg.min() <= -0.20)
            if j % 4 == 0: S[KEYS[0]].append(rec)
            if not (h[j] >= ma[j] and c[j] < ma[j] and (c[j-6:j] < ma[j-6:j]).sum() >= 5 and c[j] < o[j]) or j-last < 3: continue
            last = j; S[KEYS[1]].append(rec)
            down = ma[j] < ma[j-4]; was_above = (c[j-8:j] > ma[j-8:j]).any(); allbelow = (c[j-8:j] < ma[j-8:j]).all()
            (S[KEYS[2]] if down else S[KEYS[3]]).append(rec)
            if was_above: S[KEYS[4]].append(rec)
            if allbelow: S[KEYS[5]].append(rec)
            if down and was_above: S[KEYS[6]].append(rec)
            if c[j]/o[j]-1 <= -0.04: S[KEYS[7]].append(rec)
            if rg[j] == True: S[KEYS[8]].append(rec)
print("주봉 20선 저항 신호 · 13주 뒤 (입장: 다음 주 시가)")
for k, v in S.items():
    a = np.array(v, dtype=float)
    if len(a) < 40: print(f"  {k:34s} n={len(a)}(적음)"); continue
    r = a[:, 0]; print(f"  {k:34s} n={len(a):6d} | 내림 {(r<0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% | 중간 -10%↓ {a[:,1].mean()*100:4.1f}% -20%↓ {a[:,2].mean()*100:4.1f}%")
