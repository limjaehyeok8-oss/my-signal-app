# 지금 눌림 매수 규칙을 과거 차트에 적용한 사례 (횡보 필터 통과 vs 걸러진 것) → 앱 '백테스트' 탭에서 5개씩 확인. 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
M = ["A 20선 기울기<0 (현재)", "B 종가<20선", "C 종가<50선", "D 종가<100선(주봉20선 근사)", "E 샹들리에 3×ATR(22)", "F 고점대비 -15% 추적", "G 고점대비 -25% 추적", "H 20일 신저가 이탈", "I 55일 신저가 이탈", "J 기울기<0 그리고 종가<50선", "K 250일 보유"]
res = {m: [] for m in M}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c)
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m100 = s.rolling(100).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); atr = pd.Series(tr).rolling(22).mean().values
        lo20 = pd.Series(l).rolling(20).min().shift(1).values; lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c)
        for m in M:
            j = 255
            while j < n-2:
                if not (sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20] and chop[j] <= 50): j += 1; continue
                if np.polyfit(np.arange(130), ly[j-129:j+1], 1)[0]*252*100 < 20: j += 1; continue
                e0 = j+1; k = e0; pk = c[j]; done = False
                while k < n-1:
                    pk = max(pk, c[k]); stop = False
                    if m[0] == "A": stop = sl[k] < 0
                    elif m[0] == "B": stop = c[k] < m20[k]
                    elif m[0] == "C": stop = c[k] < m50[k]
                    elif m[0] == "D": stop = c[k] < m100[k]
                    elif m[0] == "E": stop = c[k] < np.max(h[e0:k+1]) - 3*atr[k]
                    elif m[0] == "F": stop = c[k] < pk*0.85
                    elif m[0] == "G": stop = c[k] < pk*0.75
                    elif m[0] == "H": stop = c[k] < lo20[k]
                    elif m[0] == "I": stop = c[k] < lo55[k]
                    elif m[0] == "J": stop = sl[k] < 0 and c[k] < m50[k]
                    elif m[0] == "K": stop = k - e0 >= 250
                    if stop: done = True; break
                    k += 1
                ex = min(k+1, n-1)
                r = (o[ex]/o[e0]*(1-FEE)**2-1)*100 if done else (c[-1]/o[e0]-1)*100
                res[m].append((float(r), int(ex-e0), done)); j = max(ex, j+1)
for m in M:
    v = [a for a in res[m] if a[2]]; r = np.array([a[0] for a in v]); hd = np.array([a[1] for a in v])
    print(json.dumps({"청산": m, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),2), "중앙": round(float(np.median(r)),2), "큰손실10%": round(float((r<=-10).mean()*100),1), "큰이익30%": round(float((r>=30).mean()*100),1), "합계": round(float(r.sum())), "평균보유일": round(float(hd.mean()),1), "하루평균%": round(float(r.sum()/hd.sum()),3)}, ensure_ascii=False))
