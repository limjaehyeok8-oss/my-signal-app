# 이평선 사례 차트용 JSON (앱 '백테스트' 탭): 주봉 20선 저항 / 일봉 7SMMA 지지·이탈 / 주봉 7SMMA 지지. 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, sys, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
SETS = {
 "w20res": dict(name="주봉 20선 저항", tf="w", H=13, thr=.10, pre=40, post=26, unit="주"),
 "d7sup": dict(name="일봉 7SMMA 지지", tf="d", H=20, thr=.10, pre=50, post=30, unit="일"),
 "d7brk": dict(name="일봉 7SMMA 첫 이탈", tf="d", H=20, thr=.10, pre=50, post=30, unit="일"),
 "d7osc": dict(name="일봉 볼밴 수축+7SMMA 진동 (20선 아래)", tf="d", H=20, thr=.10, pre=50, post=30, unit="일"),
 "w7sup": dict(name="주봉 7SMMA 지지", tf="w", H=13, thr=.12, pre=40, post=26, unit="주"),
}
ev = {k: [] for k in SETS}; base = {k: [] for k in SETS}; cases = {k: [] for k in SETS}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try: x0 = df[t].dropna(subset=["Open", "High", "Low", "Close"])
        except Exception: continue
        for tf in ("d", "w"):
            x = x0 if tf == "d" else x0.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            n = len(x)
            if n < (400 if tf == "d" else 150): continue
            dts = [d.strftime("%Y-%m-%d") for d in x.index]
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]
            sm = smma(c); ma20 = pd.Series(c).rolling(20).mean().values
            rg = (h-l)/c; med = pd.Series(rg).rolling(120).median().shift(10).values; sdv = pd.Series(c).rolling(20).std().values; bw = 4*sdv/ma20
            above = np.zeros(n, int)
            for j in range(1, n): above[j] = above[j-1]+1 if c[j] > sm[j] else 0
            for key, S in SETS.items():
                if S["tf"] != tf: continue
                H = S["H"]; last = -99
                for j in range(60, n-1):
                    e = o[j+1]
                    if j+H < n and j % 3 == 0: base[key].append((c[j+H]/e-1, float(l[j+1:j+H+1].min()/e-1 <= -S["thr"])))
                    if j+H >= n or j+H+1 > n: 
                        done = False
                    ok = False
                    if key == "w20res": ok = h[j] >= ma20[j] and c[j] < ma20[j] and (c[j-6:j] < ma20[j-6:j]).sum() >= 5 and c[j] < o[j]; line = ma20
                    elif key in ("d7sup", "w7sup"): ok = above[j] >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j]; line = sm
                    elif key == "d7osc":
                        ok = False; line = sm
                        if j >= 130 and not np.isnan(med[j]) and not np.isnan(bw[j-10]) and not np.isnan(sm[j-9]):
                            side = c[j-9:j+1] > sm[j-9:j+1]; cross = int(np.sum(side[1:] != side[:-1])); ratio = rg[j-9:j+1].mean()/med[j] if med[j] > 0 else 0
                            ok = cross >= 4 and ratio >= 1.3 and bw[j] < 0.8*bw[j-10] and (c[j-9:j+1] < ma20[j-9:j+1]).sum() >= 7 and c[j] < ma20[j]         # 20선(볼밴 중단선) 아래에서 흔들리는 경우만
                    elif key == "d7brk": ok = above[j-1] >= 10 and c[j] < sm[j]; line = sm
                    if not ok or j-last < (10 if key == "d7osc" else 3): continue
                    last = j; done = j+H < n
                    if key == "w20res": e = ma20[j]                      # 20선에 닿은 가격(선 값)을 기준으로 13주 뒤 수익·중간 최저를 잼
                    r = c[j+H]/e-1 if done else None; dd = float(l[j+1:j+H+1].min()/e-1) if done else None
                    if done: ev[key].append((r, float(dd <= -S["thr"])))
                    a = j-S["pre"]; b = min(n-1, j+S["post"]); bs = ma20[j] if key == "w20res" else c[j]
                    cases[key].append({"s": t, "d": dts[j], "k": S["pre"], "c": [round(float(v/bs*100), 1) for v in c[a:b+1]], "m": [round(float(v/bs*100), 1) if not np.isnan(v) else None for v in line[a:b+1]],
                                       **({"bu": [round(float(v/bs*100), 1) if not np.isnan(v) else None for v in (ma20+2*sdv)[a:b+1]], "bl": [round(float(v/bs*100), 1) if not np.isnan(v) else None for v in (ma20-2*sdv)[a:b+1]]} if key == "d7osc" else {}), **({"t": 1} if key == "w20res" else {}), "r": None if r is None else round(float(r*100), 1), "dd": None if dd is None else round(dd*100, 1), "w": n-1-j})
out = {"sets": {}}
for key, S in SETS.items():
    E = np.array(ev[key]); B = np.array(base[key])
    cs = sorted(cases[key], key=lambda z: z["d"], reverse=True)
    rng = np.random.default_rng(3); rec = [z for z in cs if z["r"] is None or z["w"] < 260][:40]; old = [z for z in cs if z not in rec]
    pick = rec + [old[i] for i in sorted(rng.choice(len(old), min(110, len(old)), replace=False))]
    pick.sort(key=lambda z: z["d"], reverse=True)
    out["sets"][key] = {"name": S["name"], "unit": S["unit"], "H": S["H"], "thr": int(S["thr"]*100), "n": int(len(E)),
        "up": round(float((E[:, 0] > 0).mean()*100), 1), "med": round(float(np.median(E[:, 0])*100), 2), "dip": round(float(E[:, 1].mean()*100), 1),
        "bup": round(float((B[:, 0] > 0).mean()*100), 1), "bmed": round(float(np.median(B[:, 0])*100), 2), "bdip": round(float(B[:, 1].mean()*100), 1), "cases": pick}
print(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
