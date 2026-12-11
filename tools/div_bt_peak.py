# 꼭대기(3번째 고점) 기준 성적표: 3중 하락 완성 순간의 고점 high 에서 13주 안 최대 낙폭 / 13주 뒤 종가. 아무 고점·신고가 고점과 비교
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
        if (arr[a+1:b].min() < arr[b]) if bull else (arr[a+1:b].max() > arr[b]): return False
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

def dedup(ts):
    out = []; last = -99
    for t in ts:
        if t - last >= 13: out.append(t); last = t
    return out

def pivs(hi, lo, c):
    n=len(c); out=[]
    for b in range(10, n-1):
        ok = True
        for q in range(b-3, min(b+1, b+3)+1):
            if q != b and hi[q] > hi[b]: ok=False; break
        if ok: out.append(b)
    return out
R = {}
def add(k, dd, x, per):
    for kk in (k, (k, per)):
        v = R.setdefault(kk, [0,0,0,0,0]); v[0]+=1; v[1]+=dd<=-20; v[2]+=dd<=-10; v[3]+=x<0; v[4]+=x
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception:
        continue
    n = len(c); yr = df.index.year.values; mo = df.index.month.values
    def per(b): return f"{yr[b]}{'H1' if mo[b] <= 6 else 'H2'}"
    def meas(b): return (np.min(lo[b+1:b+14])/hi[b]-1)*100, (c[b+13]/hi[b]-1)*100
    ev, plain = events(hi, lo, c, False)
    tri = dedup(sorted(e[0]-1 for e in ev if e[2]))
    div = dedup(sorted(e[0]-1 for e in ev))
    ps = [b for b in pivs(hi, lo, c) if 56 <= b < n-14]
    hh = []; prev = None
    for b in pivs(hi, lo, c):
        if prev is not None and hi[b] > hi[prev] and 56 <= b < n-14: hh.append(b)
        prev = b
    for k, L in (("tri", tri), ("div", div), ("pivot", ps), ("newhigh", hh)):
        for b in L:
            if 56 <= b < n-14:
                dd, x = meas(b); add(k, dd, x, per(b))
def line(name, v):
    if not v or not v[0]: return f"{name:8s} n=0"
    nn = v[0]; p = v[1]/nn
    se = 1.96*(p*(1-p)/nn)**.5*100
    return f"{name:8s} n={nn:6d} 꼭대기대비 -20%↓ {100*p:4.1f}% (±{se:3.1f}) -10%↓ {100*v[2]/nn:4.1f}% / 13주뒤 꼭대기보다 낮음 {100*v[3]/nn:4.1f}% 평균 {v[4]/nn:+5.1f}%"
print("꼭대기(고점 high) 기준, 이후 13주. 3중=3번째 고점 / div=2중 이상 하락 다이버 고점 / pivot=아무 고점 / newhigh=직전 고점 갱신 고점\n")
for k, nm in (("tri","3중"),("div","다이버"),("pivot","아무고점"),("newhigh","신고가고점")):
    print(line(nm, R.get(k)))
print("\n반기별 (3중 vs 아무 고점)")
for p in sorted(set(k[1] for k in R if isinstance(k, tuple))):
    if p < "2018": continue
    A = R.get(("pivot", p)); B = R.get(("tri", p))
    if not A or not B: continue
    print(p, "| 아무고점 n=%5d -20%% %4.1f%% 하락 %4.1f%% | 3중 n=%3d -20%% %4.1f%% 하락 %4.1f%%" % (A[0],100*A[1]/A[0],100*A[3]/A[0],B[0],100*B[1]/B[0],100*B[3]/B[0]))
