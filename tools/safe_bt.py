# 주봉 7SMMA가 40주선(=200일선)을 위로 뚫을 때 사는 장기 매수 사례 (주봉 기준). 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
FEE = 0.0025; PRE = 40; POST = 6
import re
txt = open("gs/KrEtf.gs", encoding="utf8").read()
kr = [c + ".KS" for c, n, g in re.findall(r'\["([0-9A-Z]{6})",\s*"([^"]+)",\s*"([^"]+)"\]', txt) if not re.search(r"채권|금현물|머니마켓|CD|KOFR|SOFR|초단기|국고채|회사채|금융채", n)]
us = list(T)
FWD = 60
def regime(sym):
    z = yf.download(sym, period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    return (z > z.rolling(200).mean())
REG = {"US": regime("SPY"), "KR": regime("069500.KS")}
def rsi(c, p=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1/p, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1/p, adjust=False).mean()
    return (100 - 100/(1 + up/(dn+1e-12))).values
res = {"A 앱 신호 그대로": [], "B 신호 매수 + 안전구간일 때만": [], "C B에서 안전구간 깨지면 청산": []}
def run(t, mkt, x):
    o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
    if n < 600: return
    s = pd.Series(c); m200 = s.rolling(200).mean().values; m20 = s.rolling(20).mean().values; hi = s.rolling(250, min_periods=120).max().values; r = rsi(c)
    mk = REG[mkt].reindex(x.index, method="ffill").fillna(False).values
    hc = (o+h+l+c)/4; ho = np.zeros(n); ho[0] = (o[0]+c[0])/2
    for i in range(1, n): ho[i] = (ho[i-1]+hc[i-1])/2
    g = hc > ho
    safe = np.zeros(n, bool)
    for i in range(221, n):
        safe[i] = (c[i] > m200[i]) and (m200[i] > m200[i-20]) and (c[i]/hi[i]-1 >= -0.10) and (c[i]/m20[i]-1 <= 0.08) and r[i] < 70 and bool(mk[i])
    def trade(i0, i1):
        e = o[i0+1]; xx = o[i1+1] if i1+1 < n else c[-1]
        return (xx/e*(1-0.0025)-1)*100, i1-i0
    hold = False; ent = None; holdC = False; entC = None
    for i in range(221, n-1):
        be = g[i] and (not g[i-1]) and c[i] > m20[i]; se = (not g[i]) and g[i-1] and c[i] < m20[i]
        if not hold and be: hold = True; ent = (i, safe[i])
        elif hold and se:
            hold = False; ret, hd = trade(ent[0], i); res["A 앱 신호 그대로"].append((ret, hd, x.index[ent[0]].year))
            if ent[1]: res["B 신호 매수 + 안전구간일 때만"].append((ret, hd, x.index[ent[0]].year))
        if not holdC and be and safe[i]: holdC = True; entC = i
        elif holdC and (se or not safe[i]):
            holdC = False; ret, hd = trade(entC, i); res["C B에서 안전구간 깨지면 청산"].append((ret, hd, x.index[entC].year))
for grp, mkt in ((list(T), "US"), (kr, "KR")):
    for i in range(0, len(grp), 30):
        part = grp[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try: x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.Close > 0]; run(t, mkt, x)
            except Exception: pass
for k, v in res.items():
    a = np.array([q[0] for q in v]); hd = np.array([q[1] for q in v])
    if len(a): print("%-28s 거래%6d 승률%3.0f%% 평균%+5.1f%% 중앙%+5.1f%% 평균보유%3.0f일 -15%%이하%4.1f%% 최악%+6.0f%% 거래당 일평균%+.3f%%" % (k, len(a), (a>0).mean()*100, a.mean(), np.median(a), hd.mean(), (a<=-15).mean()*100, a.min(), a.sum()/hd.sum()))
print("--- 연도별 평균 (A / B)")
for y in range(2016, 2027):
    A = [q[0] for q in res["A 앱 신호 그대로"] if q[2]==y]; B = [q[0] for q in res["B 신호 매수 + 안전구간일 때만"] if q[2]==y]
    if A: print(y, "A n%d 평균%+.1f%%" % (len(A), np.mean(A)), "| B n%d 평균%s" % (len(B), "%+.1f%%" % np.mean(B) if B else "-"))
