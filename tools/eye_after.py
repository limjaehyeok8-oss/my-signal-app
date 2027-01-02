# 👁 눈 학습: 판단한 날 '이후' 주봉(최대 104주)을 data/eye/a0..a11.json 에 저장. 기존 파일은 안 건드림
# {a:[o,h,l,c,...] (판단 날 종가=100), s: -20% 꺾임으로 판 주(이후 몇 번째, 없으면 null)}
import json, subprocess, warnings, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
meta = json.load(open("data/eye/meta.json")); AG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
T = sorted({m["t"] for m in meta}); X = {}
for i in range(0, len(T), 40):
    d = yf.download(T[i:i+40], start="2009-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    for t in T[i:i+40]:
        try: X[t] = d[t][list(AG)].dropna()
        except Exception: pass
out = []
for m in meta:
    x = X.get(m["t"]); o = dict(a=[], s=None)
    if x is not None and len(x) > 400:
        D = x.Close.values; day = pd.Timestamp(m["y"]); j = x.index.searchsorted(day)
        if j < len(x) and str(x.index[j].date()) == m["y"]:
            W = x.resample("W-FRI").agg(AG).dropna(); i = W.index.searchsorted(day); A = W.iloc[i+1:i+105]
            o["a"] = [round(float(v / D[j] * 100), 1) for row in A[list(AG)].values for v in row]
            if j + 2 < len(x):
                top = x.Open.values[j+1]
                for q in range(j + 1, min(j + 505, len(x) - 1) + 1):
                    top = max(top, D[q])
                    if D[q] <= top * .8:
                        k = W.index.searchsorted(x.index[q]) - i - 1
                        if 0 <= k < len(A): o["s"] = int(k)
                        break
    out.append(o)
for b in range(12): json.dump(out[b*50:b*50+50], open(f"data/eye/a{b}.json", "w"), separators=(",", ":"), allow_nan=False)
print("차트", len(out), "· 이후 있음", sum(1 for v in out if v["a"]), "· 판 지점 있음", sum(1 for v in out if v["s"] is not None))
subprocess.run(["git", "add", "data/eye"])
