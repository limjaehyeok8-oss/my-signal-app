# 단기 매수구간(거래량 터진 하단 이탈 봉) 이후 상태별 성과 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = 20
S = {}
def add(k, r, dd):
    S.setdefault(k, []).append((r, dd))
BASE = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close","Volume"])
            x = x[x.index.year >= 1990]
            if len(x) < 400: continue
        except Exception: continue
        h, l, c, v = [x[k].values for k in ("High","Low","Close","Volume")]; n = len(c)
        s = pd.Series(c); mid = s.rolling(20).mean().values; sd = s.rolling(20).std(ddof=0).values; lo = mid - 2*sd
        last = -99
        for bi in range(130, n-70):
            w = v[bi-120:bi+1]; p85 = np.percentile(w, 85); med = np.median(w)
            if not (v[bi] >= p85 and v[bi] >= med*1.4 and l[bi] <= lo[bi]): continue
            if bi-last < 20: continue
            last = bi
            top = l[bi]; bot = top*0.9
            for off in (3, 8, 15, 25):
                t0 = bi+off
                if t0+H >= n: continue
                seg = c[bi+1:t0+1]
                if seg.min() < bot: st = "③ 박스 아래로 이탈(무효)"
                elif c[t0] > top and seg.max() > top: st = "② 반등해서 박스 위"
                else: st = "① 박스 안"
                fut = c[t0+1:t0+H+1]
                add(st, (fut[-1]/c[t0]-1)*100, (fut.min()/c[t0]-1)*100)
                add("전체", (fut[-1]/c[t0]-1)*100, (fut.min()/c[t0]-1)*100)
print("이벤트 후 %d일 성과 (스냅샷: 신호 후 3·8·15·25일)" % H)
for k in sorted(S):
    a = np.array(S[k]); r = a[:,0]; dd = a[:,1]
    print("%-22s n=%5d | 상승확률 %.1f%% 평균 %+.2f%% 중앙 %+.2f%% | 20일내 -10%%↓ %.1f%% | 하위1%% %.1f%%" % (k, len(r), (r>0).mean()*100, r.mean(), np.median(r), (dd<=-10).mean()*100, np.percentile(r,1)))
