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
def ci(k, n):
    if n == 0: return "  -  "
    p = k/n; se = (p*(1-p)/n)**0.5; return f"{100*p:4.1f}%(±{196*se:3.1f}) n={n}"
G = ["20주선 이탈(아무 때나)", "하락 다이버 → 이탈", "3중 하락 → 이탈"]
S = {}
def add(g, hot, dd, r4, r1):
    for h in ([False, True] if hot else [False]):
        k = (g, h); S.setdefault(k, [0, 0, 0, 0, 0]); v = S[k]; v[0] += 1; v[1] += dd <= -20; v[2] += dd <= -30; v[3] += r4 < 0; v[4] += r1 < 0
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    n = len(c); sma = pd.Series(c).rolling(20).mean().values
    cross = [t for t in range(60, n-18) if c[t] < sma[t] and c[t-1] >= sma[t-1]]          # 20주선 아래로 처음 내려온 주
    ev, _ = events(hi, lo, c, False)
    def after(sig, hotfilter=False):
        out = []
        for t0 in sig:
            nx = [t for t in cross if t0 < t <= t0+13]
            if nx and c[t0] >= sma[t0]: out.append((nx[0], None))
        return out
    def stat(t): return (np.min(lo[t+1:t+14])/c[t]-1)*100, (c[t+4]/c[t]-1)*100, (c[t+1]/c[t]-1)*100
    for g, lst in ((G[0], [(t, None) for t in dedup(cross)]), (G[1], after(sorted(e[0] for e in ev))), (G[2], after(sorted(e[0] for e in ev if e[2])))):
        seen = []
        for t, hot in lst:
            if seen and t - seen[-1] < 13: continue
            seen.append(t)
            if t >= n-18: continue
            hot = max(c[t-k]/c[t-k-52]-1 for k in range(0, 14)) >= 1.0       # 최근 13주 안에 1년 수익률이 +100%를 넘은 적 있음(급등주)
            dd, r4, r1 = stat(t); add(g, hot, dd, r4, r1)
print("20주선 이탈 주 기준(그 주 종가 대비) 이후 결과. 하락 다이버/3중은 이탈 전 13주 안에 떴고 그때 아직 20주선 위였던 경우. 연달아 나온 건 첫 번째만\n")
for hot in (False, True):
    print("■ " + ("급등주만(이탈 직전 13주 안에 1년 +100%↑ 달성)" if hot else "전체"))
    for g in G:
        v = S.get((g, hot), [0]*5); n = v[0]
        if not n: print(f"   {g:22s} n=0"); continue
        print(f"   {g:22s} n={n:5d} | 이후 13주 안 -20%↓ {ci(v[1], n)} | -30%↓ {100*v[2]/n:4.1f}% | 4주 뒤 내림 {100*v[3]/n:4.1f}% | 1주 뒤 내림 {100*v[4]/n:4.1f}%")
