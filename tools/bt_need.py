# 분야 중요도 상·중·하별로 '사고 나서 내려갈 확률'. 21거래일마다 한 번씩 산 걸로 침. 구글 호출 없음. 앱 변경 없음
import json, sys, numpy as np, pandas as pd
def load(ts):
    import yfinance as yf
    out = {}
    for i in range(0, len(ts), 100):
        d = yf.download(ts[i:i+100], start="2016-01-01", auto_adjust=True, progress=False, threads=16, group_by="ticker")
        for t in ts[i:i+100]:
            try: x = d[t][["Close", "Low"]].dropna()
            except Exception: continue
            if len(x) > 330: out[t] = x
    return out
def rows(t, x, g, n):
    c, l = x.Close.values, x.Low.values; r = np.diff(np.log(c), prepend=np.log(c[0])); v = pd.Series(r).rolling(60).std().values * 252 ** .5; m = pd.Series(c).rolling(200).mean().values; O = []
    for i in range(210, len(c) - 21, 21):
        q = i + 63 < len(c); O.append((t, g, n, x.index[i], v[i], c[i] / m[i] - 1, c[i+21] < c[i], l[i+1:i+22].min() / c[i] - 1 <= -.1, (c[i+63] < c[i]) if q else np.nan, (l[i+1:i+64].min() / c[i] - 1 <= -.2) if q else np.nan))
    return O
def main():
    sys.stdout.reconfigure(encoding="utf-8"); S = json.load(open("data/sectors.json", encoding="utf-8")); G = {t: (x["g"], x["n"]) for x in S for t in x["t"]}; D = load(list(G))
    A = pd.DataFrame([r for t, x in D.items() for r in rows(t, x, *G[t])], columns="t g n d v gap dn1 m10 dn3 m20".split()); A["vb"] = pd.qcut(A.v, 10, labels=False); K = ["dn1", "m10", "dn3", "m20"]
    print("종목", len(D), "건수", len(A), A.d.min().date(), A.d.max().date()); f = lambda z: " | ".join("%s %.1f" % (n, z[k].astype(float).mean() * 100) for k, n in zip(K, ("한달 뒤 손해", "한달 안 -10%", "석달 뒤 손해", "석달 안 -20%"))) + " | 흔들림 %.0f%%" % (z.v.median() * 100)
    for nm, Z in (("전체", A), ("~2021", A[A.d < "2022"]), ("2022~", A[A.d >= "2022"]), ("2022 하락장", A[(A.d >= "2022") & (A.d < "2023")])):
        print("■", nm); [print("  %s %d종목 %d건 | %s" % (g, z.t.nunique(), len(z), f(z))) for g, z in ((g, Z[Z.g == g]) for g in "상중하")]
    print("■ 똑같이 흔들리는 종목끼리 (10칸 평균)")
    for g in "상중하": w = A[A.g == g].groupby("vb")[K].apply(lambda z: z.astype(float).mean()).mean() * 100; print("  ", g, w.round(1).to_dict())
    print("■ 반도체·AI 빼고"); bad = A.n.str.contains("반도체|AI|칩|메모리|광통신|서버|데이터센터"); [print("  ", g, len(A[(A.g == g) & ~bad]), f(A[(A.g == g) & ~bad])) for g in "상중하"]
    print("■ 흔들림별(분야 무관)"); [print("  ", lab, len(z), f(z)) for lab, z in (("연 30% 미만", A[A.v < .3]), ("30~50%", A[(A.v >= .3) & (A.v < .5)]), ("50~80%", A[(A.v >= .5) & (A.v < .8)]), ("80% 이상", A[A.v >= .8]))]
    print("■ 보안"); z = A[A.n == "보안"]; print("  ", len(z), f(z)); z = z[z.gap >= .6]; print("   200일선 +60%↑", len(z), f(z) if len(z) else ""); z = A[A.gap >= 1]; print("   전 종목 200일선 +100%↑", z.t.nunique(), len(z), f(z)); z = A[(A.gap >= 1) & (A.g == "상")]; print("   그중 상", z.t.nunique(), len(z), f(z))
    Q = A.groupby("n").agg(g=("g", "first"), n_=("t", "nunique"), m10=("m10", lambda s: s.astype(float).mean() * 100), dn1=("dn1", lambda s: s.astype(float).mean() * 100)).sort_values("m10").round(0); print(Q.head(8).to_string()); print(Q.tail(8).to_string())
if __name__ == "__main__": main()
