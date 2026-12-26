# 주봉 7SMMA가 40주선(=200일선)을 위로 뚫을 때 사는 장기 매수 사례 (주봉 기준). 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
FEE = 0.0025; PRE = 40; POST = 6
def smma(a, p=7):
    o = np.full(len(a), np.nan); o[p-1] = a[:p].mean()
    for i in range(p, len(a)): o[i] = (o[i-1]*(p-1)+a[i])/p
    return o
cases = {"ok": [], "ha": [], "no": [], "cut": []}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        dts = [d.strftime("%Y-%m-%d") for d in x.index]
        s = pd.Series(c); m200 = s.rolling(200).mean().values
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        stt = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(stt/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna(); wn = len(W)
        wpos = pd.Series(np.arange(n), index=x.index).resample("W-FRI").last().dropna().astype(int).values
        wc = W.Close.values; wm = smma(wc); w40 = pd.Series(wc).rolling(40).mean().values
        whc = (W.Open.values+W.High.values+W.Low.values+W.Close.values)/4; who = np.zeros(wn); who[0] = (W.Open.values[0]+wc[0])/2
        for q in range(1, wn): who[q] = (who[q-1]+whc[q-1])/2
        wdn = whc < who
        q = 45
        while q < wn-2:
            if wm[q] > w40[q] and wm[q-1] <= w40[q-1]:
                j = int(wpos[q])
                if j < 255 or j >= n-2: q += 1; continue
                e0 = j+1; ep = o[e0]; k = e0
                while k < n-1 and not (c[k] < lo55[k]): k += 1
                done = k < n-1; ex = min(k+1, n-1)
                r = (o[ex]/ep*(1-FEE)**2-1)*100 if done else (c[-1]/ep-1)*100
                qe = int(np.searchsorted(wpos, ex)); qe = min(qe, wn-1)
                a = max(0, q-PRE); b = min(wn-1, max(qe+POST, q+27))     # 매수 뒤 6개월(26주)은 항상 보이게
                h250 = float((c[e0+250]/ep-1)*100) if e0+250 < n else None
                r6 = float((c[e0+126]/ep-1)*100) if e0+126 < n else None
                cs = {"s": t, "d": dts[j], "k": q-a, "x": qe-a, "c": [round(float(v/ep*100), 1) for v in wc[a:b+1]], "m": [None if np.isnan(v) else round(float(v/ep*100), 1) for v in wm[a:b+1]],
                      "m2": [None if np.isnan(v) else round(float(v/ep*100), 1) for v in w40[a:b+1]], "ch": round(float(chop[j]), 0), "bw": round(float(bx[j]), 0),
                      "r": round(float(r), 1), "dn": 1 if done else 0, "hold": int(ex-e0) if done else int(n-1-e0), "h250": h250, "r6": None if r6 is None else round(r6, 1)}
                below = next((bb for bb in range(1, q) if not (wm[q-bb] < w40[q-bb])), q) - 1
                weak = (w40[q]/w40[q-10]-1)*100 < -3 or below < 13 or ((w40[q-10]/w40[q-36]-1)*100 > 2 and (w40[q]/w40[q-10]-1)*100 < -1)                       # 40주선 계속 하락 / 7SMMA가 아래 있던 기간 13주 미만
                g = "no" if (chop[j] > 50 or bx[j] < 50) else ("ha" if wdn[q] else ("cut" if weak else "ok"))
                cases[g].append(cs); q = max(q+1, qe+1)
            else: q += 1
out = {}
rng = np.random.default_rng(7)
for g in ("ok", "ha", "no", "cut"):
    allc = cases[g]; rs = np.array([z["r"] for z in allc if z["dn"]])
    rec = [z for z in allc if z["d"] >= "2022-01-01"]
    idx = rng.choice(len(rec), min(60, len(rec)), replace=False); pick = sorted([rec[q] for q in idx], key=lambda z: z["d"], reverse=True)
    h2 = [z["h250"] for z in allc if z["h250"] is not None]; r6s = np.array([z["r6"] for z in allc if z["r6"] is not None])
    out[g] = {"n": len(allc), "win": round(float((rs > 0).mean()*100), 1), "avg": round(float(rs.mean()), 2), "med": round(float(np.median(rs)), 2), "h250": round(float(np.mean(h2)), 1) if h2 else None, "r6n": int(len(r6s)), "r6up": round(float((r6s>0).mean()*100),1) if len(r6s) else None, "r6avg": round(float(r6s.mean()),1) if len(r6s) else None, "r6med": round(float(np.median(r6s)),1) if len(r6s) else None, "cases": pick}
print(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
