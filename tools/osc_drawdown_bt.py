# [낙폭 분포] 진동폭(캔들 길이·7SMMA 교차) 큰 횡보 뒤 밴드가 조여질 때 방향 (정보 제공용)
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

H, W = 20, 10
E, BASE = [], []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["High","Low","Close"])
            if len(x) < 300: continue
        except Exception: continue
        h, l, c = x["High"].values, x["Low"].values, x["Close"].values; n = len(c)
        sm = smma(c); rg = (h-l)/c; med = pd.Series(rg).rolling(120).median().shift(W).values
        s_ = pd.Series(c); mid = s_.rolling(20).mean().values; sd = s_.rolling(20).std().values; bw = 4*sd/mid
        last = -99
        for j in range(130, n-H-1):
            if np.isnan(sm[j]) or np.isnan(med[j]) or np.isnan(bw[j-W]): continue
            dd = (c[j+1:j+H+1].min()/c[j]-1)*100
            if j % 5 == 0: BASE.append(dd)
            a = j-W+1; side = c[a:j+1] > sm[a:j+1]; cross = int(np.sum(side[1:] != side[:-1])); ratio = rg[a:j+1].mean()/med[j] if med[j] > 0 else 0
            if cross >= 4 and ratio >= 1.3 and bw[j] < 0.8*bw[j-W] and j-last >= W:
                last = j; E.append(dd)
for nm, v in (("신호 후 20일", E), ("아무 날(기준)", BASE)):
    a = np.array(v)
    print("%-14s n=%6d | 20일 안 최저 종가 낙폭: 중앙 %.1f%% · 하위25%% %.1f%% · 하위10%% %.1f%% · 하위1%% %.1f%% | -5%%↓ %.0f%% · -10%%↓ %.0f%% · -15%%↓ %.0f%% · -20%%↓ %.0f%%" % (nm, len(a), np.median(a), np.percentile(a,25), np.percentile(a,10), np.percentile(a,1), (a<=-5).mean()*100, (a<=-10).mean()*100, (a<=-15).mean()*100, (a<=-20).mean()*100))
