# 하락장 -> 상승장 전환 순간 매수 성적 (주봉, 128개 미국 종목, 신호 다음 주 시가 매수)
# 하락장: 종가가 40주선 아래에 10주 이상 있었고, 52주 고점 대비 -20% 이하까지 빠졌던 상태
# 전환 A: 종가가 40주선을 아래->위로 돌파 / B: A + 하이킨아시 주봉 양봉 / C: A + 40주선 기울기도 상승(4주 전보다 높음) / D: B+C
# 청산(참고): 종가가 40주선 아래로 다시 내려오면 다음 주 시가 매도
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def ha(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(c)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(c)): ho[i] = (ho[i-1]+hc[i-1])/2
    return ho, hc
G = ["아무 주(기준)", "하락장 중 아무 주", "A 40주선 상향 돌파", "B 돌파 + 하이킨 양봉", "C 돌파 + 40주선도 상승", "D 돌파 + 하이킨 + 선 상승"]
R = {g: [] for g in G}; TR = {g: [] for g in G}
for i in range(0, len(T), 40):
    part = T[i:i+40]
    try: df = yf.download(part, period="max", interval="1wk", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Close", "High", "Low", "Open"]).iloc[:-1]
            if len(x) < 150: continue
            o = x.Open.to_numpy(); h = x.High.to_numpy(); l = x.Low.to_numpy(); c = x.Close.to_numpy(); n = len(c)
            ho, hc = ha(o, h, l, c); bull = hc > ho
            ma = pd.Series(c).rolling(40).mean().to_numpy(); hi52 = pd.Series(h).rolling(52).max().to_numpy()
            last = {g: -99 for g in G}; pos = {}
            for k in range(60, n-27):
                e = o[k+1]
                if e <= 0: continue
                below10 = all(c[k-j] < ma[k-j] for j in range(1, 11))
                deep = (c[k-10:k].min() / hi52[k-1] - 1) <= -0.20
                down = below10 and deep
                cross = down and c[k] > ma[k]
                r13 = c[k+13]/e-1; r26 = c[k+26]/e-1; lo = l[k+1:k+27].min()/e-1
                fl = {"아무 주(기준)": True, "하락장 중 아무 주": c[k] < ma[k] and deep, "A 40주선 상향 돌파": cross, "B 돌파 + 하이킨 양봉": cross and bull[k],
                      "C 돌파 + 40주선도 상승": cross and ma[k] > ma[k-4], "D 돌파 + 하이킨 + 선 상승": cross and bull[k] and ma[k] > ma[k-4]}
                for g, ok in fl.items():
                    if ok and (g in ("아무 주(기준)", "하락장 중 아무 주") or k-last[g] >= 8):
                        last[g] = k; R[g].append((r13, r26, lo))
                        if g not in ("아무 주(기준)", "하락장 중 아무 주"): pos[g] = (k+1, e)
                for g in list(pos):
                    if k > pos[g][0] and c[k] < ma[k]:
                        TR[g].append((o[k+1]/pos[g][1]-1, k+1-pos[g][0])); del pos[g]
        except Exception as ex: print("오류", t, repr(ex))
print("종목 %d개 · 주봉 · 신호 다음 주 시가 매수\n" % len(T))
print("[고정 보유] 13·26주 뒤")
for g in G:
    a = np.array(R[g])
    if len(a): print("  %-24s n=%6d | 13주 승률 %4.1f%% 평균 %5.1f%% 중앙 %5.1f%% | 26주 승률 %4.1f%% 평균 %5.1f%% 중앙 %5.1f%% | 보유중 최저 중앙 %5.1f%% (-20%%↓ %4.1f%%)" % (g, len(a), (a[:,0] > 0).mean()*100, a[:,0].mean()*100, np.median(a[:,0])*100, (a[:,1] > 0).mean()*100, a[:,1].mean()*100, np.median(a[:,1])*100, np.median(a[:,2])*100, (a[:,2] <= -0.2).mean()*100))
print("\n[40주선 아래로 내려오면 매도]")
for g in G[2:]:
    a = np.array(TR[g])
    if len(a): print("  %-24s 거래 %d건 승률 %.1f%% 평균 %.1f%% 중앙 %.1f%% 평균보유 %.0f주 평균이익 %.1f%% 평균손실 %.1f%%" % (g, len(a), (a[:,0] > 0).mean()*100, a[:,0].mean()*100, np.median(a[:,0])*100, a[:,1].mean(), a[a[:,0] > 0,0].mean()*100, a[a[:,0] <= 0,0].mean()*100))
