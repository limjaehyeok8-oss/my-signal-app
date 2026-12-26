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
        bx = (hi250/lo250-1)*100
        W = x.resample("W-FRI").agg({"Close":"last"}).dropna(); wc = W.Close.values; wm = smma(wc); w40 = pd.Series(wc).rolling(40).mean().values
        wpos = pd.Series(np.arange(n), index=x.index).resample("W-FRI").last().dropna().astype(int).values
        # 현재 규칙(주봉 7SMMA x 40주선) 진입일
        cur = set()
        for q in range(45, len(wc)):
            if wm[q] > w40[q] and wm[q-1] <= w40[q-1]: cur.add(int(wpos[q]))
        wx = sorted(int(wpos[q]) for q in range(45, len(wc)) if wc[q] > w40[q] and wc[q-1] <= w40[q-1])
        sm = sorted(cur); last_ex = -1
        for j in wx:
            if j < 255 or j >= n-2 or j <= last_ex: continue
            e0 = j+1; ep = o[e0]; k = e0
            while k < n-1 and not (c[k] < lo55[k]): k += 1
            done = k < n-1; ex = min(k+1, n-1)
            r = (o[ex]/ep*(1-FEE)**2-1)*100 if done else (c[-1]/ep-1)*100
            r6 = float((c[e0+126]/ep-1)*100) if e0+126 < n else None
            ok = chop[j] <= 50 and bx[j] >= 50
            near = any(abs(j-cj) <= 5 for cj in sm)
            rows.append({"t": t, "r": r, "r6": r6, "ok": ok, "near": near, "yr": int(x.index[j].year), "gap": float((m200[j]/m200[j-20]-1)*100)})
            last_ex = ex
df = pd.DataFrame(rows)
def st(z):
    z6 = z.r6.dropna()
    return "n%d win%.0f avg%+.1f med%+.1f r6up%.0f r6med%+.1f big%.0f" % (len(z), (z.r>0).mean()*100, z.r.mean(), z.r.median(), (z6>0).mean()*100 if len(z6) else 0, z6.median() if len(z6) else 0, (z.r<=-15).mean()*100)
print("주봉 종가가 40주선 위로(필터 없음)", st(df)); print("  + 횡보지수·박스폭 필터", st(df[df.ok]))
print("  + 필터 + 200일선 20일 상승", st(df[df.ok & (df.gap > 0)])); print("  + 필터 + 200일선 20일 하락", st(df[df.ok & (df.gap <= 0)]))
print("현재 규칙(주봉 7SMMA×40주선)과 같은 시기(5일 이내) + 필터", st(df[df.ok & df.near])); print("현재 규칙과 다른 것 + 필터", st(df[df.ok & ~df.near]))
for yr in sorted(df.yr.unique()):
    z = df[(df.yr == yr) & df.ok]; print("year", yr, "n", len(z), "win", round((z.r>0).mean()*100) if len(z) else 0, "avg", round(z.r.mean(),1) if len(z) else 0)
