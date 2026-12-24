# 일봉 하락·상승 다이버 성적표: 앱(AI 타점 차트)과 같은 조건 (RSI9 Wilder, 피크 ±3 · 오른쪽 1봉 이상, 간격 5~60, RSI 60↑/40↓, 3 이상 차이)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = [5, 20, 60]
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
def fwd(c, ts, sign, ex=None):
    rows = []
    for t, up in ts:
        row = {"up": up}
        for h in H:
            if t+h < len(c): row[h] = sign*(c[t+h]/c[t]-1)*100
        rows.append(row)
    return rows

def rsi14(c): return wilder(c, 14)
rows = {}
def add(k, c, t, ctx):
    for h in H:
        if t+h < len(c): rows.setdefault((k, h), []).append(((c[t+h]/c[t]-1)*100, (c[t+1:t+h+1].min()/c[t]-1)*100))
for s in T:
    try:
        df = yf.download(s, period="max", interval="1d", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna(); df = df[df.index.year >= 1995]
        if len(df) < 600: continue
        hi, lo, c = df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e: continue
    n = len(c); sma200 = pd.Series(c).rolling(200).mean().values; sma20 = pd.Series(c).rolling(20).mean().values; r14 = rsi14(c)
    def ctx(t):
        if t < 225 or np.isnan(sma200[t]): return None
        up = c[t] > sma200[t] and sma200[t] > sma200[t-20]
        hot = r14[t] >= 70
        flat = abs(sma20[t]/sma20[t-5]-1)*100 < 1.0
        return up, hot, flat
    ev, _ = events(hi, lo, c, False); evset = set(t for t, _ in ev)
    for t in range(225, n-61):
        x = ctx(t)
        if x is None: continue
        up, hot, flat = x
        if t % 3 == 0:
            add("A 아무 날", c, t, x)
            if up and hot: add("B 상승추세+과매수 (다이버 없음)", c, t, x)
            if up and flat: add("C 상승추세+단기횡보 (다이버 없음)", c, t, x)
        if t in evset:
            add("D 하락 다이버 (전체)", c, t, x)
            if up: add("E 하락 다이버 + 상승추세", c, t, x)
            if up and hot: add("F 하락 다이버 + 상승추세 + 과매수  ← NTSK형", c, t, x)
            if up and flat: add("G 하락 다이버 + 상승추세 + 단기횡보  ← SAIL형", c, t, x)
print("종목 %d개, 일봉, 신호일 종가 기준. 하락 다이버=앱 조건(RSI9), 상승추세=200일선 위+우상향, 과매수=RSI14>=70, 단기횡보=20일선 5일 기울기 ±1%% 이내" % len(T))
for (k, h) in sorted(rows, key=lambda z: (z[0], z[1])):
    a = np.array(rows[(k, h)]); r, dd = a[:,0], a[:,1]
    print("%-44s %2d일 n=%6d | 오름 %.1f%% 중앙 %+.2f%% 평균 %+.2f%% | -5%%↓ %.0f%% -10%%↓ %.0f%%" % (k, h, len(r), (r>0).mean()*100, np.median(r), r.mean(), (dd<=-5).mean()*100, (dd<=-10).mean()*100))
