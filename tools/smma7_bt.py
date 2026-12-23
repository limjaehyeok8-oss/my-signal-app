# 7 SMMA(스무딩 이동평균) 지지/이탈이 정말 의미 있나 (일봉·주봉 · 정보 제공용)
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
NM = ["아무 날(기준)", "7SMMA 위에 있는 날", "7SMMA 아래에 있는 날", "지지: 7SMMA 터치(저가≤선+1%)했지만 종가는 위 (상승 중·10일↑ 위)", "이탈: 10일 이상 위에 있다가 처음 종가가 아래로", "이탈 후 다음 날도 아래 마감", "지지 후 다음 날 양봉"]
def run(tf, HS, thr):
    G = {(k, h): [] for k in NM for h in HS}; Y = {(k, h): [] for k in NM for h in HS}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                n = len(x)
                if n < (400 if tf == "d" else 150): continue
            except Exception: continue
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; yr = x.index.year.values; sm = smma(c)
            above = np.zeros(n, int)
            for j in range(1, n): above[j] = above[j-1]+1 if c[j] > sm[j] else 0
            mh = max(HS); lastd = -99; lastu = -99
            for j in range(30, n-mh-2):
                e = o[j+1]; add = [NM[0], NM[1] if c[j] > sm[j] else NM[2]]
                rising = sm[j] > sm[j-3]
                if above[j] >= 10 and rising and l[j] <= sm[j]*1.01 and c[j] > sm[j] and j-lastu >= 3: add.append(NM[3]); lastu = j
                if above[j-1] >= 10 and c[j] < sm[j] and j-lastd >= 3:
                    add.append(NM[4]); lastd = j
                    if c[j+1] < sm[j+1]: add.append(NM[5])
                if above[j-1] >= 10 and rising and l[j-1] <= sm[j-1]*1.01 and c[j-1] > sm[j-1] and c[j] > o[j]: pass
                for k in add:
                    for hh in HS: G[(k, hh)].append((c[j+hh]/e-1, float(l[j+1:j+hh+1].min()/e-1 <= -thr[hh]))); Y[(k, hh)].append(yr[j])
    return G, Y
for tf, HS, thr, nm in (("d", (5, 20), {5: .05, 20: .10}, "일봉"), ("w", (4, 13), {4: .07, 13: .12}, "주봉")):
    G, Y = run(tf, HS, thr)
    for era, lo in (("전체 기간", 0), ("2015년 이후", 2015)):
        print(f"\n[{nm} · {era}] 128개 종목 · 진입=다음 봉 시가")
        for k in NM[:6]:
            parts = []
            for hh in HS:
                a = np.array(G[(k, hh)]); y = np.array(Y[(k, hh)])
                if len(a) == 0: continue
                a = a[y >= lo]
                if len(a) < 100: parts.append(f"{hh}봉 n={len(a)}(적음)"); continue
                parts.append(f"{hh}봉 뒤 오른 {(a[:,0]>0).mean()*100:4.1f}% 중앙 {np.median(a[:,0])*100:5.2f}% 중간하락(-{thr[hh]*100:.0f}%) {a[:,1].mean()*100:4.1f}% (n={len(a)})")
            print(f"  {k[:44]:44s} " + " | ".join(parts))
