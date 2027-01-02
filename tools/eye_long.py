# 👁 눈 학습 보강: 같은 600장(답 유지)에 20주선·20일선, 1년 뒤 성적, '20주선보다 위' 특징을 덧붙임
# data/eye/l0..l11.json = 50장씩 {w:[주봉 20주선 80], d:[일봉 20일선 90]}, data/eye/long.json = [{r,x,k,f}] (r=52주 뒤 %, 아직 1년이 안 됐으면 null)
import json, subprocess, warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
meta = json.load(open("data/eye/meta.json")); old = [c for b in range(12) for c in json.load(open(f"data/eye/c{b}.json"))]
AG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
spy = yf.download("SPY", start="2008-01-01", auto_adjust=True, progress=False, multi_level_index=False).Close
T = sorted({m["t"] for m in meta}); X = {}
for i in range(0, len(T), 40):
    d = yf.download(T[i:i+40], start="2009-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    for t in T[i:i+40]:
        try: X[t] = d[t][list(AG)].dropna()
        except Exception: pass
lines, longs, bad = [], [], 0
for n, m in enumerate(meta):
    x = X.get(m["t"]); out = dict(r=None, x=None, k=None, p=None, g=None, f=0.0); ln = dict(w=[], d=[])
    if x is not None and len(x) > 400:
        D = x.Close.values; j = x.index.searchsorted(pd.Timestamp(m["y"])); W = x.resample("W-FRI").agg(AG).dropna(); i = W.index.searchsorted(pd.Timestamp(m["y"]))
        if j < len(x) and str(x.index[j].date()) == m["y"] and i >= 99:
            p = D[j]; s = lambda a: [round(float(v), 1) for v in a / p * 100]
            ln = dict(w=s(W.Close.rolling(20).mean().values[i-79:i+1]), d=s(pd.Series(D).rolling(20).mean().values[j-89:j+1]))
            if abs(W.Close.values[i] / p * 100 - old[n]["w"][-1]) > 1: bad += 1; ln = dict(w=[], d=[])
            out["f"] = round(float(W.Close.values[i] / W.Close.rolling(20).mean().values[i] - 1), 4)   # 화면의 주봉 20주선 대비
            if j + 2 < len(x):                                   # 꺾일 때까지: 산 뒤 최고 종가에서 -20% 빠지면 다음 날 시가에 팜 (최대 2년)
                e0 = x.Open.values[j+1]; top = e0; sell = None; end = min(j + 505, len(x) - 1)
                for q in range(j + 1, end + 1):
                    top = max(top, D[q])
                    if D[q] <= top * .8: sell = x.Open.values[q+1] if q + 1 < len(x) else D[q]; break
                if sell is None and end - j >= 252: sell = D[end]
                if sell is not None: out.update(p=round(float(top / e0 - 1) * 100, 1), g=round(float(sell / e0 - 1) * 100, 1))
            if j + 253 < len(x):
                e = x.Open.values[j+1]; ret = D[j+253] / e - 1; s0 = spy.asof(x.index[j]); s1 = spy.asof(x.index[j+253])
                out.update(r=round(ret * 100, 1), x=round((ret - (s1 / s0 - 1)) * 100, 1), k=int(x.Low.values[j+1:j+254].min() / e - 1 <= -.25))
        else: bad += 1
    else: bad += 1
    lines.append(ln); longs.append(out)
J = lambda p, o: json.dump(o, open(p, "w"), separators=(",", ":"), allow_nan=False)
for b in range(12): J(f"data/eye/l{b}.json", lines[b*50:b*50+50])
J("data/eye/long.json", longs)
g = [v for v in longs if v["r"] is not None]
print("차트", len(longs), "· 못 맞춘 것", bad, "· 1년 성적 있음", len(g), "· 1년 평균", np.mean([v["r"] for v in g]), "· 지수 대비", np.mean([v["x"] for v in g]), "· 오름", np.mean([v["r"] > 0 for v in g]))
q = [v for v in longs if v["p"] is not None]
print("꺾일 때까지", len(q), "· 최고 평균", np.mean([v["p"] for v in q]), "· +20%↑", np.mean([v["p"] >= 20 for v in q]), "· +50%↑", np.mean([v["p"] >= 50 for v in q]), "· 팔았을 때 평균", np.mean([v["g"] for v in q]), "· 이익", np.mean([v["g"] > 0 for v in q]))
subprocess.run(["git", "add", "data/eye"])
