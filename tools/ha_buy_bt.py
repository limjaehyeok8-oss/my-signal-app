# 일봉 하이킨아시 반전 '추가 매수 타점' 성과 (횡보장 구분 포함) (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def adx14(h, l, c, n=14):
    up = np.diff(h, prepend=h[0]); dn = -np.diff(l, prepend=l[0]); pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum(h-l, np.maximum(abs(h-np.r_[c[0], c[:-1]]), abs(l-np.r_[c[0], c[:-1]])))
    a = 1/n; atr = pd.Series(tr).ewm(alpha=a, adjust=False).mean().values; pd_ = 100*pd.Series(pdm).ewm(alpha=a, adjust=False).mean().values/atr; md_ = 100*pd.Series(mdm).ewm(alpha=a, adjust=False).mean().values/atr
    dx = 100*abs(pd_-md_)/np.where(pd_+md_ == 0, 1, pd_+md_); return pd.Series(dx).ewm(alpha=a, adjust=False).mean().values
S = {}
def add(k, c, j):
    for H in (5, 20, 60):
        if j+H < len(c): S.setdefault((k, H), []).append(((c[j+H]/c[j]-1)*100, (c[j+1:j+H+1].min()/c[j]-1)*100))
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 1995]
            if len(x) < 500: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        hc = (o+h+l+c)/4; ho = np.zeros(n); ho[0] = (o[0]+c[0])/2
        for k in range(1, n): ho[k] = (ho[k-1]+hc[k-1])/2
        g = hc > ho; ma = pd.Series(c).rolling(20).mean().values; ax = adx14(h, l, c)
        side = np.zeros(n, bool)
        for j in range(60, n):
            why = 0
            if ax[j] < 20: why += 1
            if abs(ma[j]/ma[j-5]-1)*100 < 1.0: why += 1
            sg = c[j-19:j+1] > pd.Series(c).rolling(20).mean().values[j-19:j+1]; 
            if int(np.sum(sg[1:] != sg[:-1])) >= 3: why += 1
            side[j] = why >= 2
        holding = False
        for j in range(60, n-61):
            if j % 5 == 0: add("평소(아무 날)", c, j)
            be = g[j] and not g[j-1] and c[j] > ma[j]; se = (not g[j]) and g[j-1] and c[j] < ma[j]
            b = (not holding) and be
            if b: holding = True
            elif holding and se: holding = False
            if be: add("반전 신호 전체(20선 위)", c, j); add("  └ 횡보장" if side[j] else "  └ 추세장", c, j)
            if b: add("★ 앱 '추가 매수 타점'(보유 아닐 때 첫 신호)", c, j); add("★ …횡보장" if side[j] else "★ …추세장", c, j)
print("하이킨아시 반전 매수 신호 뒤 (128종목 일봉, 신호일 종가 기준)")
for (k, H) in sorted(S, key=lambda z: (z[0], z[1])):
    a = np.array(S[(k, H)]); r, dd = a[:,0], a[:,1]
    print("%-34s %2d일 n=%6d | 오름 %.1f%% 중앙 %+.2f%% | -5%%↓ %.0f%% -10%%↓ %.0f%%" % (k, H, len(r), (r>0).mean()*100, np.median(r), (dd<=-5).mean()*100, (dd<=-10).mean()*100))
