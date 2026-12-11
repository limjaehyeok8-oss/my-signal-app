# 일봉 하락·상승 다이버 성적표: 앱(AI 타점 차트)과 같은 조건 (RSI9 Wilder, 피크 ±3 · 오른쪽 1봉 이상, 간격 5~60, RSI 60↑/40↓, 3 이상 차이)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = [5, 10, 20]
def wilder(c, L):
    r = np.full(len(c), np.nan); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i-1]; up = max(d, 0); dn = max(-d, 0)
        if i <= L:
            g += up; l += dn
            if i < L: continue
            g /= L; l /= L
        else:
            g = (g*(L-1)+up)/L; l = (l*(L-1)+dn)/L
        r[i] = 100 if l == 0 else 100 - 100/(1+g/l)
    return r
def events(hi, lo, c, bull):
    n = len(c); r = wilder(c, 9); sma = pd.Series(c).rolling(200).mean().values
    arr = lo if bull else hi; out = []; plain = []
    def pivot(i, t):
        if i < 3 or np.isnan(r[i]): return False
        for q in range(i-3, min(t, i+3)+1):
            if q != i and (arr[q] < arr[i] if bull else arr[q] > arr[i]): return False
        return True
    def good(a, b):
        if not (5 <= b-a <= 60): return False
        if bull: return arr[b] < arr[a] and r[a] <= 40 and r[b] > r[a]+3
        return arr[b] > arr[a] and r[a] >= 60 and r[b] < r[a]-3
    for b in range(10, n-1):
        t = b+1
        if not pivot(b, t) or np.isnan(sma[t]): continue
        pv = [i for i in range(max(3, b-65), b) if pivot(i, b)]
        hit = False; hh = False
        for a in reversed(pv):
            if b-a > 60: break
            if b-a >= 5 and ((arr[b] < arr[a]) if bull else (arr[b] > arr[a])): hh = True
            if good(a, b): hit = True; break
        if hit: out.append((t, c[t] > sma[t]))
        elif hh: plain.append((t, c[t] > sma[t]))
    return out, plain
def fwd(c, ts, sign):
    rows = []
    for t, up in ts:
        row = {"up": up}
        for h in H:
            if t+h < len(c): row[h] = sign*(c[t+h]/c[t]-1)*100
        rows.append(row)
    return rows
res = {k: [] for k in ["bear", "bear_plain", "bull", "bull_plain", "all"]}
for s in T:
    try:
        df = yf.download(s, period="10y", interval="1d", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 400: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    sma = pd.Series(c).rolling(200).mean().values
    res["all"] += fwd(c, [(t, c[t] > sma[t]) for t in range(200, len(c)-1)], 1)
    for key, bull in (("bear", False), ("bull", True)):
        ev, pl = events(hi, lo, c, bull)
        res[key] += fwd(c, ev, 1); res[key+"_plain"] += fwd(c, pl, 1)
def show(name, rows, flt=None):
    rows = [r for r in rows if flt is None or r["up"] == flt]
    line = f"{name:34s} n={len(rows):6d}"
    for h in H:
        v = np.array([r[h] for r in rows if h in r])
        if len(v): line += f" | {h:2d}일 평균 {v.mean():+5.2f}% 중앙 {np.median(v):+5.2f}% 하락비율 {100*(v<0).mean():4.1f}%"
    print(line)
print("종목", len(T), "개 · 최근 10년 · 일봉 · 신호 다음 날이 아니라 신호 확정일 종가 기준 N일 뒤 수익률")
for flt, nm in ((None, "전체"), (True, "200일선 위(상승장)"), (False, "200일선 아래")):
    print("\n==", nm)
    show("모든 날(기준선)", res["all"], flt)
    show("하락 다이버 (앱 조건)", res["bear"], flt)
    show("고점만 높아짐·RSI 안 낮아짐(대조)", res["bear_plain"], flt)
    show("상승 다이버 (앱 조건)", res["bull"], flt)
    show("저점만 낮아짐·RSI 안 높아짐(대조)", res["bull_plain"], flt)
