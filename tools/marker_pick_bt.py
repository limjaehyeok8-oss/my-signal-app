# 차트 표시 후보별 성적: 신호(하이킨아시) 매수→매도 vs 눌림(20선 기울기) 매수→매도 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
R = {}
def rec(k, e, ex, o, c):
    px0 = o[e]; px1 = o[ex] if ex < len(o) else c[-1]
    R.setdefault(k, []).append(((px1/px0*(1-FEE)*(1-FEE)-1)*100, (c[e:min(ex, len(c)-1)+1].min()/px0-1)*100, ex-e))
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 1995]
            if len(x) < 500: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        hc = (o+h+l+c)/4; ho = np.zeros(n); ho[0] = (o[0]+c[0])/2
        for k in range(1, n): ho[k] = (ho[k-1]+hc[k-1])/2
        g = hc > ho; s = pd.Series(c); m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        # A) 신호: HA 음→양 & 20선 위 = 매수, 양→음 & 20선 아래 = 매도
        hold = False; e0 = 0
        for j in range(225, n-1):
            be = g[j] and not g[j-1] and c[j] > m20[j]; se = (not g[j]) and g[j-1] and c[j] < m20[j]
            if not hold and be: hold = True; e0 = j+1
            elif hold and se: hold = False; rec("A 신호 매수→신호 매도 (하이킨아시)", e0, j+1, o, c); 
            if hold and e0 and be is False: pass
        # A2) 신호 매수 중 200일선 위·우상향일 때만
        hold = False
        for j in range(225, n-1):
            be = g[j] and not g[j-1] and c[j] > m20[j] and c[j] > m200[j] and m200[j] > m200[j-20]; se = (not g[j]) and g[j-1] and c[j] < m20[j]
            if not hold and be: hold = True; e0 = j+1
            elif hold and se: hold = False; rec("A2 신호 매수(200일선 위·우상향만)→신호 매도", e0, j+1, o, c)
        # B) 눌림: 20선 기울기 +1% 첫날(200일선 위·우상향) → 20선 기울기 마이너스
        j = 225
        while j < n-2:
            if sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]:
                k = j+1
                while k < n-1 and not (sl[k] < 0): k += 1
                rec("B 눌림 매수→눌림 매도 (20선 기울기)", j+1, min(k+1, n-1), o, c); j = max(k+1, j+1)
            else: j += 1
        # C) 눌림 매수 + 신호 매도 섞기
        j = 225
        while j < n-2:
            if sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]:
                k = j+1
                while k < n-1 and not ((not g[k]) and g[k-1] and c[k] < m20[k]): k += 1
                rec("C 눌림 매수→신호 매도 (섞기)", j+1, min(k+1, n-1), o, c); j = max(k+1, j+1)
            else: j += 1
print("128종목 일봉 전체 기간, 다음날 시가 체결, 수수료 0.25%씩")
for k in sorted(R):
    a = np.array(R[k]); r = a[:,0]; w = r[r>0]; ls = r[r<=0]
    print("%-46s n=%5d | 승률 %.1f%% 평균 %+.2f%% 중앙 %+.2f%% | 이긴 %+.1f%% 진 %+.1f%% 손익비 %.2f | 보유 %.0f일 | 보유중 -10%%↓ %.0f%%" % (k, len(a), (r>0).mean()*100, r.mean(), np.median(r), w.mean(), ls.mean(), abs(w.mean()/ls.mean()), a[:,2].mean(), (a[:,1]<=-10).mean()*100))
