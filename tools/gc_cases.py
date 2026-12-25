# 지금 눌림 매수 규칙을 과거 차트에 적용한 사례 (횡보 필터 통과 vs 걸러진 것) → 앱 '백테스트' 탭에서 5개씩 확인. 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()

FEE = 0.0025; PRE = 200; POST = 20; ST = 2
def smma(a, p=7):
    o = np.full(len(a), np.nan); o[p-1] = a[:p].mean()
    for i in range(p, len(a)): o[i] = (o[i-1]*(p-1)+a[i])/p
    return o
cases = {"ok": [], "ha": [], "no": []}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        dts = [d.strftime("%Y-%m-%d") for d in x.index]
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        s = pd.Series(c); m200 = s.rolling(200).mean().values; dm = smma(c)
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        stt = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(stt/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        hc = (o+h+l+c)/4; ho = np.zeros(n); ho[0] = (o[0]+c[0])/2
        for q in range(1, n): ho[q] = (ho[q-1]+hc[q-1])/2
        hadown = hc < ho
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        j = 255
        while j < n-2:
            if dm[j] > m200[j] and dm[j-1] <= m200[j-1] and c[j] > m200[j]:
                k = j+1
                while k < n-1 and not (c[k] < lo55[k]): k += 1
                ex = min(k+1, n-1); done = k < n-1
                e0 = j+1; a = max(0, j-PRE); b = min(n-1, ex+POST); bs = o[e0]
                r = (o[ex]/o[e0]*(1-FEE)*(1-FEE)-1)*100 if done else (c[-1]/o[e0]-1)*100
                yv = np.log(c[j-129:j+1]); tr130 = float(np.polyfit(np.arange(130), yv, 1)[0]*252*100)
                h250 = float((c[e0+250]/o[e0]-1)*100) if e0 + 250 < n else None
                idx = list(range(a, b+1, ST))
                cs = {"s": t, "d": dts[j], "k": (e0-a)//ST, "x": (ex-a)//ST, "c": [round(float(c[q]/bs*100), 1) for q in idx], "m": [None if np.isnan(dm[q]) else round(float(dm[q]/bs*100), 1) for q in idx],
                      "m2": [None if np.isnan(m200[q]) else round(float(m200[q]/bs*100), 1) for q in idx], "ch": round(float(chop[j]), 0), "ab": round(float((c[j]/m200[j]-1)*100), 1), "tr": round(tr130, 0),
                      "r": round(float(r), 1), "dn": 1 if done else 0, "hold": int(ex-e0) if done else int(n-1-e0), "h250": h250, "bw": round(float(bx[j]), 0)}
                g = "no" if (chop[j] > 50 or bx[j] < 50) else ("ha" if hadown[j] else "ok")
                cases[g].append(cs); j = max(k+1, j+1)
            else: j += 1
out = {}
rng = np.random.default_rng(7)
for g in ("ok", "ha", "no"):
    allc = cases[g]; rs = np.array([z["r"] for z in allc if z["dn"]])
    rec = [z for z in allc if z["d"] >= "2022-01-01"]
    idx = rng.choice(len(rec), min(60, len(rec)), replace=False); pick = sorted([rec[q] for q in idx], key=lambda z: z["d"], reverse=True)
    h2 = [z["h250"] for z in allc if z["h250"] is not None]
    out[g] = {"n": len(allc), "win": round(float((rs > 0).mean()*100), 1), "avg": round(float(rs.mean()), 2), "med": round(float(np.median(rs)), 2), "h250": round(float(np.mean(h2)), 1) if h2 else None, "cases": pick}
print(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
