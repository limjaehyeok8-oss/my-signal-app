# 7SMMA 지지 터치 후 결과를 시장 상태(S&P500 200일선 위/아래)별로 (정보 제공용)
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
sp = yf.download("^GSPC", period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze()
bull = (sp > sp.rolling(200).mean())
R = {}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 1990]
            if len(x) < 400: continue
        except Exception: continue
        l, c = x["Low"].values, x["Close"].values; n = len(c); sm = smma(c)
        bl = bull.reindex(x.index, method="ffill").fillna(False).values
        age = 0; last = -99
        for j in range(30, n-25):
            if np.isnan(sm[j]): continue
            if c[j] > sm[j]: age += 1
            else: age = 0
            if not (age >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j] and j-last >= 5): continue
            last = j
            held = None
            for q in range(j+1, j+21):
                if c[q] < sm[q]: held = False; break
            if held is None: held = True
            r20 = (c[j+20]/c[j]-1)*100
            mn = (c[j+1:j+21].min()/c[j]-1)*100
            k = "상승장(S&P 200일선 위)" if bl[j] else "하락장(200일선 아래)"
            R.setdefault(k, []).append((held, r20, mn))
print("7SMMA 지지 터치(10일↑ 위 · 오르는 중) 뒤 20일")
for k, v in sorted(R.items()):
    a = np.array(v, float)
    print("%-22s n=%5d | 20일간 종가가 7SMMA 아래로 안 내려감 %.1f%% | 20일 뒤 상승 %.1f%% 평균 %+.2f%% | -10%%↓ %.1f%%" % (k, len(a), a[:,0].mean()*100, (a[:,1]>0).mean()*100, a[:,1].mean(), (a[:,2]<=-10).mean()*100))
