# [7SMMA 상향 돌파 이후] 진동폭(캔들 길이·7SMMA 교차) 큰 횡보 뒤 밴드가 조여질 때 방향 (정보 제공용)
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
def add(k, e, dd, r): S.setdefault(k, []).append((r, dd))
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
            def put(k, gap=5):
                if j-last.get(k, -99) >= gap: last[k] = j; add(k, 0, dd, r)
            if j % 5 == 0: add("평소(아무 날)", 0, dd, r)
            up = c[j] > sm[j] and c[j-1] <= sm[j-1] and (c[j-3:j] < sm[j-3:j]).all()          # 3봉 이상 아래 있다가 7SMMA 위로 마감
            if not up: continue
            a = j-W+1; side = c[a:j+1] > sm[a:j+1]; cross = int(np.sum(side[1:] != side[:-1])); ratio = rg[a:j+1].mean()/med[j] if med[j] > 0 else 0
            narrow = bw[j] < 0.8*bw[j-W] or bw[j-3] < 0.8*bw[j-W-3]
            osc = cross >= 4 and ratio >= 1.3
            put("A 7SMMA 상향 돌파(일반)")
            if c[j] > mid[j]: put("B A + 중단선(20) 위 마감")
            if narrow: put("C A + 볼밴 조여지는 중")
            if osc and narrow: put("D 진동 큼 + 조여짐 + 돌파")
            if osc and narrow and c[j] > mid[j]: put("E D + 중단선 위 마감")
            if osc and narrow and c[j] <= mid[j]: put("F D + 중단선 아래(7SMMA만 돌파)")
print("7SMMA 상향 돌파 뒤 20일 (종가 기준)")
for k in sorted(S):
    a = np.array(S[k]); r, dd = a[:,0], a[:,1]
    print("%-30s n=%6d | 오름 %.1f%% 중앙 %+.2f%% 평균 %+.2f%% | 20일 안 -5%%↓ %.0f%% -10%%↓ %.0f%% | 중앙 낙폭 %.1f%% 하위10%% %.1f%%" % (k, len(r), (r>0).mean()*100, np.median(r), r.mean(), (dd<=-5).mean()*100, (dd<=-10).mean()*100, np.median(dd), np.percentile(dd,10)))
