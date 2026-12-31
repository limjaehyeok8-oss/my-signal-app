# 주봉 하락·상승 다이버 성적표: 앱 주봉 조건 (RSI14 Wilder, 피크 ±3 · 오른쪽 1봉 이상, 간격 4~52주, RSI 60↑/40↓, 3 이상 차이). 삼중 포함
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
import urllib.request, random, time, sys
T0 = time.time(); LIMIT = 31 * 60          # 러너 제한(40분) 전에 끊고 그때까지의 결과를 냄
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", u, repr(ex))
    return out
U = univ(); random.seed(11); NB = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
T = list(dict.fromkeys(T + random.sample(U, min(NB, len(U))))) if U else T
print("종목 후보", len(T), "(상장 전체", len(U), ")")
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

def ci(k, n):
    if n == 0: return "  -  "
    p = k/n; se = (p*(1-p)/n)**0.5; return f"{100*p:4.1f}%(±{196*se:3.1f}) n={n}"
CND = {"40주선 +50%↑": lambda c, s, t: c[t]/s[t]-1 >= .5, "40주선 +60%↑": lambda c, s, t: c[t]/s[t]-1 >= .6, "40주선 +80%↑": lambda c, s, t: c[t]/s[t]-1 >= .8, "40주선 +100%↑": lambda c, s, t: c[t]/s[t]-1 >= 1.0, "40주선 +150%↑": lambda c, s, t: c[t]/s[t]-1 >= 1.5,
       "1년 +100%↑": lambda c, s, t: t >= 52 and c[t]/c[t-52]-1 >= 1.0, "1년 +200%↑": lambda c, s, t: t >= 52 and c[t]/c[t-52]-1 >= 2.0}
TH = [-20, -30]
S = {(cn, k): {th: [0, 0] for th in TH} for cn in CND for k in ["아무 주", "하락 다이버", "삼중 하락"]}
def dedup(ts):
    out = []; last = -99
    for t in ts:
        if t - last >= 13: out.append(t); last = t
    return out
NDONE = 0
for s in T:
    if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    NDONE += 1
    n = len(c); sma = pd.Series(c).rolling(40).mean().values
    dd = np.full(n, np.nan)
    for t in range(n-14): dd[t] = (np.min(lo[t+1:t+14])/c[t]-1)*100
    ev, _ = events(hi, lo, c, False)
    bear = [e[0] for e in ev]; tri = [e[0] for e in ev if e[2]]
    groups = {"아무 주": dedup(list(range(56, n-14))), "하락 다이버": None, "삼중 하락": None}
    for cn, fn in CND.items():
        base = [t for t in range(56, n-14) if fn(c, sma, t)]
        sets = {"아무 주": dedup(base), "하락 다이버": dedup([t for t in bear if 56 <= t < n-14 and fn(c, sma, t)]), "삼중 하락": dedup([t for t in tri if 56 <= t < n-14 and fn(c, sma, t)])}
        for k, ts in sets.items():
            for t in ts:
                for th in TH: S[(cn, k)][th][1] += 1; S[(cn, k)][th][0] += dd[t] <= th
print("처리한 종목 수:", NDONE, "· 상장폐지 종목은 없음\n")
print("과열 조건 + 신호 뒤 13주 안에 저점이 -20%/-30% 이하까지 빠진 비율. '아무 주'는 같은 과열 조건인데 신호는 없는 주(겹치면 첫 주만)\n")
for cn in CND:
    print(f"■ {cn}")
    for th in TH:
        print(f"   -{abs(th)}%↓ | " + " | ".join(f"{k} {ci(*S[(cn, k)][th])}" for k in ["아무 주", "하락 다이버", "삼중 하락"]))
