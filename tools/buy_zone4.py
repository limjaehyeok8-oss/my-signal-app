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
kr = ["069500.KS", "229200.KS", "102110.KS", "360750.KS", "133690.KS", "379810.KS", "379800.KS", "091160.KS", "091170.KS", "117700.KS", "139260.KS", "305540.KS"]
us = "SPY QQQ IWM DIA MDY XLK XLF XLE XLV XLY XLP XLI XLB XLU XLRE XLC EFA EEM EWJ EWY FXI VGK EWZ EWG EWU SMH IBB XBI KRE XHB ITB".split()
FWD = 60; rows = []
def regime(sym):
    z = yf.download(sym, period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze().dropna()
    return (z > z.rolling(200).mean()).to_dict()
REG = {"US": regime("SPY"), "KR": regime("069500.KS")}
def rsi(c, p=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1/p, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1/p, adjust=False).mean()
    return (100 - 100/(1 + up/(dn+1e-12))).values
def proc(t, mkt, x):
    c = x.Close.values; n = len(c)
    if n < 500: return
    s = pd.Series(c); m200 = s.rolling(200).mean().values; m20 = s.rolling(20).mean().values; hi = s.rolling(250, min_periods=120).max().values; r = rsi(c)
    for i in range(260, n-60, 5):                       # 5일 간격(겹침 줄임)
        a = c[i] > m200[i]; b = m200[i] > m200[i-20]; d = c[i]/hi[i]-1 >= -0.10; e = (c[i]/m20[i]-1 <= 0.08) and r[i] < 70
        rows.append((mkt, x.index[i].year, a, b, d, e, c[i+15]/c[i]-1, bool(REG[mkt].get(x.index[i], False)), c[i+30]/c[i]-1, c[i+45]/c[i]-1, c[i+60]/c[i]-1))
for grp, mkt in ((us, "US"), (kr, "KR")):
    for i in range(0, len(grp), 30):
        part = grp[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try: x = df[t].dropna(subset=["Close"]); x = x[x.Close > 0]; proc(t, mkt, x)
            except Exception: pass
D = pd.DataFrame(rows, columns=["mkt","yr","a200","slope","near","calm","f15","bull","f30","f45","f60"]); D["score"] = D.a200.astype(int)+D.slope.astype(int)+D.near.astype(int)+D.calm.astype(int)
D["safe"] = D.a200 & D.slope & D.near & D.calm & D.bull
def st(z, c):
    f = z[c]; return "n%6d 평균%+5.1f%% 중앙%+5.1f%% 오른비율%3.0f%% -10%%이하%4.1f%% -15%%이하%4.1f%%" % (len(f), f.mean()*100, f.median()*100, (f>0).mean()*100, (f<=-0.10).mean()*100, (f<=-0.15).mean()*100)
print("표본", len(D))
for H in (15, 30, 45, 60):
    c = "f%d" % H
    print("=== %d거래일 뒤" % H)
    print("안전 구간(5조건)  ", st(D[D.safe], c))
    print("그 외             ", st(D[~D.safe], c))
    print("  └ 미국 안전/그외", st(D[D.safe & (D.mkt=="US")], c).split("-10")[0], "|", st(D[~D.safe & (D.mkt=="US")], c).split("-10")[0])
    print("  └ 한국 안전/그외", st(D[D.safe & (D.mkt=="KR")], c).split("-10")[0], "|", st(D[~D.safe & (D.mkt=="KR")], c).split("-10")[0])
