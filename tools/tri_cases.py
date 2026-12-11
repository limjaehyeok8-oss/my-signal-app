# 주봉 하락·상승 다이버 성적표: 앱 주봉 조건 (RSI14 Wilder, 피크 ±3 · 오른쪽 1봉 이상, 간격 4~52주, RSI 60↑/40↓, 3 이상 차이). 삼중 포함
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = [4, 8, 13]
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
    n = len(c); r = wilder(c, 14); sma = pd.Series(c).rolling(40).mean().values
    arr = lo if bull else hi; out = []; plain = []
    def pivot(i, t):
        if i < 3 or np.isnan(r[i]): return False
        for q in range(i-3, min(t, i+3)+1):
            if q != i and (arr[q] < arr[i] if bull else arr[q] > arr[i]): return False
        return True
    def good(a, b):
        if not (4 <= b-a <= 52): return False
        if (arr[a+1:b].min() < arr[b]) if bull else (arr[a+1:b].max() > arr[b]): return False      # 사이에 더 높은(낮은) 점이 끼면 제외
        if bull: return arr[b] < arr[a] and r[a] <= 40 and r[b] > r[a]+3
        return arr[b] > arr[a] and r[a] >= 60 and r[b] < r[a]-3
    for b in range(10, n-1):
        t = b+1
        if not pivot(b, t) or np.isnan(sma[t]): continue
        pv = [i for i in range(max(3, b-56), b) if pivot(i, b)]
        hit = False; hh = False; tri = False; chain = None
        for a in reversed(pv):
            if b-a > 52: break
            if b-a >= 4 and ((arr[b] < arr[a]) if bull else (arr[b] > arr[a])): hh = True
            if good(a, b):
                hit = True
                xs = [x for x in pv if x < a and a-x <= 52 and good(x, a)]
                if xs: tri = True; chain = (xs[-1], a, b)
                break
        if hit: out.append((t, c[t] > sma[t], tri, chain))
        elif hh: plain.append((t, c[t] > sma[t]))
    return out, plain

import json
r14 = lambda c: wilder(c, 14)
def dedup(items):
    out = []; last = -99
    for it in items:
        if it[0] - last >= 13: out.append(it); last = it[0]
    return out
cases = []
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        continue
    n = len(c); ev, _ = events(hi, lo, c, False); rs = r14(c)
    for t, up, tri, ch in dedup([e for e in sorted(ev) if e[2]]):
        if t < 66 or t >= n-1 or ch is None: continue
        a0 = max(0, t-46); b0 = min(n, t+27); k = t - a0
        seg = [round(float(x)/float(c[t])*100, 1) for x in c[a0:b0]]
        rsi = [None if np.isnan(x) else round(float(x), 0) for x in rs[a0:b0]]
        pk = [[int(i - a0), round(float(hi[i])/float(c[t])*100, 1), int(round(float(rs[i])))] for i in ch]
        dd = round(float((np.min(lo[t+1:t+14])/c[t]-1)*100), 1) if t+13 < n else None
        r13 = round(float((c[t+13]/c[t]-1)*100), 1) if t+13 < n else None
        hot = bool(max(c[t-k2]/c[t-k2-52]-1 for k2 in range(0, 14)) >= 1.0)
        cases.append({"s": s, "d": str(df.index[t].date()), "k": k, "c": seg, "r": rsi, "p": pk, "dd": dd, "x": r13, "h": int(hot), "c0": round(float(c[t]), 2)})
cases.sort(key=lambda x: x["d"], reverse=True)
print(json.dumps({"n": len(cases), "cases": cases[:400]}, separators=(",", ":")))
