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
                cs["w_ma"] = bool(c[j] > m100[j] and m100[j] > m100[j-20]); cs["w_r26"] = bool(c[j] > c[j-130]); cs["w_r52"] = bool(c[j] > c[j-252]); cs["w_ch"] = float(ch130); cs["w_er"] = float(er130)
                cs["w_m130"] = bool(m130[j] > m130[j-20])
                cs["brk"] = bool(c[j] >= np.nanmax(c[j-30:j])); cs["brk60"] = bool(c[j] >= np.nanmax(c[j-60:j])); cs["m20up"] = bool(m20[j] > m20[j-20]); cs["f_m50"] = bool(c[j] > m50[j]); cs["f_m50up"] = bool(m50[j] > m50[j-10]); cs["f_m20up"] = bool(m20[j] > m20[j-20]); cs["f_r30"] = bool(c[j] > c[j-30]); cs["f_hi"] = bool(c[j] >= 0.9*np.nanmax(c[j-60:j+1])); cases["ok" if chop[j] <= 50 else "no"].append(cs); j = max(k+1, j+1)
            else: j += 1

def st(z):
    z = [q for q in z if q["dn"]]; r = np.array([q["r"] for q in z])
    return {"n": len(r), "win": round(float((r > 0).mean()*100), 1), "avg": round(float(r.mean()), 2), "med": round(float(np.median(r)), 2), "loss10": round(float((r <= -10).mean()*100), 1)}
no = cases["no"]; ok = cases["ok"]; al = ok + no
def pick(f): return [q for q in al if f(q)]
res = {"전체(필터 없음)": st(al), "현재규칙(CHOP30<=50)": st(ok)}
C = {"주봉: 100일선 위+우상향": lambda q: q["w_ma"], "6개월 전보다 위": lambda q: q["w_r26"], "1년 전보다 위": lambda q: q["w_r52"], "6개월 CHOP<=55": lambda q: q["w_ch"] <= 55, "6개월 CHOP<=60": lambda q: q["w_ch"] <= 60,
     "6개월 방향효율>=0.2": lambda q: q["w_er"] >= 0.2, "130일선 우상향": lambda q: q["w_m130"],
     "주봉: 100일선위우상향+6개월전보다위": lambda q: q["w_ma"] and q["w_r26"],
     "주봉조합 + 일봉CHOP<=50": lambda q: q["w_ma"] and q["w_r26"] and q["ch"] <= 50,
     "6개월CHOP<=55 + 6개월전보다위": lambda q: q["w_ch"] <= 55 and q["w_r26"]}
for l, f in C.items(): res[l] = st(pick(f))
print(json.dumps(res, ensure_ascii=False))
want = {}
for q in al:
    if q["s"] in ("ABBV", "AXP", "DDOG"):
        want.setdefault(q["s"], []).append({"d": q["d"], "일봉CHOP": q["ch"], "r": q["r"], "w_ma": q["w_ma"], "r26": q["w_r26"], "wch": round(q["w_ch"]), "현재통과": q["ch"] <= 50})
print(json.dumps({k: sorted(v, key=lambda z: z["d"])[-8:] for k, v in want.items()}, ensure_ascii=False))
