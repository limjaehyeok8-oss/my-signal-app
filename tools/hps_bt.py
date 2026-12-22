# 🌋 고점매도 신호(앱 기준) 뒤 성적: 주봉 과열(RSI14>=70 + 고가>=볼린저상단 20·2)이 최근 1~2주 안에 처음 시작 + 일봉 하이킨아시가 양봉→음봉으로 바뀐 날.
# 신호 다음 거래일 시가 진입(수수료 제외). 128개 미국 종목, 최대 기간. 20거래일(≈4주)·65거래일(≈13주) 뒤 수익률, 65일 안 최저(낙폭).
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
def hot(wc, wh):                                  # 주봉 과열 여부 배열
    r = wilder(wc, 14); n = len(wc); a = np.zeros(n, bool)
    for k in range(20, n):
        w = wc[k-19:k+1]; a[k] = wh[k] >= w.mean()+2*w.std(ddof=1) and r[k] >= 70
    return a
G = ["아무 날(기준)", "일봉 꺾임만(주봉 과열 아님)", "🌋 고점매도(과열+일봉 꺾임)"]
R = {g: [] for g in G}; DD = {g: [] for g in G}
H1, H2 = 20, 65
for i in range(0, len(T), 40):
    part = T[i:i+40]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Close", "High", "Low", "Open"]); n = len(x)
            if n < 800: continue
            o = x.Open.to_numpy(); h = x.High.to_numpy(); l = x.Low.to_numpy(); c = x.Close.to_numpy()
            ho, hc = ha(o, h, l, c); bear = hc <= ho; flip = np.zeros(n, bool); flip[1:] = bear[1:] & ~bear[:-1]
            wk = x.index.to_period("W-SUN"); wid = pd.factorize(wk)[0]; nw = wid[-1]+1
            first = np.zeros(nw, int); last = np.zeros(nw, int)
            for d in range(n - 1, -1, -1): first[wid[d]] = d
            for d in range(n): last[wid[d]] = d
            wh_f = np.array([h[first[w]:last[w]+1].max() for w in range(nw)]); wc_f = np.array([c[last[w]] for w in range(nw)])
            hot_f = hot(wc_f, wh_f)
            def add(g, d):
                if d < 260 or d + H2 + 1 >= n: return
                e0 = o[d+1]
                if e0 <= 0: return
                R[g].append((c[d+H1+1]/e0-1, c[d+H2+1]/e0-1)); DD[g].append(l[d+1:d+H2+2].min()/e0-1)
            for d in range(260, n-H2-2, 3): add(G[0], d)
            lastsig = -99
            for d in range(260, n-H2-2):
                if not flip[d]: continue
                w = wid[d]
                if not (hot_f[w] or hot_f[w-1] or (w >= 2 and hot_f[w-2])): add(G[1], d); continue   # 빠른 걸러내기
                wc = wc_f[:w+1].copy(); wh = wh_f[:w+1].copy(); wc[w] = c[d]; wh[w] = h[first[w]:d+1].max()   # 그날까지의 주봉(진행 중인 주 포함)
                a = hot(wc[-120:], wh[-120:]); m = len(a)
                edge = any(a[j] and not a[j-1] for j in (m-2, m-1))
                if edge:
                    if d - lastsig > 10: add(G[2], d)
                    lastsig = d
                else: add(G[1], d)
        except Exception as ex: print("오류", t, repr(ex))
print("종목 %d개 · 일봉 · 신호 다음 거래일 시가 기준 · %d일 ≈ 4주, %d일 ≈ 13주\n" % (len(T), H1, H2))
for g in G:
    a = np.array(R[g]); d = np.array(DD[g])
    if len(a) == 0: continue
    print("%-30s n=%6d | 4주 평균 %5.1f%% 중앙 %5.1f%% 오른비율 %4.1f%% | 13주 평균 %5.1f%% 중앙 %5.1f%% 오른비율 %4.1f%% | 13주 안 최저 중앙 %5.1f%% | -10%%이하 %4.1f%% | -20%%이하 %4.1f%% | -30%%이하 %4.1f%%" % (g, len(a), a[:,0].mean()*100, np.median(a[:,0])*100, (a[:,0] > 0).mean()*100, a[:,1].mean()*100, np.median(a[:,1])*100, (a[:,1] > 0).mean()*100, np.median(d)*100, (d <= -.1).mean()*100, (d <= -.2).mean()*100, (d <= -.3).mean()*100))
