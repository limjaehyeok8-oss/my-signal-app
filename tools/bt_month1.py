# 빨간 띠가 켜진 그 주 종가에서 1주·2주·한 달(21거래일)·2달·3달·6달 안에 한 번이라도 몇 % 빠지나/오르나(장중). 띠 정의·종목은 bt_updrop 그대로. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
DAY = (("1주", 5), ("2주", 10), ("한 달", 21), ("2달", 42), ("3달", 63), ("6달", 126)); LV = (10, 20, 30, 40, 50)
def one19(t, x):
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
        for nm, y in DAY: v["d" + nm] = (l[b:b+y].min() / p - 1) * 100; v["u" + nm] = (h[b:b+y].max() / p - 1) * 100
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one19(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("띠가 켜진 그 주 종가에서 잼 · 장중 기준. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("1번째 띠", R[R.k == 1]), ("닮은 묶음", R[near]), ("모두 앞 절반", R[R.d < mid]), ("모두 뒤 절반", R[R.d >= mid])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for k, y in DAY: print("   %s: 빠짐 %s | 오름 %s | 최저 중앙 %+.1f%% 최고 중앙 %+.1f%%" % (k, " ".join("-%d%% %.1f%%" % (g, pc(q["d" + k] <= -g)) for g in LV), " ".join("+%d%% %.1f%%" % (g, pc(q["u" + k] >= g)) for g in LV), q["d" + k].median(), q["u" + k].median()))
if __name__ == "__main__": main()
