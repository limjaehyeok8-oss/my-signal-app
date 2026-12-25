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
        wcl = x['Close'].resample('W-FRI').last().dropna(); w20 = wcl.rolling(20).mean(); wlab = wcl.index.values; wcv = wcl.values; w20v = w20.values
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c)
        s = pd.Series(c); m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30)
        j = 255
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
                def lr(n):
                    y = np.log(c[j-n+1:j+1]); x = np.arange(n); b, a0 = np.polyfit(x, y, 1); fit = a0 + b*x; r2 = 1 - np.sum((y-fit)**2)/np.sum((y-y.mean())**2)
                    return float(b*252*100), float(max(r2, 0)), float((y[-1]-fit[-1])/np.std(y-fit))
                cs["sl130"], cs["r2_130"], cs["z130"] = lr(130); cs["sl250"], cs["r2_250"], cs["z250"] = lr(250)
                def hold(H):
                    if e0 + H >= n: return None
                    seg = c[e0:e0+H+1]; pk = np.maximum.accumulate(np.r_[o[e0], seg]); mdd = float(np.min(np.r_[o[e0], seg]/pk - 1)*100)
                    d = np.sign(c[e0:e0+H+1] - m20[e0:e0+H+1]); cr = int(np.sum(d[1:] * d[:-1] < 0)); uw = float(np.mean(seg < o[e0])*100)
                    return float((c[e0+H]/o[e0]-1)*100), mdd, uw, cr
                for H in (60, 120, 250): cs["h%d" % H] = hold(H)
                m100 = s.rolling(100).mean().values; m50b = s.rolling(50).mean().values
                def lr(n):
                    y = np.log(c[j-n+1:j+1]); x = np.arange(n); b, a0 = np.polyfit(x, y, 1); fit = a0 + b*x; r2 = 1 - np.sum((y-fit)**2)/np.sum((y-y.mean())**2)
                    return float(b*252*100), float(max(r2, 0))
                cs["sl130"], cs["r2_130"] = lr(130); cs["sl250"], cs["r2_250"] = lr(250); cs["ret250"] = float((c[j]/c[j-250]-1)*100); cs["ret120"] = float((c[j]/c[j-120]-1)*100)
                cs["rg120"] = float((np.nanmax(h[j-119:j+1])/np.nanmin(l[j-119:j+1])-1)*100); cs["w_ma"] = bool(c[j] > m100[j] and m100[j] > m100[j-20]); cs["m200s"] = float((m200[j]/m200[j-60]-1)*100)
                y60 = np.log(c[j-59:j+1]); sl60 = float(np.polyfit(np.arange(60), y60, 1)[0]*252*100); cs["sl60"] = sl60
                cs["gap"] = float((o[j]/c[j-1]-1)*100); cs["r5"] = float((c[j]/c[j-5]-1)*100); cs["hi130"] = float((c[j]/np.nanmax(c[j-129:j+1])-1)*100)
                cs["atr"] = float(np.mean(tr[j-19:j+1])/c[j]*100); cs["r30"] = float((c[j]/c[j-30]-1)*100); cs["r10"] = float((c[j]/c[j-10]-1)*100); cs["hi60"] = float((c[j]/np.nanmax(c[j-60:j+1])-1)*100)
                cs["sl20"] = float(sl[j]); cs["vsm200"] = float((c[j]/m200[j]-1)*100); cs["rng30"] = float((np.nanmax(h[j-29:j+1])/np.nanmin(l[j-29:j+1])-1)*100)
                cs["rg120"] = float((hi120/lo120-1)*100); cs["rg250"] = float((hi250/lo250-1)*100); cs["ret250"] = float((c[j]/c[j-250]-1)*100); cs["ret120"] = float((c[j]/c[j-120]-1)*100)
                cs["m200s"] = float((m200[j]/m200[j-60]-1)*100)
                cs["w_ma"] = bool(c[j] > m100[j] and m100[j] > m100[j-20]); cs["w_r26"] = bool(c[j] > c[j-130]); cs["w_r52"] = bool(c[j] > c[j-252]); cs["w_ch"] = float(ch130); cs["w_er"] = float(er130)
                cs["w_m130"] = bool(m130[j] > m130[j-20])
                cs["brk"] = bool(c[j] >= np.nanmax(c[j-30:j])); cs["brk60"] = bool(c[j] >= np.nanmax(c[j-60:j])); cs["m20up"] = bool(m20[j] > m20[j-20]); cs["f_m50"] = bool(c[j] > m50[j]); cs["f_m50up"] = bool(m50[j] > m50[j-10]); cs["f_m20up"] = bool(m20[j] > m20[j-20]); cs["f_r30"] = bool(c[j] > c[j-30]); cs["f_hi"] = bool(c[j] >= 0.9*np.nanmax(c[j-60:j+1])); cs["chop"]=float(chop[j])
                wi = int(np.searchsorted(wlab, np.datetime64(x.index[j]), side="right"))-1
                if wi >= 30 and not np.isnan(w20v[wi]) and not np.isnan(w20v[wi-4]):
                    cs["wa"] = bool(wcv[wi] > w20v[wi]); cs["wu"] = bool(w20v[wi] > w20v[wi-4])
                    cs["wb13"] = bool(np.any(wcv[wi-12:wi+1] < w20v[wi-12:wi+1])); cs["wb26"] = bool(np.any(wcv[wi-25:wi+1] < w20v[wi-25:wi+1]))
                    cs["wd"] = float((wcv[wi]/w20v[wi]-1)*100); cases["ok"].append(cs); j = max(k+1, j+1)
            else: j += 1




