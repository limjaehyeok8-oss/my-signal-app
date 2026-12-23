# 20일선 돌파 뒤 '박스(횡보하며 20선 지지)'가 만들어지면 그 뒤가 더 나은가 (일봉 · 정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
K = 10; H = 20
def stat(a): 
    a = np.array(a)
    return f"n={len(a):5d} | 20일 뒤 오른 {(a[:,0]>0).mean()*100:4.1f}% 평균 {a[:,0].mean()*100:5.2f}% 중앙 {np.median(a[:,0])*100:5.2f}% | -8%↓ {(a[:,1]).mean()*100:4.1f}%"
G = {k: [] for k in ["A 박스+20선 지지(종가 안 깸·범위 8%↓)", "A2 박스+지지 중 20선 터치 있었음", "B 곧장 위로(박스 아님·종가 안 깸)", "C 20선 아래로 마감(돌파 실패)", "기준(아무 날)"]}
era = {k: [] for k in G}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open", "High", "Low", "Close"]); n = len(x)
            if n < 400: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; yr = x.index.year.values
        ma = pd.Series(c).rolling(20).mean().values; m50 = pd.Series(c).rolling(200).mean().values
        def fw(j):
            e = o[j+1]; return (c[j+H]/e-1, float(l[j+1:j+H+1].min()/e-1 <= -0.08))
        for j in range(210, n-K-H-2, 5):
            r = fw(j+K); G["기준(아무 날)"].append(r); era["기준(아무 날)"].append(yr[j])
        last = -99
        for j in range(210, n-K-H-2):
            if not (c[j] > ma[j] and c[j-1] <= ma[j-1] and (c[j-6:j] < ma[j-6:j]).sum() >= 3): continue
            if j - last < K: continue
            last = j; s = slice(j+1, j+K+1)
            hi = h[s].max(); lo = l[s].min(); rngp = (hi-lo)/c[j]; allabove = (c[s] >= ma[s]).all(); touch = (l[s] <= ma[s]*1.01).any()
            r = fw(j+K)
            if not allabove: k = "C 20선 아래로 마감(돌파 실패)"
            elif rngp <= 0.08:
                k = "A 박스+20선 지지(종가 안 깸·범위 8%↓)"; G[k].append(r); era[k].append(yr[j])
                if touch: k = "A2 박스+지지 중 20선 터치 있었음"
            else: k = "B 곧장 위로(박스 아님·종가 안 깸)"
            G[k].append(r); era[k].append(yr[j])
print("돌파 = 종가가 20일선 위로 올라선 날(직전 6일 중 3일 이상 아래). 이후 10거래일을 보고 분류, 11일째 시가에 진입했다고 보고 20일 뒤 성적. 128개 종목\n")
for k, v in G.items():
    if len(v) < 50: print(k, "n", len(v)); continue
    print(f"{k:34s} {stat(v)}")
print("\n[2015년 이후만]")
for k, v in G.items():
    a = np.array(v); e = np.array(era[k])
    if len(a) == 0: continue
    a = a[e >= 2015]
    if len(a) < 50: continue
    print(f"{k:34s} {stat(a)}")
