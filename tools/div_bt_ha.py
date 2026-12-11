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

def ha(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(c)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(c)): ho[i] = (ho[i-1]+hc[i-1])/2
    return ho, hc
def dedup(ts):
    out = []; last = -99
    for t in ts:
        if t - last >= 13: out.append(t); last = t
    return out
def ci(k, n):
    if n == 0: return "  -  "
    p = k/n; se = (p*(1-p)/n)**0.5; return f"{100*p:4.1f}%(±{196*se:3.1f}) n={n}"
FIL = {"(조건 없음)": lambda w, m, hot: True, "주봉 하이킨 음봉": lambda w, m, hot: w, "월봉 하이킨 음봉": lambda w, m, hot: m, "주봉+월봉 둘 다 음봉": lambda w, m, hot: w and m,
       "급등(1년+100%) + 주봉 음봉": lambda w, m, hot: hot and w, "급등(1년+100%) + 월봉 음봉": lambda w, m, hot: hot and m}
K = ["아무 주", "하락 다이버", "삼중 하락"]; S = {}
def add(f, k, hit, dn):
    for key, v in (("-20", hit), ("1w", dn)):
        S.setdefault((f, k, key), [0, 0]); S[(f, k, key)][1] += 1; S[(f, k, key)][0] += v
for s in T:
    try:
        df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 260: continue
        o, hi, lo, c = df["Open"].values, df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s, e); continue
    n = len(c)
    ho, hc = ha(o, hi, lo, c); wbear = hc < ho
    try: rs = df.resample("ME")
    except Exception: rs = df.resample("M")
    mo = rs.agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    mho, mhc = ha(mo["Open"].values, mo["High"].values, mo["Low"].values, mo["Close"].values); mb = mhc < mho
    mend = mo.index
    mp = np.searchsorted(mend.values, df.index.values, side="left")    # 이번 주가 속한 달의 인덱스 (진행 중인 달 포함: 그 달 지금까지의 값 아님 → 직전 완성 달 사용)
    mbear = np.array([mb[max(0, min(len(mb)-1, p-1))] for p in mp])
    dd = np.full(n, np.nan); r1 = np.full(n, np.nan)
    for t in range(n-14): dd[t] = (np.min(lo[t+1:t+14])/c[t]-1)*100; r1[t] = (c[t+1]/c[t]-1)*100
    ev, _ = events(hi, lo, c, False)
    bear = set(e[0] for e in ev); tri = set(e[0] for e in ev if e[2])
    for fn, f in FIL.items():
        ok = [t for t in range(56, n-14) if f(wbear[t], mbear[t], c[t]/c[t-52]-1 >= 1.0)]
        for k, pool in (("아무 주", ok), ("하락 다이버", [t for t in ok if t in bear]), ("삼중 하락", [t for t in ok if t in tri])):
            for t in dedup(pool): add(fn, k, dd[t] <= -20, r1[t] < 0)
print("조건: 신호 주에 하이킨 음봉(월봉은 직전 완성된 달). 13주 안에 -20%↓ 비율 / 1주 뒤 내린 비율\n")
for fn in FIL:
    print(f"■ {fn}")
    for key, lab in (("-20", "13주 안 -20%↓"), ("1w", "1주 뒤 내림 ")):
        print(f"   {lab} | " + " | ".join(f"{k} {ci(*S.get((fn, k, key), [0,0]))}" for k in K))
