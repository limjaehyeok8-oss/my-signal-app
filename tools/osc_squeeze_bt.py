# 진동폭(캔들 길이·7SMMA 교차) 큰 횡보 뒤 밴드가 조여질 때 방향 (정보 제공용)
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
KEYS = ["기준", "A 진동 큼(교차4회↑·캔들길이 1.3배↑)", "B A + 밴드 조여지는 중", "B + 진폭 1.6배↑", "B → 10봉 저점 이탈(하락 트리거)", "B → 10봉 고점 돌파(상승 트리거)", "진동 작음(교차≤1)+밴드 조여짐"]
def run(tf, W, H):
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
            h, l, c = x["High"].values, x["Low"].values, x["Close"].values; yr = x.index.year.values; n = len(c)
            sm = smma(c); rg = (h-l)/c; med = pd.Series(rg).rolling(120).median().shift(W).values
            s = pd.Series(c); mid = s.rolling(20).mean().values; sd = s.rolling(20).std().values; bw = 4*sd/mid
            last = -99
            for j in range(130, n-H-1):
                if np.isnan(sm[j]) or np.isnan(med[j]) or np.isnan(bw[j-W]): continue
                fwd = c[j+H]/c[j]-1; seg = c[j+1:j+H+1]/c[j]-1; rec = (fwd, seg.min() <= -0.10, seg.max() >= 0.10, yr[j])
                if j % 5 == 0: S["기준"].append(rec)
                a = j-W+1; side = c[a:j+1] > sm[a:j+1]; cross = int(np.sum(side[1:] != side[:-1])); ratio = rg[a:j+1].mean()/med[j] if med[j] > 0 else 0
                narrow = bw[j] < 0.8*bw[j-W]
                if cross <= 1 and narrow and j % 3 == 0: S["진동 작음(교차≤1)+밴드 조여짐"].append(rec)
                if cross >= 4 and ratio >= 1.3 and j-last >= W:
                    S[KEYS[1]].append(rec)
                    if narrow:
                        S[KEYS[2]].append(rec); last = j
                        if ratio >= 1.6: S[KEYS[3]].append(rec)
                if cross >= 4 and ratio >= 1.3 and narrow:
                    if c[j] < c[j-W:j].min(): S[KEYS[4]].append(rec)
                    if c[j] > c[j-W:j].max(): S[KEYS[5]].append(rec)
    return S
for tf, W, H, nm in (("d", 10, 20, "일봉 · 10봉 · 20일 뒤"), ("w", 8, 13, "주봉 · 8봉 · 13주 뒤")):
    S = run(tf, W, H); print(f"\n==== {nm} ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in S.items():
            a = np.array(v, dtype=float); a = a[a[:, 3] >= lo] if len(a) else a
            if len(a) < 50: print(f"  {k:40s} n={len(a)}(적음)"); continue
            r = a[:, 0]; print(f"  {k:40s} n={len(a):6d} | 오름 {(r>0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% 평균 {r.mean()*100:5.2f}% | -10%↓ {a[:,1].mean()*100:4.1f}% +10%↑ {a[:,2].mean()*100:4.1f}%")
