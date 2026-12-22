# 주봉 초고점(RSI14>=80 + 고가>=볼린저상단) 뒤 성적 — 1·2·3·4번째 이상, 2번째 이상 합산, 기간 4·13·26·52주, 낙폭. 128개 미국 종목, 신호 다음 주 시가 매수 (수수료 제외)
# 변형: 약한 저점(RSI 30~40), 장기 우상향(40주선이 26주 전보다 높음) vs 우하향, 초저점 뒤 주봉 하이킨아시 양봉 전환을 기다렸다 산 경우(+음봉 전환 때 매도)
import yfinance as yf, pandas as pd, numpy as np, warnings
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
G = ["아무 주(기준)", "초고점 1번째", "초고점 2번째", "초고점 3번째", "초고점 4번째 이상", "초고점 2번째 이상(합)"]
HZ = [4, 13, 26, 52]
R = {g: [] for g in G}
def rec(g, c, l, bi, o):
    e0 = o[bi+1]
    if e0 <= 0 or len(c) <= bi+1: return
    n = len(c)
    rets = [c[bi+h]/e0-1 if bi+h < n else np.nan for h in HZ]
    d26 = l[bi+1:bi+27].min()/e0-1 if bi+27 <= n else np.nan
    d52 = l[bi+1:bi+53].min()/e0-1 if bi+53 <= n else np.nan
    R[g].append(rets+[d26, d52])
for i in range(0, len(T), 40):
    part = T[i:i+40]
    try: df = yf.download(part, period="max", interval="1wk", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Close", "High", "Low", "Open"]).iloc[:-1]
            if len(x) < 150: continue
            o = x.Open.to_numpy(); h = x.High.to_numpy(); l = x.Low.to_numpy(); c = x.Close.to_numpy(); n = len(c)
            r14 = wilder(c, 14); hv = np.zeros(n, int)
            for k in range(20, n):
                w = c[k-19:k+1]; mu = w.mean(); sd = w.std(ddof=1)
                if h[k] >= mu+2*sd and r14[k] >= 80: hv[k] = 1
            ep = []; k = 0
            while k < n:
                if not hv[k]: k += 1; continue
                e = k; q = k; bi = k
                while q < n and q-e <= 4:
                    if hv[q]:
                        e = q
                        if h[q] >= h[bi]: bi = q
                    q += 1
                ep.append((bi, e)); k = e+1
            for k in range(60, n-5): rec(G[0], c, l, k, o)
            cnt = 0; lastend = -99
            for (bi, e) in ep:
                if e - lastend > 52: cnt = 0
                cnt += 1; lastend = e
                if bi < 60 or bi >= n-5: continue
                rec(G[min(cnt, 4)], c, l, bi, o)
                if cnt >= 2: rec(G[5], c, l, bi, o)
        except Exception as ex: print("오류", t, repr(ex))
print("종목 %d개 · 주봉 · 정점 다음 주 시가 기준 (기간 안 지난 건 제외)\n" % len(T))
for g in G:
    a = np.array(R[g], dtype=float)
    if len(a) == 0: continue
    print("■ %s  (신호 %d번)" % (g, len(a)))
    for j, hz in enumerate(HZ):
        v = a[:, j]; v = v[~np.isnan(v)]
        if len(v): print("   %2d주 뒤  n=%6d | 평균 %6.1f%% 중앙 %6.1f%% | 오른 비율 %4.1f%% | -20%%이하 마감 %4.1f%%" % (hz, len(v), v.mean()*100, np.median(v)*100, (v > 0).mean()*100, (v <= -.2).mean()*100))
    for j, nm in ((4, "26주 안"), (5, "52주 안")):
        d = a[:, j]; d = d[~np.isnan(d)]
        if len(d): print("   %s 최저  n=%6d | 중앙 %6.1f%% | -5%%이하 %4.1f%% | -10%%이하 %4.1f%% | -15%%이하 %4.1f%% | -20%%이하 %4.1f%% | -30%%이하 %4.1f%% | -40%%이하 %4.1f%% | -50%%이하 %4.1f%%" % (nm, len(d), np.median(d)*100, (d <= -.05).mean()*100, (d <= -.1).mean()*100, (d <= -.15).mean()*100, (d <= -.2).mean()*100, (d <= -.3).mean()*100, (d <= -.4).mean()*100, (d <= -.5).mean()*100))
    print()
