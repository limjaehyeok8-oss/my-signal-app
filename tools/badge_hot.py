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
FWD = 60; rows = []
def regime(sym):
    z = yf.download(sym, period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    return (z > z.rolling(200).mean()).to_dict()
REG = {"US": regime("SPY"), "KR": regime("069500.KS")}
def rsi(c, p=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1/p, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1/p, adjust=False).mean()
    return (100 - 100/(1 + up/(dn+1e-12))).values

def wrsi(c, n=14):
    return rsi(c, n)
def proc(t, mkt, x):
    c = x.Close.values; n = len(c)
    if n < 700: return
    s = pd.Series(c, index=x.index); m200 = s.rolling(200).mean().values; m20 = s.rolling(20).mean().values; hi = s.rolling(250, min_periods=120).max().values; r = rsi(c)
    w = x.resample("W-FRI").agg({"Close": "last", "High": "max"}).dropna()
    wc = w.Close.values; wh = w.High.values; ws = pd.Series(wc); up = (ws.rolling(20).mean() + 2*ws.rolling(20).std(ddof=0)).values; wr = rsi(wc)
    wsup = (wr >= 80) & (wh >= up); wm40 = ws.rolling(40).mean().values
    widx = w.index
    hot = np.zeros(len(w), bool); gap = np.zeros(len(w))
    for k in range(len(w)):
        hot[k] = bool(wsup[k:k+1].any()) ; gap[k] = wc[k]/wm40[k]-1 if not np.isnan(wm40[k]) else 0
    wk = np.searchsorted(widx.values, x.index.values, side="right") - 1
    for i in range(260, n-30, 5):
        k = wk[i]
        if k < 3: continue
        h3 = bool(wsup[k-2:k+1].any()); g = gap[k]
        a = c[i] > m200[i]; b = m200[i] > m200[i-20]; d = c[i]/hi[i]-1 >= -0.10; e = (c[i]/m20[i]-1 <= 0.08) and r[i] < 70; m = bool(REG[mkt].get(x.index[i], False))
        rows.append((int(a)+int(b)+int(d)+int(e)+int(m), h3, g, c[i+30]/c[i]-1, c[i+1:i+31].min()/c[i]-1))
for grp, mkt in ((us, "US"), (kr, "KR")):
    for i in range(0, len(grp), 30):
        part = grp[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try: x = df[t].dropna(subset=["Close"]); x = x[x.Close > 0]; proc(t, mkt, x)
            except Exception: pass
D = pd.DataFrame(rows, columns=["sc", "hot", "gap", "f30", "mn30"])
D["tier0"] = np.where(D.sc == 5, 0, np.where(D.sc >= 3, 1, 2))
D["tier1"] = D.tier0.copy(); D.loc[D.hot, "tier1"] = np.maximum(D.loc[D.hot, "tier0"], np.where(D.loc[D.hot, "gap"] >= .6, 2, 1))
print("표본", len(D), "· 초고점 떠 있는 표본", int(D.hot.sum()))
def rep(nm, g):
    if len(g) < 50: print(nm, "n", len(g)); return
    print("%-26s n%7d | 30일 평균 %+5.1f%% | 30일 안 -10%%이하 %4.1f%% -15%%이하 %4.1f%% -20%%이하 %4.1f%%" % (nm, len(g), g.f30.mean()*100, (g.mn30 <= -.10).mean()*100, (g.mn30 <= -.15).mean()*100, (g.mn30 <= -.20).mean()*100))
rep("전체", D)
print("\n[연계 전] 구간별")
for t, nm in enumerate(["안전", "주의", "위험"]): rep(nm, D[D.tier0 == t])
print("\n[연계 후] 구간별 (초고점이면 최소 주의, 40주선 +60%↑면 위험)")
for t, nm in enumerate(["안전", "주의", "위험"]): rep(nm, D[D.tier1 == t])
print("\n초고점 떠 있을 때 원래 구간별")
for t, nm in enumerate(["안전", "주의", "위험"]): rep("초고점 & 원래 " + nm, D[(D.tier0 == t) & D.hot])
rep("초고점 아님 & 안전", D[(D.tier0 == 0) & ~D.hot])
# 순위 구분력: 구간 구분만으로 -10% 이하를 얼마나 가려내나 (AUC)
from itertools import product
def auc(score, y):
    r = pd.Series(score).rank().values; n1 = y.sum(); n0 = len(y) - n1
    return (r[y].sum() - n1*(n1+1)/2) / (n1*n0)
y = (D.mn30 <= -.10).values
print("\n크게 빠질 것(-10%↓) 가려내는 정도 AUC: 연계 전 %.3f · 연계 후 %.3f · 점수만(5-sc) %.3f" % (auc(D.tier0.values, y), auc(D.tier1.values, y), auc((5-D.sc).values, y)))
