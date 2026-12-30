# 빨간 띠가 켜진 그 주 종가에서 1·2·4·8주(5·10·20·40거래일) 안에 종가가 +10/+20%와 -10/-20% 중 어디에 먼저 닿나, 기간 끝 종가 수익률. 띠 정의·종목·빼는 기준은 bt_reachnow 그대로. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
WK = ((1, 5), (2, 10), (4, 20), (8, 40), (25, 125)); GO = (10, 20)
def first(p, c, g):                                            # 종가 기준. (먼저 닿은 쪽 1/-1/0, 며칠째)
    for i, v in enumerate(c):
        if v >= p * (1 + g / 100) - p * 1e-9: return 1, i + 1
        if v <= p * (1 - g / 100) + p * 1e-9: return -1, i + 1
    return 0, 999
def one15(t, x):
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
        for g in GO: v["s%d" % g], v["n%d" % g] = first(p, c[b:b+125], g)
        for k, y in WK: v["r%d" % k] = (c[b+y-1] / p - 1) * 100; v["u%d" % k] = (h[b:b+y].max() / p - 1) * 100
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one15(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("띠가 켜진 그 주 종가에서 잼 · 닿음은 종가 기준. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("닮은 묶음: 1번째 + 20일선 25% 안쪽(그 주 종가로 잼)", R[near]), ("닮은 묶음 예전 방식(다음 주 시가로 잼)", R[(R.k == 1) & (R.gap2 > -25)]), ("모두 앞 절반", R[R.d < mid]), ("모두 뒤 절반", R[R.d >= mid]), ("닮은 앞 절반", R[near & (R.d < mid)]), ("닮은 뒤 절반", R[near & (R.d >= mid)])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for k, y in WK:
            s = " | ".join("±%d%%: 위 먼저 %.1f%% 아래 먼저 %.1f%% 안 닿음 %.1f%%" % (g, pc((q["s%d" % g] == 1) & (q["n%d" % g] <= y)), pc((q["s%d" % g] == -1) & (q["n%d" % g] <= y)), pc(q["n%d" % g] > y)) for g in GO)
            print("   %d주: %s | 끝 종가 오름 %.1f%% 중앙 %+.1f%% | (장중 고가로 +20%% 닿음 %.1f%%)" % (k, s, pc(q["r%d" % k] > 0), q["r%d" % k].median(), pc(q["u%d" % k] >= 20)))
if __name__ == "__main__": main()
