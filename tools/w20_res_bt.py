# 주봉 20이평선에 저항 받고 내려오면 정말 하락이 이어지나 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = 13
G = {k: [] for k in ["전체(아무 주)", "20선 아래에 있는 주(기준)", "저항 받음: 20선 터치 후 아래 마감", "저항+20선 내림(하락 기울기)", "저항+20선 오름(상승 기울기)", "저항 후 다음 주도 음봉"]}
yrs = {k: [] for k in G}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
            w = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            if len(w) < 150: continue
        except Exception: continue
        o, h, l, c = [w[k].values for k in ("Open", "High", "Low", "Close")]; n = len(c); yr = w.index.year.values
        ma = pd.Series(c).rolling(20).mean().values
        for j in range(30, n-H-1):
            e = o[j+1]; ret = c[j+H]/e-1; dip = float(l[j+1:j+H+1].min()/e-1 <= -0.10); nl = float(l[j+1:j+H+1].min() < l[j-12:j+1].min()); r = (ret, dip, nl)
            G["전체(아무 주)"].append(r); yrs["전체(아무 주)"].append(yr[j])
            if c[j] < ma[j]: G["20선 아래에 있는 주(기준)"].append(r); yrs["20선 아래에 있는 주(기준)"].append(yr[j])
            below = (c[j-6:j] < ma[j-6:j]).sum() >= 5
            if h[j] >= ma[j] and c[j] < ma[j] and below and c[j] < o[j]:
                for k in ["저항 받음: 20선 터치 후 아래 마감"]: G[k].append(r); yrs[k].append(yr[j])
                sl = ma[j]/ma[j-4]-1
                k2 = "저항+20선 내림(하락 기울기)" if sl < 0 else "저항+20선 오름(상승 기울기)"; G[k2].append(r); yrs[k2].append(yr[j])
                if c[j+1] < o[j+1]: G["저항 후 다음 주도 음봉"].append((c[j+1+H-1]/o[j+2]-1 if j+H+1 < n else np.nan, float(l[j+2:j+H+2].min()/o[j+2]-1 <= -0.10) if j+H+1 < n else np.nan, float(l[j+2:j+H+2].min() < l[j-11:j+2].min()) if j+H+1 < n else np.nan)); yrs["저항 후 다음 주도 음봉"].append(yr[j])
def stat(a):
    a = np.array(a, float); a = a[~np.isnan(a).any(1)]
    return f"n={len(a):6d} | 13주 뒤 내린 {(a[:,0]<0).mean()*100:4.1f}% 평균 {a[:,0].mean()*100:5.2f}% 중앙 {np.median(a[:,0])*100:5.2f}% | 중간 -10%↓ {a[:,1].mean()*100:4.1f}% | 최근 13주 저점 이탈 {a[:,2].mean()*100:4.1f}%"
for era, lo in (("전체 기간", 0), ("2015년 이후", 2015)):
    print(f"\n[{era}] 128개 종목 주봉, 진입=다음 주 시가, 13주 뒤")
    for k, v in G.items():
        a = np.array(v, float); y = np.array(yrs[k])
        if len(a) == 0: continue
        a = a[y[:len(a)] >= lo] if len(y) == len(a) else a
        if len(a) < 50: print(f"  {k:34s} n={len(a)} (적음)"); continue
        print(f"  {k:34s} {stat(a)}")
