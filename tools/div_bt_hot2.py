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

def ci(k, n):
    if n == 0: return "  -  "
    p = k/n; se = (p*(1-p)/n)**0.5; return f"{100*p:4.1f}%(±{196*se:3.1f}) n={n}"
def dedup(ts):
    out = []; last = -99
    for t in ts:
        if t - last >= 13: out.append(t); last = t
    return out
BASEC = {"1년 +100%↑": lambda c, t: c[t]/c[t-52]-1 >= 1.0, "1년 +200%↑": lambda c, t: c[t]/c[t-52]-1 >= 2.0}
EXTRA = {"(추가조건 없음)": lambda c, h, t, m10: True,
         "10주선 아래로 내려옴": lambda c, h, t, m10: c[t] < m10[t],
         "26주 고점 대비 -10%↓": lambda c, h, t, m10: c[t] <= 0.9*np.max(h[t-25:t+1]),
         "26주 고점 대비 -20%↓": lambda c, h, t, m10: c[t] <= 0.8*np.max(h[t-25:t+1]),
         "최근 4주 하락중": lambda c, h, t, m10: c[t] < c[t-4]}
K = ["아무 주", "하락 다이버", "삼중 하락"]
S = {}
def add(key, per, k, hit):
    S.setdefault((key, per, k), [0, 0]); S[(key, per, k)][1] += 1; S[(key, per, k)][0] += hit
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    n = len(c); m10 = pd.Series(c).rolling(10).mean().values; yrs = df.index.year.values
    dd = np.full(n, np.nan)
    for t in range(n-14): dd[t] = (np.min(lo[t+1:t+14])/c[t]-1)*100
    ev, _ = events(hi, lo, c, False)
    bear = set(e[0] for e in ev); tri = set(e[0] for e in ev if e[2])
    for bn, bf in BASEC.items():
        for en, ef in EXTRA.items():
            ok = [t for t in range(56, n-14) if bf(c, t) and ef(c, hi, t, m10)]
            for k, pool in (("아무 주", ok), ("하락 다이버", [t for t in ok if t in bear]), ("삼중 하락", [t for t in ok if t in tri])):
                for t in dedup(pool):
                    per = "~2017" if yrs[t] <= 2017 else "2018~"
                    for p in (per, "전체"): add((bn, en), p, k, dd[t] <= -20)
print("13주 안에 -20% 이하까지 빠진 비율. 과열 조건(1년 수익) + 추가 조건. 전체와 기간별(~2017 / 2018~)로 나눠 같은 결과인지 확인\n")
for bn in BASEC:
    for en in EXTRA:
        print(f"■ {bn} + {en}")
        for per in ["전체", "~2017", "2018~"]:
            print(f"   {per:6s}| " + " | ".join(f"{k} {ci(*S.get(((bn, en), per, k), [0,0]))}" for k in K))
