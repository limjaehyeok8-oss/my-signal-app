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

for s in ["MU", "SNDK", "WDC", "STX"]:
    df = yf.download(s, period="max", interval="1wk", auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.dropna(); hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values; n = len(c)
    ev, _ = events(hi, lo, c, False)
    print(f"== {s} (주봉 {n}개, {df.index[0].date()}~{df.index[-1].date()}) 하락 다이버 사건: 날짜 | 삼중? | 13주 안 최저 낙폭 | 13주 뒤 수익")
    for t, up, tri in ev:
        if t >= n: continue
        dd = (np.min(lo[t+1:t+14])/c[t]-1)*100 if t+1 < n else float("nan")
        r13 = (c[t+13]/c[t]-1)*100 if t+13 < n else float("nan")
        print(f"  {df.index[t].date()} {'삼중' if tri else '2중'} {c[t]:8.2f} | 낙폭 {dd:6.1f}% | 13주뒤 {r13:6.1f}%")
