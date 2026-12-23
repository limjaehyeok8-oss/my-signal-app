# 일봉 20이평선에 저항 받고 내려오면 그 뒤 오를 확률 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
HS = (5, 20)
names = ["전체(아무 날)", "20선 아래에 있는 날(기준)", "저항 받음: 20선 터치 후 아래 마감(음봉)", "저항+20선 내림", "저항+20선 오름", "저항 받고 다음 날도 음봉", "저항 받고 200일선 위(큰 추세 상승)", "저항 받고 200일선 아래(큰 추세 하락)"]
G = {(k, h): [] for k in names for h in HS}; Y = {(k, h): [] for k in names for h in HS}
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
        ma = pd.Series(c).rolling(20).mean().values; m2 = pd.Series(c).rolling(200).mean().values
        last = -99
        for j in range(210, n-22):
            e = o[j+1]
            add = ["전체(아무 날)"]
            if c[j] < ma[j]: add.append("20선 아래에 있는 날(기준)")
            res = h[j] >= ma[j] and c[j] < ma[j] and (c[j-5:j] < ma[j-5:j]).sum() >= 4 and c[j] < o[j]
            if res and j - last >= 3:
                last = j; add.append("저항 받음: 20선 터치 후 아래 마감(음봉)")
                add.append("저항+20선 내림" if ma[j] < ma[j-5] else "저항+20선 오름")
                if c[j+1] < o[j+1]: add.append("저항 받고 다음 날도 음봉")
                add.append("저항 받고 200일선 위(큰 추세 상승)" if c[j] > m2[j] else "저항 받고 200일선 아래(큰 추세 하락)")
            for k in add:
                for hh in HS:
                    if j+hh+1 >= n: continue
                    G[(k, hh)].append((c[j+hh]/e-1, float(l[j+1:j+hh+1].min()/e-1 <= (-0.05 if hh == 5 else -0.10)))); Y[(k, hh)].append(yr[j])
for era, lo in (("전체 기간", 0), ("2015년 이후", 2015)):
    print(f"\n[{era}] 128개 종목 일봉 · 진입=다음 날 시가")
    for k in names:
        parts = []
        for hh in HS:
            a = np.array(G[(k, hh)]); y = np.array(Y[(k, hh)])
            if len(a) == 0: continue
            a = a[y >= lo]
            if len(a) < 100: parts.append(f"{hh}일 n={len(a)}(적음)"); continue
            parts.append(f"{hh}일 뒤 오른 {(a[:,0]>0).mean()*100:4.1f}% 중앙 {np.median(a[:,0])*100:5.2f}% 중간하락 {a[:,1].mean()*100:4.1f}% (n={len(a)})")
        print(f"  {k:38s} " + " | ".join(parts))
