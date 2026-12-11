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
        if bull: return arr[b] < arr[a] and r[a] <= 40 and r[b] > r[a]+3
        return arr[b] > arr[a] and r[a] >= 60 and r[b] < r[a]-3
    for b in range(10, n-1):
        t = b+1
        if not pivot(b, t) or np.isnan(sma[t]): continue
        pv = [i for i in range(max(3, b-56), b) if pivot(i, b)]
        hit = False; hh = False; tri = False
        for a in reversed(pv):
            if b-a > 52: break
            if b-a >= 4 and ((arr[b] < arr[a]) if bull else (arr[b] > arr[a])): hh = True
            if good(a, b):
                hit = True
                if any(good(x, a) for x in pv if x < a and a-x <= 52): tri = True
                break
        if hit: out.append((t, c[t] > sma[t], tri))
        elif hh: plain.append((t, c[t] > sma[t]))
    return out, plain
def fwd(c, ts, sign, lo=None):
    rows = []
    for e in ts:
        t, up = e[0], e[1]
        row = {"up": up, "tri": len(e) > 2 and e[2]}
        for h in H:
            if t+h < len(c): row[h] = sign*(c[t+h]/c[t]-1)*100
        if t+13 < len(c): row["dd"] = (np.min(lo[t+1:t+14])/c[t]-1)*100
        rows.append(row)
    return rows
res = {k: [] for k in ["bear", "bear3", "bear_plain", "bull", "bull3", "bull_plain", "all"]}
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    sma = pd.Series(c).rolling(40).mean().values
    res["all"] += fwd(c, [(t, c[t] > sma[t]) for t in range(40, len(c)-1)], 1, lo)
    for key, bull in (("bear", False), ("bull", True)):
        ev, pl = events(hi, lo, c, bull)
        rr = fwd(c, ev, 1, lo); res[key] += rr; res[key+"3"] += [r for r in rr if r["tri"]]; res[key+"_plain"] += fwd(c, pl, 1, lo)
def show(name, rows, flt=None):
    rows = [r for r in rows if (flt is None or r["up"] == flt) and "dd" in r]
    v = np.array([r["dd"] for r in rows]); r13 = np.array([r[13] for r in rows if 13 in r])
    if not len(v): return
    print(f"{name:30s} n={len(v):6d} | 13주 안 최대낙폭 평균 {v.mean():+6.1f}% 중앙 {np.median(v):+6.1f}% | -10%↓ {100*(v<=-10).mean():4.1f}% -20%↓ {100*(v<=-20).mean():4.1f}% -30%↓ {100*(v<=-30).mean():4.1f}% | 13주 뒤 종가 -20%↓ {100*(r13<=-20).mean():4.1f}%")
print("13주 안에 저점이 진입 종가 대비 얼마나 빠졌나 (주봉, 128종목, 전 기간)")
for flt, nm in ((None, "전체"), (True, "40주선 위"), (False, "40주선 아래")):
    print("\n==", nm)
    show("모든 주(기준선)", res["all"], flt)
    show("하락 다이버", res["bear"], flt)
    show("삼중 하락 다이버", res["bear3"], flt)
    show("고점만 높아짐(대조)", res["bear_plain"], flt)
    show("상승 다이버", res["bull"], flt)
