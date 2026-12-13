# 주봉 초저점(RSI14<=30 + 저가<=볼린저하단) 매수 성적. 128개 미국 종목, 신호 다음 주 시가 매수 (수수료 제외)
# 변형: 약한 저점(RSI 30~40), 장기 우상향(40주선이 26주 전보다 높음) vs 우하향, 초저점 뒤 주봉 하이킨아시 양봉 전환을 기다렸다 산 경우(+음봉 전환 때 매도)
import yfinance as yf, pandas as pd, numpy as np, warnings
import urllib.request, random
def univ():
    out = []
    for u, col, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 0, 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 0, 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", u, repr(ex))
    return out

warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def wilder(c, L):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; up = max(d, 0); dn = max(-d, 0)
        if i <= L:
            g += up; l += dn
            if i < L: continue
            g /= L; l /= L
        else: g = (g*(L-1)+up)/L; l = (l*(L-1)+dn)/L
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r
def ha(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(c)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(c)): ho[i] = (ho[i-1]+hc[i-1])/2
    return ho, hc
U = univ(); random.seed(5); RND = random.sample(U, min(300, len(U)))
CASES = [("초저점", lambda up: True), ("초저점+40주선 우상향", lambda up: up is True), ("초저점+40주선 우하향", lambda up: up is False)]
EXI = [("13주 보유(손절없음)", 13, None), ("13주+손절-15%", 13, .15), ("26주+손절-20%", 26, .20), ("26주+손절-30%", 26, .30)]
def run(tick, label):
    R = {(a, b[0]): [] for a, _ in CASES for b in EXI}; B = []
    for i in range(0, len(tick), 40):
        part = tick[i:i+40]
        try: df = yf.download(part, period="max", interval="1wk", auto_adjust=False, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Close", "High", "Low", "Open"]).iloc[:-1]
                if len(x) < 150: continue
                o = x.Open.to_numpy(); h = x.High.to_numpy(); l = x.Low.to_numpy(); c = x.Close.to_numpy(); n = len(c)
                r14 = wilder(c, 14); ma40 = pd.Series(c).rolling(40).mean().to_numpy(); lastlow = -99
                for k in range(60, n-27):
                    w = c[k-19:k+1]; mu = w.mean(); sd = w.std(ddof=1)
                    if not (l[k] <= mu-2*sd and r14[k] <= 30): continue
                    if k - lastlow <= 2: lastlow = k; continue
                    lastlow = k
                    ent = o[k+1] * 1.0
                    up = bool(ma40[k] > ma40[k-26]) if not np.isnan(ma40[k]) else None
                    for nm, f in CASES:
                        if not f(up): continue
                        for en, T, sl in EXI:
                            px = None
                            if sl:
                                for j in range(k+1, k+1+T):
                                    if l[j] <= ent*(1-sl): px = min(o[j], ent*(1-sl)); break
                            if px is None: px = c[k+T]
                            R[(nm, en)].append(px/ent - 1)
                for k in range(60, n-27): B.append(c[k+13]/o[k+1]-1)
            except Exception as ex: pass
    print("\n[%s] 종목 %d개 · 주봉 초저점 다음 주 시가 매수 · 기준(아무 주 13주 보유) 승률 %.1f%% 평균 %.1f%%" % (label, len(tick), (np.array(B) > 0).mean()*100, np.mean(B)*100))
    for en, T, sl in EXI:
        print(" ", en)
        for nm, _ in CASES:
            a = np.array(R[(nm, en)])
            if len(a): print("    %-24s n=%5d 승률 %4.1f%% 평균 %5.1f%% 중앙 %5.1f%% 최악 %6.1f%%" % (nm, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a.min()*100))
run(T, "우량주 128개")
run(RND, "무작위 상장 종목")
