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
WATCH = "OXY CSCO FCX AAPL HOOD ARM PLTR AVGO KLAC DELL TTD COIN".split()
FN = ["필터 없음", "F1 2년 고점의 75% 이상", "F2 2년 고점의 85% 이상", "F3 2년 수익률 > 0", "F4 2년 수익률 > +20%", "F5 최근 6개월 고점이 직전 1년 고점 돌파", "F6 52주 고점이 최근 26주 안", "F7 2년 고점의 85%↑ & 2년 수익률>0"]
EXS = ["현재(기울기<0)", "50선 이탈", "55일 저가"]
res = {}; show = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c); idx = x.index
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c); w = np.arange(130)-64.5; t130 = np.full(n, np.nan); t130[129:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        ent = np.zeros(n, bool); ent[1:] = (sl[1:] >= 1) & (sl[:-1] < 1); ent &= (c > m200) & (chop <= 50) & (t130 >= 10) & (bx >= 60); ent[20:] &= (m200[20:] > m200[:-20])
        def feat(j):
            hi2 = h[j-499:j+1].max(); r2 = c[j]/c[j-500]-1; hi6 = h[j-129:j+1].max(); hi_prev = h[j-379:j-129].max(); am = int(np.argmax(h[j-249:j+1]))
            return {"2년고점대비%": round(float((c[j]/hi2-1)*100)), "2년수익률%": round(float(r2*100)), "6개월고점>직전1년": bool(hi6 > hi_prev), "52주고점후 주": round((249-am)/5), "1년박스%": round(float(bx[j]))}, [True, c[j] >= .75*hi2, c[j] >= .85*hi2, r2 > 0, r2 > .2, hi6 > hi_prev, am >= 120, (c[j] >= .85*hi2) and r2 > 0]
        j = 500
        while j < n-2:
            if not ent[j]: j += 1; continue
            ft, flags = feat(j)
            if t in WATCH and idx[j].year >= 2025: show.append({"종목": t, "날짜": idx[j].strftime("%Y-%m-%d"), **ft, "통과": "".join("O" if f else "x" for f in flags[1:])})
            for ex in EXS:
                e0 = j+1; k = e0; done = False
                while k < n-1:
                    stp = (sl[k] < 0) if ex == EXS[0] else ((c[k] < m50[k]) if ex == EXS[1] else (c[k] < lo55[k]))
                    if stp: done = True; break
                    k += 1
                xi = min(k+1, n-1)
                if done:
                    r = float((o[xi]/o[e0]*(1-FEE)**2-1)*100)
                    for fi, f in enumerate(FN):
                        if flags[fi]: res.setdefault((f, ex), []).append(r)
                        else: res.setdefault(("[걸러진것] "+f, ex), []).append(r)
            j += 8
for s_ in show: print(json.dumps(s_, ensure_ascii=False))
print("## 필터 순서: F1 F2 F3 F4 F5 F6 F7 (O=통과 x=탈락)")
for f in FN:
    for ex in EXS:
        for pre in ("", "[걸러진것] "):
            v = res.get((pre+f, ex), [])
            if len(v) < 20 or (pre and f == FN[0]): continue
            r = np.array(v); print(json.dumps({"필터": pre+f, "청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),1), "합계": round(float(r.sum())), "큰손실": round(float((r<=-10).mean()*100),1), "큰이익30": round(float((r>=30).mean()*100),1)}, ensure_ascii=False))
