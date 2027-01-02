# 👁 눈 학습용 차트 만들기: 과거 '주봉 하이킨아시 양봉 전환' 순간의 차트 600장 (종목명·날짜는 화면에 안 보여 줌)
# data/eye/c0..c11.json = 50장씩 차트 숫자(마지막 종가=100), data/eye/meta.json = 특징(그 시점까지의 자료만) + 13주 뒤 결과(학습엔 안 씀, 채점용)
import json, os, subprocess, warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
ns = {}; exec(open("tools/gc_slope.py", encoding="utf-8").read().split("FEE = 0.0025")[0], ns)
T = sorted(set(ns["T"])); rng = np.random.default_rng(7); C = []
AG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
spy = yf.download("SPY", start="2008-01-01", auto_adjust=True, progress=False, multi_level_index=False).Close
def one(t, x):
    W = x.resample("W-FRI").agg(AG).dropna(); o, h, l, c = [W[k].values for k in AG]; n = len(c); g = np.zeros(n, bool); ho = hc = 0
    for i in range(n):
        nc = (o[i]+h[i]+l[i]+c[i])/4; ho = (o[i]+c[i])/2 if i == 0 else (ho+hc)/2; hc = nc; g[i] = hc > ho
    q = [i for i in range(120, n-14) if g[i] and not g[i-1] and W.index[i].year >= 2012]; rng.shuffle(q); used = []
    D, H, L = x.Close.values, x.High.values, x.Low.values
    for i in q:
        if len(used) >= 3: break
        if any(abs(i-u) < 30 for u in used): continue
        j = x.index.searchsorted(W.index[i], side="right") - 1
        if j < 330 or j + 66 >= len(x): continue
        used.append(i); p = D[j]; f = lambda a: np.round(a / p * 100, 1).tolist()
        m = lambda k: D[j-k+1:j+1].mean()
        e = x.Open.values[j+1]; ret = D[j+65] / e - 1; s0 = spy.asof(x.index[j]); s1 = spy.asof(x.index[j+65])
        fe = [np.diff(np.log(D[j-20:j+1])).std()*252**.5, p/m(200)-1, m(200)/D[j-319:j-119].mean()-1, p/H[j-251:j+1].max()-1, p/L[j-251:j+1].min()-1, p/D[j-21]-1, p/D[j-63]-1, p/D[j-126]-1, p/D[j-250]-1, p/m(50)-1]
        sl = lambda a, n0: f(np.column_stack([a.Open.values, a.High.values, a.Low.values, a.Close.values])[n0].ravel())
        mw = W.Close.rolling(40).mean().values[i-79:i+1]; md = pd.Series(D).rolling(50).mean().values[j-89:j+1]
        C.append(dict(w=sl(W, slice(i-79, i+1)), d=sl(x, slice(j-89, j+1)), mw=f(mw), md=f(md), f=[round(float(v), 4) for v in fe], r=round(ret*100, 1), x=round((ret-(s1/s0-1))*100, 1), k=int(L[j+1:j+66].min()/e-1 <= -.15), t=t, y=str(x.index[j].date())))
for i in range(0, len(T), 40):
    try: d = yf.download(T[i:i+40], start="2009-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in T[i:i+40]:
        try: x = d[t][list(AG)].dropna()
        except Exception: continue
        if len(x) > 700: one(t, x)
rng.shuffle(C); C = C[:600]; os.makedirs("data/eye", exist_ok=True)
J = lambda p, o: json.dump(o, open(p, "w", encoding="utf-8"), separators=(",", ":"))
for b in range(12): J(f"data/eye/c{b}.json", [{k: v[k] for k in ("w", "d", "mw", "md")} for v in C[b*50:b*50+50]])
J("data/eye/meta.json", [{k: v[k] for k in ("f", "r", "x", "k", "t", "y")} for v in C])
print("만든 차트", len(C), "· NaN:", sum(np.isnan(v["f"]+v["w"]+v["d"]+v["mw"]+v["md"]+[v["r"], v["x"]]).any() for v in C), "· 13주 평균", np.mean([v["r"] for v in C]), "· 지수 대비", np.mean([v["x"] for v in C]), "· -15% 겪음", np.mean([v["k"] for v in C]))
subprocess.run(["git", "add", "data/eye"])
