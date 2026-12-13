# 중기 판정 후보: 주봉 하이킨아시 음봉→양봉 전환에서 매수 (124개 미국 종목, 신호 다음 주 시가 매수)
# 비교: 아무 주나 / 전환 / 전환+40주선 위 / 전환+월봉 양봉 / 양봉 유지 중 / 음봉 중. 13·26주 뒤 수익률과 그 사이 최저점, 그리고 '음봉 전환시 매도' 방식 성적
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
G = ["아무 주(기준)", "음봉→양봉 전환", "전환 + 종가가 40주선 위", "전환 + 40주선 아래", "전환 + 월봉 양봉", "전환 + 월봉 음봉", "양봉 유지 중(전환 아님)", "음봉 중"]
R = {g: [] for g in G}; TR = []
def mono(x):
    m = x.resample("ME").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    ho, hc = ha(m.Open.values, m.High.values, m.Low.values, m.Close.values)
    return pd.Series(hc > ho, index=m.index)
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
            ma = pd.Series(c).rolling(40).mean().to_numpy()
            mb = mono(x); mbull = [bool(mb[:d].iloc[-1]) if len(mb[:d]) else False for d in x.index]
            last = {g: -99 for g in G}; pos = None
            for k in range(60, n-27):
                e = o[k+1]
                if e <= 0: continue
                r13 = c[k+13]/e-1; r26 = c[k+26]/e-1; lo = l[k+1:k+27].min()/e-1
                flip = bull[k] and not bull[k-1]
                fl = {"아무 주(기준)": True, "음봉→양봉 전환": flip, "전환 + 종가가 40주선 위": flip and c[k] > ma[k], "전환 + 40주선 아래": flip and c[k] <= ma[k],
                      "전환 + 월봉 양봉": flip and mbull[k], "전환 + 월봉 음봉": flip and not mbull[k], "양봉 유지 중(전환 아님)": bull[k] and not flip, "음봉 중": not bull[k]}
                for g, ok in fl.items():
                    if ok and (g in ("아무 주(기준)", "양봉 유지 중(전환 아님)", "음봉 중") or k-last[g] >= 4):
                        last[g] = k; R[g].append((r13, r26, lo))
                if flip and pos is None: pos = k+1
                if pos is not None and (not bull[k] and bull[k-1]):
                    TR.append((o[k+1]/o[pos]-1, k+1-pos, c[k] > ma[k])); pos = None
        except Exception as ex: print("오류", t, repr(ex))
print("종목 %d개 · 주봉 · 신호 다음 주 시가 매수 (수수료 제외)\n" % len(T))
print("[고정 보유] 13주·26주 뒤 수익률과 보유 중 최저점")
for g in G:
    a = np.array(R[g])
    if len(a) == 0: continue
    print("  %-22s n=%6d | 13주 승률 %4.1f%% 평균 %5.1f%% 중앙 %5.1f%% | 26주 승률 %4.1f%% 평균 %5.1f%% 중앙 %5.1f%% | 보유중 최저 중앙 %5.1f%% (-20%%↓ %4.1f%%)" % (
        g, len(a), (a[:,0] > 0).mean()*100, a[:,0].mean()*100, np.median(a[:,0])*100, (a[:,1] > 0).mean()*100, a[:,1].mean()*100, np.median(a[:,1])*100, np.median(a[:,2])*100, (a[:,2] <= -0.2).mean()*100))
print("\n[전환 때 사고 음봉 전환 때 파는 방식]")
for nm, f in (("전체", lambda z: True), ("40주선 위에서 산 것", lambda z: z[2]), ("40주선 아래에서 산 것", lambda z: not z[2])):
    a = np.array([z for z in TR if f(z)])
    if len(a): print("  %-18s 거래 %d건 승률 %.1f%% 평균 %.1f%% 중앙 %.1f%% 평균보유 %.0f주 평균이익 %.1f%% 평균손실 %.1f%%" % (nm, len(a), (a[:,0] > 0).mean()*100, a[:,0].mean()*100, np.median(a[:,0])*100, a[:,1].mean(), a[a[:,0] > 0,0].mean()*100, a[a[:,0] <= 0,0].mean()*100))
