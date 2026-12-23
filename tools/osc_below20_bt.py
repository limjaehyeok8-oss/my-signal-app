# [20선 아래 조건] 진동폭(캔들 길이·7SMMA 교차) 큰 횡보 뒤 밴드가 조여질 때 방향 (정보 제공용)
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
S = {}
def add(k, r, dd): S.setdefault(k, []).append((r, dd))
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["High","Low","Close"]); x = x[x.index.year >= 1990]
            if len(x) < 300: continue
        except Exception: continue
        h, l, c = x["High"].values, x["Low"].values, x["Close"].values; n = len(c)
        sm = smma(c); rg = (h-l)/c; med = pd.Series(rg).rolling(120).median().shift(W).values
        s_ = pd.Series(c); mid = s_.rolling(20).mean().values; sd = s_.rolling(20).std().values; bw = 4*sd/mid
        last = {}
        for j in range(130, n-H-1):
            if np.isnan(sm[j]) or np.isnan(med[j]) or np.isnan(bw[j-W]) or np.isnan(mid[j]): continue
            r = (c[j+H]/c[j]-1)*100; dd = (c[j+1:j+H+1].min()/c[j]-1)*100
            if j % 5 == 0: add("평소(아무 날)", r, dd)
            a = j-W+1; side = c[a:j+1] > sm[a:j+1]; cross = int(np.sum(side[1:] != side[:-1])); ratio = rg[a:j+1].mean()/med[j] if med[j] > 0 else 0
            if not (cross >= 4 and ratio >= 1.3 and bw[j] < 0.8*bw[j-W]): continue
            below = int((c[a:j+1] < mid[a:j+1]).sum())
            tests = {"A 진동+수축 (기존)": True,
                     "B A + 오늘 종가가 20선 아래": c[j] < mid[j],
                     "C A + 최근 10봉 중 7봉↑ 20선 아래": below >= 7,
                     "D C + 오늘도 20선 아래": below >= 7 and c[j] < mid[j],
                     "E D + 최근 10봉 고가가 20선 닿았다 밀림": below >= 7 and c[j] < mid[j] and (h[a:j+1] >= mid[a:j+1]).any(),
                     "F A + 20선 위 (반대)": c[j] > mid[j] and below <= 3}
            for k, ok in tests.items():
                if ok and j-last.get(k, -99) >= W: last[k] = j; add(k, r, dd)
print("진동+볼밴 수축 신호 뒤 20일 (종가 기준)")
for k in sorted(S):
    a = np.array(S[k]); r, dd = a[:,0], a[:,1]
    print("%-34s n=%6d | 오름 %.1f%% 중앙 %+.2f%% 평균 %+.2f%% | 20일 안 -5%%↓ %.0f%% -10%%↓ %.0f%% -20%%↓ %.0f%% | 중앙 낙폭 %.1f%%" % (k, len(r), (r>0).mean()*100, np.median(r), r.mean(), (dd<=-5).mean()*100, (dd<=-10).mean()*100, (dd<=-20).mean()*100, np.median(dd)))
