# 지금 눌림 매수 규칙을 과거 차트에 적용한 사례 (횡보 필터 통과 vs 걸러진 것) → 앱 '백테스트' 탭에서 5개씩 확인. 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025; PRE = 60; POST = 12
cases = {"ok": [], "no": []}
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
        s = pd.Series(c); m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30)
        j = 225
        while j < n-2:
            if sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]:
                k = j+1
                while k < n-1 and not (sl[k] < 0): k += 1
                ex = min(k+1, n-1); done = k < n-1
                e0 = j+1; a = max(0, j-PRE); b = min(n-1, ex+POST); bs = o[e0]
                r = (o[ex]/o[e0]*(1-FEE)*(1-FEE)-1)*100 if done else (c[-1]/o[e0]-1)*100
                cs = {"s": t, "d": dts[j], "k": e0-a, "x": ex-a, "c": [round(float(v/bs*100), 1) for v in c[a:b+1]], "m": [None if np.isnan(v) else round(float(v/bs*100), 1) for v in m20[a:b+1]],
                      "ch": round(float(chop[j]), 0), "r": round(float(r), 1), "dn": 1 if done else 0, "hold": int(ex-e0)}
                m50 = s.rolling(50).mean().values
                cs["ab"]=float((c[j]/m20[j]-1)*100); m100 = s.rolling(100).mean().values; m130 = s.rolling(130).mean().values
                st130 = pd.Series(tr).rolling(130).sum().values[j]; ch130 = 100*np.log10(st130/(np.nanmax(h[j-129:j+1])-np.nanmin(l[j-129:j+1])))/np.log10(130)
                er130 = abs(c[j]-c[j-130])/np.sum(np.abs(np.diff(c[j-130:j+1])))
                hi120 = np.nanmax(h[j-119:j+1]); lo120 = np.nanmin(l[j-119:j+1]); hi250 = np.nanmax(h[j-249:j+1]); lo250 = np.nanmin(l[j-249:j+1])
                cs["rg120"] = float((hi120/lo120-1)*100); cs["rg250"] = float((hi250/lo250-1)*100); cs["ret250"] = float((c[j]/c[j-250]-1)*100); cs["ret120"] = float((c[j]/c[j-120]-1)*100)
                cs["m200s"] = float((m200[j]/m200[j-60]-1)*100)
                cs["w_ma"] = bool(c[j] > m100[j] and m100[j] > m100[j-20]); cs["w_r26"] = bool(c[j] > c[j-130]); cs["w_r52"] = bool(c[j] > c[j-252]); cs["w_ch"] = float(ch130); cs["w_er"] = float(er130)
                cs["w_m130"] = bool(m130[j] > m130[j-20])
                cs["brk"] = bool(c[j] >= np.nanmax(c[j-30:j])); cs["brk60"] = bool(c[j] >= np.nanmax(c[j-60:j])); cs["m20up"] = bool(m20[j] > m20[j-20]); cs["f_m50"] = bool(c[j] > m50[j]); cs["f_m50up"] = bool(m50[j] > m50[j-10]); cs["f_m20up"] = bool(m20[j] > m20[j-20]); cs["f_r30"] = bool(c[j] > c[j-30]); cs["f_hi"] = bool(c[j] >= 0.9*np.nanmax(c[j-60:j+1])); cases["ok" if chop[j] <= 50 else "no"].append(cs); j = max(k+1, j+1)
            else: j += 1

def st(z):
    z = [q for q in z if q["dn"]]; r = np.array([q["r"] for q in z])
    return {"n": len(r), "win": round(float((r > 0).mean()*100), 1), "avg": round(float(r.mean()), 2), "med": round(float(np.median(r)), 2), "loss10": round(float((r <= -10).mean()*100), 1)}
no = cases["no"]; ok = cases["ok"]; al = ok + no
def pick(f, src=al): return [q for q in src if f(q)]
res = {"전체": st(al), "현재규칙": st(ok)}
for t in (25, 35, 50): res["120일 고저폭>=%d%%" % t] = st(pick(lambda q, t=t: q["rg120"] >= t)); res["120일 고저폭<%d%% (제외)" % t] = st(pick(lambda q, t=t: q["rg120"] < t))
for t in (30, 45, 60): res["250일 고저폭>=%d%%" % t] = st(pick(lambda q, t=t: q["rg250"] >= t)); res["250일 고저폭<%d%% (제외)" % t] = st(pick(lambda q, t=t: q["rg250"] < t))
for t in (5, 10, 20): res["1년 수익률>=%d%%" % t] = st(pick(lambda q, t=t: q["ret250"] >= t)); res["1년 수익률<%d%% (제외)" % t] = st(pick(lambda q, t=t: q["ret250"] < t))
for t in (3, 6): res["200선 60일 상승>=%d%%" % t] = st(pick(lambda q, t=t: q["m200s"] >= t)); res["200선 60일 상승<%d%% (제외)" % t] = st(pick(lambda q, t=t: q["m200s"] < t))
res["현재규칙+250일폭>=45"] = st(pick(lambda q: q["rg250"] >= 45, ok)); res["현재규칙+1년수익>=10"] = st(pick(lambda q: q["ret250"] >= 10, ok)); res["현재규칙+250폭>=45&1년수익>=10"] = st(pick(lambda q: q["rg250"] >= 45 and q["ret250"] >= 10, ok))
res["CHOP무시:250폭>=45&1년수익>=10"] = st(pick(lambda q: q["rg250"] >= 45 and q["ret250"] >= 10))
print(json.dumps(res, ensure_ascii=False))
want = {}
for q in al:
    if (q["s"], q["d"]) in (("CSCO", "2026-02-03"), ("AXP", "2025-12-16"), ("ABBV", "2025-08-07")): want[q["s"]] = {k: round(q[k], 1) for k in ("rg120", "rg250", "ret250", "ret120", "m200s", "ch")}
print(json.dumps(want, ensure_ascii=False))
