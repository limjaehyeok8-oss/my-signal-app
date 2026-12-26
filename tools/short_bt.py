# 공매도 비율(FINRA 일별 공매도 거래량 ÷ 전체 거래량) → 이후 5/10/20일 수익
import yfinance as yf, numpy as np, requests, datetime as dt, warnings, sys
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP PYPL ROKU PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM WDC STX
SPY QQQ IWM XLK XLF XLE XLV SOXX BTC-USD ETH-USD""".split()
T = [t for t in T if "-" not in t]; S = set(T)
days = []; d0 = dt.date(2022, 1, 3)
while d0 <= dt.date(2025, 9, 30):
    if d0.weekday() < 5: days.append(d0)
    d0 += dt.timedelta(days=1)
def get(day):
    u = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol%s.txt" % day.strftime("%Y%m%d")
    try:
        r = requests.get(u, timeout=30)
        if r.status_code != 200: return day, None
        out = {}
        for ln in r.text.splitlines()[1:]:
            p = ln.split("|")
            if len(p) >= 5 and p[1] in S:
                try: out[p[1]] = (float(p[2]), float(p[4]))
                except: pass
        return day, out
    except Exception as e: return day, None
try:
    r0 = requests.get("https://cdn.finra.org/equity/regsho/daily/CNMSshvol20240102.txt", timeout=30); print("FINRA 접속 테스트:", r0.status_code, len(r0.text)); sys.stdout.flush()
except Exception as e: print("FINRA 접속 실패", e); sys.exit()
with ThreadPoolExecutor(8) as ex: res = list(ex.map(get, days))
res = [(d, o) for d, o in res if o]; print("받은 날", len(res)); sys.stdout.flush()
idx = {d: i for i, (d, o) in enumerate(res)}
H = [5, 10, 20]; rows = []; base = []
for t in T:
    try:
        p = yf.download(t, start="2021-12-01", end="2025-12-01", interval="1d", auto_adjust=True, progress=False)
        p.columns = [x[0] if isinstance(x, tuple) else x for x in p.columns]; p = p.dropna(subset=["Close"])
    except Exception: continue
    if len(p) < 300: continue
    px = {x.date(): v for x, v in zip(p.index, p.Close.values)}; ds = [x.date() for x in p.index]; pos = {d: i for i, d in enumerate(ds)}
    c = p.Close.values; ratio = []
    for d, o in res:
        ratio.append(o[t][0]/o[t][1] if t in o and o[t][1] > 0 else np.nan)
    ratio = np.array(ratio); rd = [d for d, o in res]
    for k in range(25, len(rd)-1):
        d = rd[k]
        if d not in pos: continue
        i = pos[d]
        if i + 20 >= len(c): continue
        w = ratio[k-4:k+1]; w2 = ratio[k-24:k-4]
        if np.isnan(w).any() or np.isnan(w2).any(): continue
        r5 = w.mean(); chg = r5 - w2.mean()
        f = [c[i+h]/c[i]-1 for h in H]
        rows.append([r5, chg] + f)
a = np.array(rows); print("표본", len(a))
def rep(nm, m):
    b = a[m]
    if len(b) < 100: print(nm, "n=", len(b)); return
    print(f"{nm:22s} n={len(b):7d} | " + " | ".join(f"{h}일 중앙 {np.median(b[:,2+k])*100:+.1f}% 오른비율 {(b[:,2+k]>0).mean()*100:.0f}% 평균 {b[:,2+k].mean()*100:+.1f}% -10%↓ {(b[:,2+k]<=-.10).mean()*100:.0f}%" for k, h in enumerate(H)))
rep("전체", np.ones(len(a), bool))
for lo, hi in [(0, .35), (.35, .45), (.45, .50), (.50, .55), (.55, .60), (.60, 1.1)]: rep(f"5일평균 {lo*100:.0f}~{hi*100:.0f}%", (a[:,0] >= lo) & (a[:,0] < hi))
for lo, hi in [(-1, -.05), (-.05, -.02), (-.02, .02), (.02, .05), (.05, 1)]: rep(f"20일 대비 변화 {lo*100:+.0f}~{hi*100:+.0f}%p", (a[:,1] >= lo) & (a[:,1] < hi))