base = [q for q in cases["ok"] if q["chop"] <= 50 and q["sl130"] >= 20 and q.get("h250")]
y = np.array([1 if q["h250"][0] <= 5 else 0 for q in base]); print(json.dumps({"표본": len(base), "250일뒤 +5%이하 비율": round(float(y.mean()*100), 1)}, ensure_ascii=False))
def auc(v, y):
    v = np.array(v, float); ok = ~np.isnan(v); v = v[ok]; yy = y[ok]
    rk = pd.Series(v).rank().values; n1 = yy.sum(); n0 = len(yy)-n1
    return float((rk[yy == 1].sum()-n1*(n1+1)/2)/(n1*n0)) if n1 and n0 else None
F = {"6개월 추세(130일)": "sl130", "1년 추세(250일)": "sl250", "60일 추세": "sl60", "1년 수익률": "ret250", "6개월 수익률": "ret120", "6개월 박스폭": "rg120", "1년 박스폭": "rg250", "130일 효율비(ER)": "w_er", "130일 CHOP": "w_ch", "200선 기울기(60일)": "m200s", "130일 고점 대비": "hi130", "주봉 종가/20주선": "wd", "R2(250)": "r2_250", "R2(130)": "r2_130"}
out = []
for l, k in F.items():
    v = [q.get(k) if q.get(k) is not None else np.nan for q in base]; a = auc(v, y)
    if a is not None: out.append((l, round(a, 3)))
for l, a in sorted(out, key=lambda t: -abs(t[1]-0.5)): print(json.dumps({"지표": l, "AUC(정체·하락 예측, 0.5=무의미)": a}, ensure_ascii=False))
def b(l, k, cuts):
    for lo, hi in cuts:
        z = [q for q in base if q.get(k) is not None and lo <= q[k] < hi]
        if len(z) < 30: continue
        r = np.array([q["r"] for q in z if q["dn"]]); h = np.array([q["h250"][0] for q in z])
        print(json.dumps({"지표": l, "구간": "%s~%s" % (lo, hi), "n": len(z), "250일 +5%이하": round(float((h <= 5).mean()*100), 1), "250일평균": round(float(h.mean()), 1), "신호청산평균": round(float(r.mean()), 2)}, ensure_ascii=False))
b("1년 박스폭(%)", "rg250", [(0, 60), (60, 90), (90, 130), (130, 9999)]); b("1년 수익률(%)", "ret250", [(-999, 0), (0, 20), (20, 50), (50, 9999)]); b("130일 효율비", "w_er", [(0, .2), (.2, .35), (.35, .5), (.5, 2)])
