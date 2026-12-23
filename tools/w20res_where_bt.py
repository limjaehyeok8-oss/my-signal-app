# 주봉 20선 저항 신호 뒤 13주: 오르는 애들은 어떤 자리인가 (바닥권? 20선 기울기?) (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = 13; R = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x0 = df[t].dropna(subset=["Open","High","Low","Close"])
            x = x0.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
            if len(x) < 150: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); ma = pd.Series(c).rolling(20).mean().values; last = -99
        for j in range(60, n-H-1):
            if not (h[j] >= ma[j] and c[j] < ma[j] and (c[j-6:j] < ma[j-6:j]).sum() >= 5 and c[j] < o[j]) or j-last < 3: continue
            last = j; e = o[j+1]
            hi52 = h[j-51:j+1].max(); lo52 = l[j-51:j+1].min()
            R.append(((c[j+H]/e-1)*100, (l[j+1:j+H+1].min()/e-1)*100, (c[j]/hi52-1)*100, (c[j]-lo52)/(hi52-lo52+1e-9)*100, (ma[j]/ma[j-4]-1)*100))
a = np.array(R); r, dd, fromhi, pos, slope = a.T
def show(name, m):
    q = r[m]
    if len(q) < 30: return
    print("%-34s n=%5d | 13주 뒤 오름 %.1f%% 중앙 %+.1f%% | +20%%↑ %.0f%% | 중간 -10%%↓ %.0f%%" % (name, len(q), (q>0).mean()*100, np.median(q), (q>=20).mean()*100, (dd[m]<=-10).mean()*100))
print("주봉 20선 저항 신호 (128종목) — 신호 자리별 13주 뒤"); show("전체", r == r)
for lo_, hi_ in ((-5,0.1),(-15,-5),(-30,-15),(-50,-30),(-100,-50)): show("52주 고점 대비 %d~%d%%" % (lo_, min(hi_,0)), (fromhi>lo_)&(fromhi<=hi_))
for lo_, hi_ in ((0,20),(20,40),(40,60),(60,80),(80,101)): show("52주 범위 위치 %d~%d%% (0=바닥)" % (lo_, hi_), (pos>=lo_)&(pos<hi_))
show("20선 내리는 중(4주 -2%↓)", slope < -2); show("20선 평평(±2%)", abs(slope) <= 2); show("20선 오르는 중(4주 +2%↑)", slope > 2)
