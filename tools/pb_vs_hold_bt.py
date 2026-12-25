# 눌림(20선 기울기) 매수·매도 vs 그냥 보유 (종목별 연수익·최대낙폭, 정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
rows = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","Close"]); x = x[x.index.year >= 2005]
            if len(x) < 1500: continue
        except Exception: continue
        o = x["Open"].values; c = x["Close"].values; n = len(c)
        s = pd.Series(c); m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        eq = np.ones(n); cash = 1.0; sh = 0.0; pos = False; pend = 0
        for j in range(n):
            if j > 0 and pend:
                if pend == 1 and not pos: sh = cash*(1-FEE)/o[j]; cash = 0; pos = True
                elif pend == -1 and pos: cash = sh*o[j]*(1-FEE); sh = 0; pos = False
                pend = 0
            eq[j] = cash + sh*c[j]
            if j >= 225:
                if not pos and sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]: pend = 1
                elif pos and sl[j] < 0: pend = -1
        yrs = (n-225)/252; e0 = eq[225]; b0 = c[225]
        st = (eq[-1]/e0)**(1/yrs)-1; bh = (c[-1]/b0)**(1/yrs)-1
        mdd = lambda a: (a/np.maximum.accumulate(a)-1).min()
        inm = np.mean([1 if (eq[k] != cash and sh > 0) else 0 for k in range(0)]) if False else None
        rows.append((t, st*100, bh*100, mdd(eq[225:])*100, mdd(c[225:]/b0)*100))
a = np.array([r[1:] for r in rows])
print("종목 %d개 (2005~), 종목별 결과의 평균·중앙값 / 매수·매도 표시대로만 보유(나머지는 현금, 이자 0) vs 계속 보유" % len(rows))
print("연수익률  표시대로 평균 %+.1f%% 중앙 %+.1f%% | 계속 보유 평균 %+.1f%% 중앙 %+.1f%%" % (a[:,0].mean(), np.median(a[:,0]), a[:,1].mean(), np.median(a[:,1])))
print("최대낙폭  표시대로 평균 %.0f%% 중앙 %.0f%% | 계속 보유 평균 %.0f%% 중앙 %.0f%%" % (a[:,2].mean(), np.median(a[:,2]), a[:,3].mean(), np.median(a[:,3])))
print("표시대로가 연수익이 더 높은 종목 %.0f%% | 낙폭이 더 얕은 종목 %.0f%%" % ((a[:,0] > a[:,1]).mean()*100, (a[:,2] > a[:,3]).mean()*100))
