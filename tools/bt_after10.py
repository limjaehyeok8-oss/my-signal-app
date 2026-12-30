# 빨간 띠가 켜진 주 종가에서 10% 오른 것만(고점에서 20% 빠지기 전에) 모아, 그 뒤 고점에서 20·30·40·50% 빠질 확률과 걸린 때, 처음 값 밑으로 간 비율. 10% 오른 날부터 6개월(126거래일). 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
LV = (20, 30, 40, 50); DAY = (("한 달", 21), ("3달", 63), ("6달", 126))
def after(p, h, l, up=10, cut=20):                             # (10% 오른 날 번호 or None, {g: 오른 날부터 며칠째 고점 대비 -g%}, {g: 처음 값 대비 -g% 며칠째})
    top = p; i = None
    for k in range(len(h)):
        if l[k] <= top * (1 - cut / 100): return None, {}, {}
        top = max(top, h[k])
        if h[k] >= p * (1 + up / 100): i = k; break
    if i is None: return None, {}, {}
    A = {}; B = {}
    for k in range(i + 1, min(len(h), i + 127)):
        for g in LV:
            if g not in A and l[k] <= top * (1 - g / 100): A[g] = k - i
        for g in (0, 10, 20, 30):
            if g not in B and l[k] < p * (1 - g / 100): B[g] = k - i
        top = max(top, h[k])
    return i, A, B
def one21(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        p = c[b-1]; v = dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / p - 1) * 100, gap2=(m[b-1] / o[b] - 1) * 100)
        if b + 252 > N or bad[b+252] - bad[max(0, b - 200)] > 0: continue
        i, A, B = after(p, h[b:b+126], l[b:b+126]); v["up"] = i is not None
        if v["up"]: i, A, B = after(p, h[b:b+i+127], l[b:b+i+127]); v["n"] = i + 1; v.update({"a%d" % g: A.get(g, 999) for g in LV}); v.update({"p%d" % g: B.get(g, 999) for g in (0, 10, 20, 30)})
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one21(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("띠가 켜진 그 주 종가 기준 · 장중. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, Q in (("모두", R), ("1번째 띠", R[R.k == 1]), ("닮은 묶음", R[near]), ("모두 앞 절반", R[R.d < mid]), ("모두 뒤 절반", R[R.d >= mid])):
        q = Q[Q.up]
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 중 10%% 먼저 오름 %d건 %.1f%% (중앙 %.1f주)" % (nm, len(Q), len(q), pc(Q.up), q.n.median() / 5))
        for w, y in DAY: print("   10%% 오른 뒤 %s 안: 고점에서 %s | 띠 가격 밑으로 %.1f%% · 띠 가격 -10%% %.1f%% · -20%% %.1f%% · -30%% %.1f%%" % (w, " ".join("-%d%% %.1f%%" % (g, pc(q["a%d" % g] <= y)) for g in LV), *[pc(q["p%d" % g] <= y) for g in (0, 10, 20, 30)]))
if __name__ == "__main__": main()
