# 볼밴 수축 + 7SMMA/중단선 돌파(또는 이탈) 반복 실패 뒤 방향 (정보 제공용)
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
def run(tf, W, H, PW):
    S = {k: [] for k in ("기준", "약세:수축+위로 돌파실패(상태)", "약세:위 실패 + 10봉 저점 이탈(트리거)", "강세:수축+아래로 이탈실패(상태)", "강세:아래 실패 + 10봉 고점 돌파(트리거)")}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                n = len(x)
                if n < 300: continue
            except Exception: continue
            h, l, c = x["High"].values, x["Low"].values, x["Close"].values; yr = x.index.year.values
            sm = smma(c); s = pd.Series(c); mid = s.rolling(20).mean().values; sd = s.rolling(20).std().values
            bw = pd.Series(4*sd/mid); pr = bw.rolling(PW).rank(pct=True).values
            last = -99
            for j in range(PW, n-H-1, 1):
                if np.isnan(sm[j]) or np.isnan(pr[j]): continue
                fwd = c[j+H]/c[j]-1; seg = c[j+1:j+H+1]/c[j]-1
                rec = (fwd, seg.min() <= -0.10, seg.max() >= 0.10, yr[j])
                if j % 5 == 0: S["기준"].append(rec)
                if pr[j] > 0.25: continue
                a = j-W+1; ln = np.minimum(mid[a:j+1], sm[a:j+1]); lx = np.maximum(mid[a:j+1], sm[a:j+1])
                fu = np.sum((h[a:j+1] > lx) & (c[a:j+1] < ln)); cu = np.sum(c[a:j+1] > lx)
                fd = np.sum((l[a:j+1] < ln) & (c[a:j+1] > lx)); cd = np.sum(c[a:j+1] < ln)
                bear = fu >= 3 and cu <= 2; bull = fd >= 3 and cd <= 2
                if j-last < W: continue
                if bear:
                    S["약세:수축+위로 돌파실패(상태)"].append(rec)
                    if c[j] < c[j-W:j].min(): S["약세:위 실패 + 10봉 저점 이탈(트리거)"].append(rec); last = j
                if bull:
                    S["강세:수축+아래로 이탈실패(상태)"].append(rec)
                    if c[j] > c[j-W:j].max(): S["강세:아래 실패 + 10봉 고점 돌파(트리거)"].append(rec); last = j
    return S
for tf, W, H, PW, nm in (("d", 10, 20, 120, "일봉 · 10봉 횡보 판정 · 20일 뒤"), ("w", 8, 13, 104, "주봉 · 8주 횡보 판정 · 13주 뒤")):
    S = run(tf, W, H, PW); print(f"\n==== {nm} (수축=밴드폭 하위25%) ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in S.items():
            a = np.array(v, dtype=float); a = a[a[:, 3] >= lo] if len(a) else a
            if len(a) < 50: print(f"  {k:40s} n={len(a)}(적음)"); continue
            r = a[:, 0]; print(f"  {k:40s} n={len(a):6d} | 오름 {(r>0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% 평균 {r.mean()*100:5.2f}% | -10%↓ {a[:,1].mean()*100:4.1f}% +10%↑ {a[:,2].mean()*100:4.1f}%")
