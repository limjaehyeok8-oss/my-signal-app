# 20선 기울기 매수 신호를 '중기(50일선) 추세' 별로 나눠 비교 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
R = {}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","Close"]); x = x[x.index.year >= 1995]
            if len(x) < 500: continue
        except Exception: continue
        o = x["Open"].values; c = x["Close"].values; n = len(c)
        s = pd.Series(c); m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
        sl20 = np.full(n, np.nan); sl20[24:] = m20[24:]/ (pd.Series(c).shift(5).rolling(20).mean().values[24:]) * 100 - 100
        j = 225
        while j < n-2:
            buy = sl20[j] >= 1 and sl20[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]
            if not buy: j += 1; continue
            sl50 = (m50[j]/m50[j-20]-1)*100
            mid = "상승" if (c[j] > m50[j] and sl50 > 1.5) else "하락" if (c[j] < m50[j] and sl50 < -1.5) else "횡보"
            e = j+1; px0 = o[e]; k = e
            while k < n-1 and not (sl20[k] < 0): k += 1
            ex = min(k+1, n-1); px1 = o[ex] if k < n-1 else c[-1]
            r = (px1/px0*(1-FEE)*(1-FEE)-1)*100
            dd = (c[e:ex+1].min()/px0-1)*100
            R.setdefault(mid, []).append((r, dd, ex-e)); j = max(ex, j+1)
print("20선 기울기 매수 신호 (200일선 위·우상향) → 20선 기울기 마이너스 되면 매도, 128종목 전체 기간")
for k in ("상승", "횡보", "하락"):
    a = np.array(R.get(k, [(0,0,0)])); r = a[:,0]
    print("중기(50일선) %s n=%5d | 승률 %.1f%% 평균 %+.2f%% 중앙 %+.2f%% 평균보유 %.0f일 | 보유 중 -10%%↓ %.0f%% | 이긴 평균 %+.1f%% 진 평균 %+.1f%%" % (k, len(a), (r>0).mean()*100, r.mean(), np.median(r), a[:,2].mean(), (a[:,1]<=-10).mean()*100, r[r>0].mean() if (r>0).any() else 0, r[r<=0].mean() if (r<=0).any() else 0))
