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

rows = []
def regime(sym):
    z = yf.download(sym, period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    return (z > z.rolling(200).mean()).to_dict()
REG = {"US": regime("SPY"), "KR": regime("069500.KS")}
def rsi(c, p=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1/p, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1/p, adjust=False).mean()
    return (100 - 100/(1 + up/(dn+1e-12))).values
DEL = (0, 3, 5, 10, 20)
def proc(t, mkt, x):
    o = x.Open.values; h = x.High.values; l = x.Low.values; c = x.Close.values; n = len(c)
    if n < 500: return
    s = pd.Series(c); m200 = s.rolling(200).mean().values; m20 = s.rolling(20).mean().values; hi = s.rolling(250, min_periods=120).max().values; r = rsi(c)
    hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i-1] + hc[i-1]) / 2
    green = hc > ho
    buy = np.zeros(n, bool); sell = np.zeros(n, bool)
    for i in range(1, n):
        if not np.isnan(m20[i]):
            buy[i] = (not green[i-1]) and green[i] and c[i] > m20[i]; sell[i] = green[i-1] and (not green[i]) and c[i] < m20[i]
    def score(i):
        if i < 260 or np.isnan(m200[i]): return None
        a = c[i] > m200[i]; b = m200[i] > m200[i-20]; d = c[i]/hi[i]-1 >= -0.10; e = (c[i]/m20[i]-1 <= 0.08) and r[i] < 70; m = bool(REG[mkt].get(x.index[i], False))
        return int(a)+int(b)+int(d)+int(e)+int(m)
    for i in range(260, n-31):
        if not buy[i]: continue
        for dl in DEL:
            j = i + dl
            if j >= n-31: continue
            if dl and sell[i+1:j+1].any(): continue            # 그 사이 매도 신호가 뜨면 이미 끝난 자리
            sc = score(j)
            if sc is None: continue
            rows.append((mkt, dl, sc, c[j+30]/c[j]-1, c[j+10]/c[j]-1, c[j+1:j+31].min()/c[j]-1))
for grp, mkt in ((us, "US"), (kr, "KR")):
    for i in range(0, len(grp), 30):
        part = grp[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try: x = df[t].dropna(subset=["Close"]); x = x[x.Close > 0]; proc(t, mkt, x)
            except Exception: pass
D = pd.DataFrame(rows, columns=["mkt", "dl", "sc", "f30", "f10", "mn30"])
D["tier"] = np.where(D.sc == 5, "안전", np.where(D.sc >= 3, "주의", "위험"))
print("신호 매수 뒤 N일 지나서 샀을 때 (그 사이 매도 신호 없었던 경우만) · 표본", len(D))
def rep(nm, g):
    if len(g) < 50: return
    print("%-16s n%6d | 30일 평균 %+5.1f%% 중앙 %+5.1f%% 오른 %3.0f%% | 중간 최저 중앙 %+5.1f%% -10%%이하 %4.1f%% | 10일 뒤 평균 %+4.1f%%" % (nm, len(g), g.f30.mean()*100, g.f30.median()*100, (g.f30 > 0).mean()*100, g.mn30.median()*100, (g.mn30 <= -0.10).mean()*100, g.f10.mean()*100))
for dl in DEL:
    print("\n■ 신호 매수 %s" % ("당일" if dl == 0 else "%d거래일 뒤" % dl)); rep("전체", D[D.dl == dl])
    for tr in ("안전", "주의", "위험"): rep(tr, D[(D.dl == dl) & (D.tier == tr)])
