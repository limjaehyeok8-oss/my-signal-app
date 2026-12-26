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
rows = []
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
        s = pd.Series(c); m200 = s.rolling(200).mean().values
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        stt = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(stt/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        hi250 = pd.Series(h).rolling(250).max().values; lo250 = pd.Series(l).rolling(250).min().values
        bx = np.full(n, np.nan); bx[249:] = (hi250[249:]/lo250[249:]-1)*100
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna(); wn = len(W)
        wpos = pd.Series(np.arange(n), index=x.index).resample("W-FRI").last().dropna().astype(int).values
        wl = W.Low.values; wc = W.Close.values; wm = smma(wc); w40 = pd.Series(wc).rolling(40).mean().values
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
                r6 = float((c[e0+126]/ep-1)*100) if e0+126 < n else None
                if chop[j] > 50 or bx[j] < 50 or wdn[q]: q = max(q+1, qe+1); continue
                f = {"t": t, "r": r, "dn": done, "r6": r6,
                     "chop": float(chop[j]), "bw": float(bx[j]),
                     "s40": float((w40[q]/w40[q-10]-1)*100),
                     "s40_4": float((w40[q]/w40[q-4]-1)*100),
                     "px40": float((wc[q]/w40[q]-1)*100),
                     "d52": float((c[j]/hi250[j]-1)*100),
                     "m200s": float((m200[j]/m200[j-126]-1)*100) if j >= 326 and not np.isnan(m200[j-126]) else None,
                     "run": float((wc[q]/wc[max(0,q-8)]-1)*100),
                     "dn26": float((wc[q]/np.nanmax(wc[max(0,q-26):q+1])-1)*100),
                     "below": int(next((b for b in range(1, q) if not (wm[q-b] < w40[q-b])), q)) - 1,
                     "ll26": float((wl[q-25:q+1].min()/wl[q-51:q-25].min()-1)*100) if q >= 52 else None,
                     "ll13": float((wl[q-12:q+1].min()/wl[q-25:q-12].min()-1)*100) if q >= 52 else None,
                     "ll52": float((wl[q-51:q+1].min()/wl[max(0,q-103):q-51].min()-1)*100) if q >= 104 else None,
                     "yr": int(x.index[j].year)}
                rows.append(f); q = max(q+1, qe+1)
            else: q += 1
df = pd.DataFrame(rows); print("N", len(df), "win", round((df.r>0).mean()*100,1), "avg", round(df.r.mean(),1), "med", round(df.r.median(),1), "r6avg", round(df.r6.mean(),1), "r6up", round((df.r6.dropna()>0).mean()*100,1), "bigloss(<=-15)", round((df.r<=-15).mean()*100,1))
def show(name, mask):
    a = df[mask]; b = df[~mask]
    def st(z): 
        z6 = z.r6.dropna()
        return "n%d win%.0f avg%+.1f med%+.1f r6up%.0f r6avg%+.1f big%.0f" % (len(z), (z.r>0).mean()*100, z.r.mean(), z.r.median(), (z6>0).mean()*100 if len(z6) else 0, z6.mean() if len(z6) else 0, (z.r<=-15).mean()*100)
    print("%-26s KEEP %s | CUT %s" % (name, st(a), st(b)))
print("below 분포", df.below.describe().round(1).to_dict())
for lo, hi in [(0, 4), (4, 8), (8, 13), (13, 26), (26, 52), (52, 999)]:
    show("아래 있던 기간 %d~%d주 (KEEP)" % (lo, hi), (df.below >= lo) & (df.below < hi))
for m in [4, 8, 13, 26]:
    show("아래 %d주 이상" % m, df.below >= m)
ok = df.below >= 13; show("13주↑ & 40주선 하락컷", ok & (df.s40 >= -3))
for yr in sorted(df.yr.unique()):
    z = df[(df.yr == yr) & ok]; print("year", yr, "n", len(z), "win", round((z.r>0).mean()*100) if len(z) else 0, "avg", round(z.r.mean(),1) if len(z) else 0)
