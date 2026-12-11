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
    if n == 0: return "-"
    p = k/n; se = (p*(1-p)/n)**0.5; return f"{100*p:4.1f}% (±{196*se:3.1f})"
TH = [-10, -20, -30]
A = {k: {t: [0, 0] for t in TH} for k in ["tri", "bear", "base"]}      # [해당 수, 전체 수]
R = {k: [0, 0] for k in ["crash_tri", "crash_bear", "wk_tri", "wk_bear"]}   # 급락 직전 3중/다이버 있었나 vs 아무 주에 있었나
nst = 0
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    nst += 1; n = len(c)
    dd = np.full(n, np.nan)
    for t in range(n-14): dd[t] = (np.min(lo[t+1:t+14])/c[t]-1)*100
    ev, _ = events(hi, lo, c, False)
    bear_t = sorted(e[0] for e in ev); tri_t = sorted(e[0] for e in ev if e[2])
    def dedup(ts):
        out = []; last = -99
        for t in ts:
            if t - last >= 13: out.append(t)
            last = t if t - last >= 13 else last
        return out
    valid = [t for t in range(40, n-14)]
    for t in valid:                                  # 같은 종목 기준선: 아무 주
        for th in TH:
            A["base"][th][1] += 1; A["base"][th][0] += dd[t] <= th
    for key, ts in (("tri", dedup(tri_t)), ("bear", dedup(bear_t))):
        for t in ts:
            if t < 40 or t >= n-14: continue
            for th in TH:
                A[key][th][1] += 1; A[key][th][0] += dd[t] <= th
    # 거꾸로: 큰 하락(13주 안 -20%↓) 시작 주 (겹치면 첫 주만)
    crash = []; last = -99
    for t in valid:
        if dd[t] <= -20 and t - last >= 13: crash.append(t); last = t
    has = lambda ts, t: any(t-13 <= x <= t for x in ts)
    for t in crash: R["crash_tri"][1] += 1; R["crash_tri"][0] += has(tri_t, t); R["crash_bear"][1] += 1; R["crash_bear"][0] += has(bear_t, t)
    for t in valid: R["wk_tri"][1] += 1; R["wk_tri"][0] += has(tri_t, t); R["wk_bear"][1] += 1; R["wk_bear"][0] += has(bear_t, t)
print(f"종목 {nst}개, 주봉, 연달아 뜬 건 13주 안에선 첫 번째만 1건으로 셈\n")
print("■ 신호 뒤 13주 안에 종가 대비 저점이 -N% 이하까지 빠진 비율 (±는 95% 오차범위, 대략)")
for th in TH:
    print(f"  -{abs(th)}%↓ | 3중 하락 {ci(*A['tri'][th])} n={A['tri'][th][1]} | 하락 다이버 {ci(*A['bear'][th])} n={A['bear'][th][1]} | 같은 종목 아무 주 {ci(*A['base'][th])} n={A['base'][th][1]}")
print("\n■ 거꾸로: 13주 안에 -20%↓ 빠진 큰 하락 시작 주 중, 그 직전 13주 안에 신호가 떠 있던 비율")
print(f"  3중 하락: 큰 하락 직전 {ci(*R['crash_tri'])} (n={R['crash_tri'][1]}) vs 아무 주에 떠 있던 비율 {ci(*R['wk_tri'])}")
print(f"  하락 다이버: 큰 하락 직전 {ci(*R['crash_bear'])} vs 아무 주 {ci(*R['wk_bear'])}")
