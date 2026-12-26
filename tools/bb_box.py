# 볼린저 단기 매수 박스: 거래량 터진 하단 이탈 봉 → 박스(위=그 봉 저가, 아래=-8%). 이후 1/3/5/10/20일 수익
import yfinance as yf, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP PYPL ROKU PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM WDC STX
SPY QQQ IWM XLK XLF XLE XLV SOXX BTC-USD ETH-USD""".split()
H = [1, 3, 5, 10, 20]
R = {"A 터진 봉 종가에 매수": [], "B 반전확인(전봉 고점 넘김) 종가에 매수": [], "B 중 박스 안 유지": []}; base = []
for t in T:
    try:
        d = yf.download(t, start="2003-01-01", interval="1d", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]; d = d.dropna(subset=["Close", "Low", "Volume"])
    except Exception: continue
    if len(d) < 400: continue
    c = d.Close.values; lo = d.Low.values; hi = d.High.values; v = d.Volume.values.astype(float); n = len(c)
    ma = np.full(n, np.nan); sd = np.full(n, np.nan)
    for i in range(19, n): w = c[i-19:i+1]; ma[i] = w.mean(); sd[i] = w.std()
    lb = ma - 2*sd; m200 = np.full(n, np.nan); m200[199:] = np.convolve(c, np.ones(200)/200, "valid")
    last = -99
    for i in range(250, n-21):
        if i % 5 == 0: base.append([c[i+h]/c[i]-1 for h in H])
        w = v[i-250:i]; p = np.sort(w)
        if not (v[i] >= p[int(len(p)*0.85)] and v[i] >= np.median(w)*1.4 and lo[i] <= lb[i]): continue
        if i - last < 10: continue
        last = i; top = lo[i]; bot = top*0.92
        R["A 터진 봉 종가에 매수"].append([c[i+h]/c[i]-1 for h in H])
        cf = -1
        for j in range(i+1, min(n-21, i+16)):
            if c[j] < bot: break
            if c[j] > hi[j-1]: cf = j; break
        if cf > 0:
            r = [c[cf+h]/c[cf]-1 for h in H]; R["B 반전확인(전봉 고점 넘김) 종가에 매수"].append(r)
            if c[cf] <= top*1.0 and c[cf] >= bot: R["B 중 박스 안 유지"].append(r)
def rep(nm, a):
    a = np.array(a)
    if len(a) < 30: print(nm, "n=", len(a)); return
    print(f"{nm:34s} n={len(a):6d} | " + " | ".join(f"{h}일 중앙 {np.median(a[:,k])*100:+.1f}% 오른비율 {(a[:,k]>0).mean()*100:.0f}% 평균 {a[:,k].mean()*100:+.1f}%" for k, h in enumerate(H)))
rep("아무 날(기준)", base)
for k, a in R.items(): rep(k, a)
