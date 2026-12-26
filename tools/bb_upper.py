# 볼린저(20, 2σ) 상단을 막 위로 뚫은 날 사면: 이후 5/15/30일 수익, 중간에 얼마나 빠졌는지 (일봉, 2003~)
import yfinance as yf, numpy as np, warnings
warnings.filterwarnings("ignore")
exec(open("tools/analog_lib.py").read().split("EXTRA")[0].split("PK =")[0].split("T = list")[0]) if False else None
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP PYPL ROKU PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM WDC STX
SPY QQQ IWM XLK XLF XLE XLV SOXX BTC-USD ETH-USD""".split()
H = [5, 15, 30]; rows = {"전체": [], "200일선 위": [], "200일선 아래": []}; base = []
for t in T:
    try:
        d = yf.download(t, start="2003-01-01", interval="1d", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]; d = d.dropna(subset=["Close", "Low"])
    except Exception: continue
    if len(d) < 400: continue
    c = d.Close.values; lo = d.Low.values; n = len(c)
    ma = np.convolve(c, np.ones(20)/20, "valid"); sd = np.array([c[i-19:i+1].std() for i in range(19, n)]); up = np.full(n, np.nan); up[19:] = ma + 2*sd
    m200 = np.full(n, np.nan); m200[199:] = np.convolve(c, np.ones(200)/200, "valid")
    prev = False
    for i in range(200, n-30):
        above = c[i] >= up[i]
        if above and not prev:
            f = [c[i+h]/c[i]-1 for h in H]; mdd = lo[i+1:i+31].min()/c[i]-1
            rec = f + [mdd]; rows["전체"].append(rec); rows["200일선 위" if c[i] > m200[i] else "200일선 아래"].append(rec)
        prev = above
        if i % 5 == 0: base.append([c[i+h]/c[i]-1 for h in H] + [lo[i+1:i+31].min()/c[i]-1])
def rep(nm, a):
    a = np.array(a)
    if len(a) < 30: print(nm, "n=", len(a)); return
    print(f"{nm:12s} n={len(a):6d} | 5일 중앙 {np.median(a[:,0])*100:+.1f}% | 15일 중앙 {np.median(a[:,1])*100:+.1f}% 내려있던 비율 {(a[:,1]<0).mean()*100:.0f}% | 30일 중앙 {np.median(a[:,2])*100:+.1f}% 내려있던 비율 {(a[:,2]<0).mean()*100:.0f}% | 30일 안 최저점(중앙) {np.median(a[:,3])*100:+.1f}% · -5%↓ {(a[:,3]<=-.05).mean()*100:.0f}% -10%↓ {(a[:,3]<=-.10).mean()*100:.0f}% -15%↓ {(a[:,3]<=-.15).mean()*100:.0f}%")
rep("아무 날(기준)", base)
for k, v in rows.items(): rep("상단 돌파 " + k[:4], v) if False else rep("상단돌파 " + k, v)
