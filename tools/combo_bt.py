# [조합 테스트] 주봉 삼중 하락 다이버 + 과열/급등/이탈 조건을 섞으면 의미가 생기나? (원본: 주봉 하락·상승 다이버 성적표): 앱 주봉 조건 (RSI14 Wilder, 피크 ±3 · 오른쪽 1봉 이상, 간격 4~52주, RSI 60↑/40↓, 3 이상 차이). 삼중 포함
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


H26 = 26
def ha_flags(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(c)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(c)): ho[i] = (ho[i-1]+hc[i-1])/2
    bear = hc <= ho; flip = np.zeros(len(c), bool); flip[1:] = bear[1:] & ~bear[:-1]
    return bear, flip
def dedup(ts):
    out = []; last = -99
    for t in ts:
        if t - last >= 13: out.append(t); last = t
    return out
GROUPS = ["기준(아무 주)", "삼중 하락 단독", "하락다이버 단독",
          "초고점 최근(5주 안) 단독", "초고점+삼중", "초고점+하락다이버",
          "8주 25%↑ 급등 단독", "급등+삼중", "급등+하락다이버",
          "1년+100%↑ 단독", "1년+100%↑ +삼중", "1년+100%↑ +하락다이버",
          "주봉HA 음봉전환 단독", "HA음봉전환+삼중", "HA음봉전환+하락다이버",
          "삼중+10주선 이탈", "삼중+초고점+급등", "삼중+초고점+HA음봉전환", "초고점+급등 단독", "초고점+급등+HA음봉전환 단독"]
R = {g: [] for g in GROUPS}
for s_ in T:
    try:
        df = yf.download(s_, period="max", interval="1wk", auto_adjust=True, progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if len(df) < 300: continue
        o, hi, lo, c = df["Open"].values, df["High"].values, df["Low"].values, df["Close"].values
    except Exception as e:
        print("skip", s_, e); continue
    n = len(c); r14 = wilder(c, 14)
    mu = pd.Series(c).rolling(20).mean().values; sd = pd.Series(c).rolling(20).std().values
    hv = (hi >= mu+2*sd) & (r14 >= 80)
    hot = np.zeros(n, bool)
    for t in range(n): hot[t] = hv[max(0, t-4):t+1].any()
    bearHA, flipHA = ha_flags(o, hi, lo, c)
    ma10 = pd.Series(c).rolling(10).mean().values
    ev, _ = events(hi, lo, c, False)
    bearS = set(e[0] for e in ev); triS = set(e[0] for e in ev if e[2])
    def out(t):
        e0 = c[t]; return (np.min(lo[t+1:t+H26+1])/e0-1, c[t+H26]/e0-1)
    surge = lambda t: t >= 8 and c[t]/c[t-8]-1 > .25
    yr = lambda t: t >= 52 and c[t]/c[t-52]-1 >= 1.0
    cond = {
        "기준(아무 주)": lambda t: True,
        "삼중 하락 단독": lambda t: t in triS, "하락다이버 단독": lambda t: t in bearS,
        "초고점 최근(5주 안) 단독": lambda t: hot[t], "초고점+삼중": lambda t: hot[t] and t in triS, "초고점+하락다이버": lambda t: hot[t] and t in bearS,
        "8주 25%↑ 급등 단독": surge, "급등+삼중": lambda t: surge(t) and t in triS, "급등+하락다이버": lambda t: surge(t) and t in bearS,
        "1년+100%↑ 단독": yr, "1년+100%↑ +삼중": lambda t: yr(t) and t in triS, "1년+100%↑ +하락다이버": lambda t: yr(t) and t in bearS,
        "주봉HA 음봉전환 단독": lambda t: flipHA[t], "HA음봉전환+삼중": lambda t: flipHA[t] and t in triS, "HA음봉전환+하락다이버": lambda t: flipHA[t] and t in bearS,
        "삼중+10주선 이탈": lambda t: t in triS and not np.isnan(ma10[t]) and c[t] < ma10[t],
        "삼중+초고점+급등": lambda t: t in triS and hot[t] and surge(t), "삼중+초고점+HA음봉전환": lambda t: t in triS and hot[t] and flipHA[t],
        "초고점+급등 단독": lambda t: hot[t] and surge(t), "초고점+급등+HA음봉전환 단독": lambda t: hot[t] and surge(t) and flipHA[t]}
    for g in GROUPS:
        f = cond[g]; ts = dedup([t for t in range(60, n-H26-1) if f(t)])
        for t in ts: R[g].append(out(t))
print("주봉 · 128종목 · 신호 주 종가 기준 26주 · 같은 종목에서 13주 안에 이어진 신호는 한 번으로 셈\n")
print("%-30s %6s | %8s %8s %8s | %8s %8s" % ("조합", "사례", "-10%↓", "-15%↓", "-20%↓", "26주뒤중앙", "오른비율"))
for g in GROUPS:
    a = np.array(R[g])
    if len(a) < 5: print("%-30s %6d | (표본 부족)" % (g, len(a))); continue
    d = a[:, 0]; r = a[:, 1]
    print("%-30s %6d | %7.0f%% %7.0f%% %7.0f%% | %+8.1f%% %7.0f%%" % (g, len(a), 100*(d <= -.1).mean(), 100*(d <= -.15).mean(), 100*(d <= -.2).mean(), np.median(r)*100, 100*(r > 0).mean()))
