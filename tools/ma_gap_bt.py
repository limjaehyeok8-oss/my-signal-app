# 20이평선 괴리율 구간별 이후 조정 확률 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def run(tf, H, DIP):
    rows = []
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
            c, l = x["Close"].values, x["Low"].values; yr = x.index.year.values; n = len(c)
            ma = pd.Series(c).rolling(20).mean().values
            vol = pd.Series(np.log(c[1:]/c[:-1])).rolling(60).std().values; vol = np.r_[np.nan, vol]
            for j in range(80, n-H-1, 2 if tf == "d" else 1):
                g = c[j]/ma[j]-1; seg = l[j+1:j+H+1]/c[j]-1
                touch = bool((l[j+1:j+H+1] <= ma[j+1:j+H+1]).any())
                rows.append((g, g/vol[j] if vol[j] > 0 else np.nan, c[j+H]/c[j]-1, seg.min() <= -DIP, touch, yr[j]))
    return np.array(rows, dtype=float)
out = {}
for tf, H, DIP, nm in (("d", 10, 0.05, "일봉 · 10일 뒤 · 중간 -5% 기준"), ("w", 4, 0.10, "주봉 · 4주 뒤 · 중간 -10% 기준")):
    A = run(tf, H, DIP); print(f"\n==== {nm} ====")
    res = {}
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        a = A[A[:, 5] >= lo]; print(f"[{era}] (괴리 = 종가가 20이평선보다 몇 % 위인가)")
        edges = [(-9, 0), (0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 999)] if tf == "d" else [(-9, 0), (0, 10), (10, 20), (20, 30), (30, 50), (50, 999)]
        rr = []
        for lo_, hi_ in edges:
            s = a[(a[:, 0]*100 >= lo_) & (a[:, 0]*100 < hi_)]
            if len(s) < 100: continue
            r = s[:, 2]; lab = ("아래" if hi_ == 0 else f"+{lo_}~{hi_}%" if hi_ < 999 else f"+{lo_}%↑")
            row = dict(b=lab, n=int(len(s)), up=round(float((r > 0).mean()*100), 1), med=round(float(np.median(r)*100), 2), dip=round(float(s[:, 3].mean()*100), 1), touch=round(float(s[:, 4].mean()*100), 1)); rr.append(row)
            print(f"  {lab:10s} n={len(s):6d} | 오름 {row['up']:4.1f}% 중앙 {row['med']:5.2f}% | 중간 크게 빠짐 {row['dip']:4.1f}% | 20선까지 되돌림 {row['touch']:4.1f}%")
        # 변동성 보정 괴리(z): 상위 10% vs 나머지
        z = a[~np.isnan(a[:, 1])]; q = np.quantile(z[:, 1], [0.5, 0.9]); top = z[z[:, 1] >= q[1]]; mid = z[(z[:, 1] >= q[0]) & (z[:, 1] < q[1])]; low = z[z[:, 1] < q[0]]
        for nm2, s in (("변동성 보정 괴리 하위50%", low), ("중간", mid), ("상위10%", top)):
            print(f"  [{nm2}] n={len(s)} 오름 {(s[:,2]>0).mean()*100:4.1f}% 중앙 {np.median(s[:,2])*100:5.2f}% 중간 크게 빠짐 {s[:,3].mean()*100:4.1f}% 되돌림 {s[:,4].mean()*100:4.1f}%")
        res[era] = rr
    out[tf] = res
json.dump(out, open("/tmp/gap.json", "w"), ensure_ascii=False)
print("JSON " + json.dumps(out, ensure_ascii=False))
