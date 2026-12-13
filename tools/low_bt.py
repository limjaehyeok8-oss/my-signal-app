# 주봉 초저점(RSI14<=30 + 저가<=볼린저하단) 매수 성적. 128개 미국 종목, 신호 다음 주 시가 매수 (수수료 제외)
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
G = ["아무 주(기준)", "초저점(RSI≤30+볼린저 하단)", "초저점 · 40주선 우상향", "초저점 · 40주선 우하향", "약한 저점(RSI 30~40)", "초저점 첫 신호만(이번 하락장 1번째)", "초저점 2번째 이상(같은 하락장)"]
R = {g: [] for g in G}; EX = []
for i in range(0, len(T), 40):
    part = T[i:i+40]
    try: df = yf.download(part, period="max", interval="1wk", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Close", "High", "Low", "Open"]).iloc[:-1]
            if len(x) < 150: continue
            o = x.Open.to_numpy(); h = x.High.to_numpy(); l = x.Low.to_numpy(); c = x.Close.to_numpy(); n = len(c)
            r14 = wilder(c, 14); ma40 = pd.Series(c).rolling(40).mean().to_numpy(); ho, hc = ha(o, h, l, c); bull = hc > ho
            lv = np.zeros(n, int)
            for k in range(20, n):
                w = c[k-19:k+1]; mu = w.mean(); sd = w.std(ddof=1)
                if l[k] <= mu-2*sd: lv[k] = 2 if r14[k] <= 30 else (1 if r14[k] <= 40 else 0)
            last = {g: -99 for g in G}; epi = 0; lastlow = -99
            for k in range(60, n-27):
                e = o[k+1]
                if e <= 0: continue
                r = (c[k+4]/e-1, c[k+13]/e-1, c[k+26]/e-1, l[k+1:k+27].min()/e-1)
                R["아무 주(기준)"].append(r)
                if lv[k] == 2 and k - lastlow > 2:                         # 새 에피소드의 첫 주
                    up = bool(ma40[k] > ma40[k-26]) if not np.isnan(ma40[k]) and k >= 66 else None
                    if k - lastlow > 26: epi = 0                            # 26주 넘게 조용했으면 새 하락장
                    epi += 1
                    R["초저점(RSI≤30+볼린저 하단)"].append(r)
                    if up is True: R["초저점 · 40주선 우상향"].append(r)
                    if up is False: R["초저점 · 40주선 우하향"].append(r)
                    R["초저점 첫 신호만(이번 하락장 1번째)" if epi == 1 else "초저점 2번째 이상(같은 하락장)"].append(r)
                    # 초저점 뒤 8주 안에 주봉 양봉 전환을 기다렸다 사서 음봉 전환 때 매도
                    for q in range(k+1, min(k+9, n-2)):
                        if bull[q] and not bull[q-1]:
                            ent = o[q+1]; ex = None
                            for z in range(q+1, n-1):
                                if not bull[z] and bull[z-1]: ex = o[z+1]; break
                            if ex: EX.append((ex/ent-1, z-q))
                            break
                if lv[k] == 2 or lv[k] == 1: lastlow = k if lv[k] == 2 else lastlow
                if lv[k] == 1 and k - last["약한 저점(RSI 30~40)"] > 2: R["약한 저점(RSI 30~40)"].append(r)
                if lv[k] == 1: last["약한 저점(RSI 30~40)"] = k
        except Exception as ex: print("오류", t, repr(ex))
print("종목 %d개 · 주봉 · 신호 다음 주 시가 매수\n" % len(T))
print("[고정 보유] 4·13·26주 뒤 (승률/평균/중앙)  · 보유중 최저(중앙)")
for g in G:
    a = np.array(R[g])
    if len(a) == 0: continue
    f = lambda j: "%4.1f%%/%5.1f%%/%5.1f%%" % ((a[:,j] > 0).mean()*100, a[:,j].mean()*100, np.median(a[:,j])*100)
    print("  %-34s n=%6d | 4주 %s | 13주 %s | 26주 %s | 최저 %5.1f%%" % (g, len(a), f(0), f(1), f(2), np.median(a[:,3])*100))
a = np.array(EX)
if len(a): print("\n[초저점 뒤 8주 안에 주봉 양봉 전환 → 사서 음봉 전환 때 매도] 거래 %d건 승률 %.1f%% 평균 %.1f%% 중앙 %.1f%% 평균보유 %.0f주 평균이익 %.1f%% 평균손실 %.1f%%" % (len(a), (a[:,0] > 0).mean()*100, a[:,0].mean()*100, np.median(a[:,0])*100, a[:,1].mean(), a[a[:,0] > 0,0].mean()*100, a[a[:,0] <= 0,0].mean()*100))
