# 7SMMA 지지 접촉 → 매수, 접촉 구간을 손절선으로 두고 지지받을 때마다 손절선을 올리며 끝까지 보유, 손절선 이탈 시 매도 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
K = ["A 고정 손절(처음 접촉 구간)·끝까지 보유·종가 이탈 시 매도", "B 지지받을 때마다 손절선 상향·끝까지 보유·종가 이탈 시 매도", "C B와 같고 장중 이탈 즉시 매도", "D 20일 뒤 무조건 매도(기준)"]
def run(tf, CAP, HOLD):
    R = {k: [] for k in K}; HD = {k: [] for k in K}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                if len(x) < 300: continue
            except Exception: continue
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; yr = x.index.year.values; n = len(c); sm = smma(c); age = 0; busy = -1
            for j in range(30, n-HOLD-2):
                age = age+1 if c[j-1] > sm[j-1] else 0
                if j <= busy or not (age >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j]) or o[j+1] <= l[j]: continue
                e = o[j+1]*(1+FEE); end = min(n-2, j+CAP)
                def sim(mode):
                    st = l[j]
                    for q in range(j+1, end+1):
                        if mode == 2 and l[q] <= st: return min(o[q], st)*(1-FEE)/e-1, q-j
                        if mode in (0, 1) and c[q] < st: return o[q+1]*(1-FEE)/e-1, q+1-j
                        if mode >= 1 and l[q] <= sm[q]*1.01 and c[q] > sm[q] and sm[q] > sm[q-3]: st = max(st, l[q])
                    return c[end]*(1-FEE)/e-1, end-j
                for mi, k in enumerate(K[:3]):
                    r, hd = sim(mi); R[k].append((r, yr[j])); HD[k].append(hd)
                R[K[3]].append((c[j+1+HOLD]*(1-FEE)/e-1, yr[j])); HD[K[3]].append(HOLD)
                busy = j+3
    return R, HD
for tf, CAP, HOLD, nm, unit in (("d", 500, 20, "일봉 (최대 500일 보유)", "일"), ("w", 150, 13, "주봉 (최대 150주 보유)", "주")):
    R, HD = run(tf, CAP, HOLD); print(f"\n==== {nm} ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k in K:
            a = np.array(R[k]); m = a[:, 1] >= lo; r = a[m, 0]; hd = np.array(HD[k])[m]
            print(f"  {k[:46]:46s} n={len(r):6d} | 승률 {(r>0).mean()*100:4.1f}% 평균 {r.mean()*100:6.2f}% 중앙 {np.median(r)*100:6.2f}% | 평균이익 {r[r>0].mean()*100:6.2f}% 평균손실 {r[r<=0].mean()*100:6.2f}% | 하위1% {np.quantile(r,0.01)*100:6.1f}% | 보유 중앙 {np.median(hd):.0f}{unit}")
