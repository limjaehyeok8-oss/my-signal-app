# 빨간 띠가 켜진 뒤 고점에서 20·30·40% 빠졌을 때 (추가로) 사면 어땠나 나란히 견줌. 산 뒤 최대 6개월. 혼자 산 것 + 띠 켜진 주 종가에 산 것과 같은 돈으로 추가 매수한 것. 규칙은 bt_buydip 그대로. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
from bt_buydip import buy, sell
DR = (20, 30, 40)
def one18(t, x):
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
        for g in DR:
            z_ = buy(p, o[b:b+125], h[b:b+125], l[b:b+125], g); v["b%d" % g] = z_ is not None
            if z_ is None: continue
            i, y, T = z_; i += b; Z = i + 126
            if Z > N or bad[Z] - bad[max(0, b - 200)] > 0: continue
            A = (o[i+1:Z], h[i+1:Z], l[i+1:Z], c[i+1:Z]); x, w_ = sell(*A, T, None); x2, w2 = sell(*A, T, y * .8); K = {"ok": True, "wk": (i - b + 1) / 5, "low": A[2].min() / y - 1, "u25": A[1].max() >= y * 1.25, "w": w_, "r": (x / y * .9975 - 1) * 100, "w2": w2, "r2": (x2 / y * .9975 - 1) * 100, "h": (c[Z-1] / y * .9975 - 1) * 100, "a": ((x / y + x / p) / 2 * .9975 - 1) * 100, "s": (x / p * .9975 - 1) * 100, "cut": (y / p * .9975 - 1) * 100}
            v.update({"%s%d" % (k, g): q_ for k, q_ in K.items()})
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100; tm = lambda v: v.clip(v.quantile(.01), v.quantile(.99)).mean()
    for t, x in fetch(names()):
        n += 1
        try: R += one18(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); a = R.k == 1; mid = R[a].d.median(); near = a & (R.gap > -25); print("고점에서 g%% 빠진 값에 삼 · 산 뒤 최대 6개월 · 비용 0.25%% 뺌. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, Q in (("1번째 띠", R[a]), ("닮은 묶음", R[near]), ("1번째 앞 절반", R[a & (R.d < mid)]), ("1번째 뒤 절반", R[a & (R.d >= mid)]), ("모든 띠", R)):
        print("■ %s %d건" % (nm, len(Q)))
        for g in DR:
            q = Q[Q["ok%d" % g] == True]; f = lambda k: q["%s%d" % (k, g)].astype(float)
            if len(q) < 20: print("   -%d%% %d건 표본 부족" % (g, len(q))); continue
            r, r2, A, S = f("r"), f("r2"), f("a"), f("s"); print("   -%d%%: 6개월 안 옴 %.1f%% · 산 것 %d건 중앙 %.1f주 | 고점 다시 옴 %.1f%% · 25%% 오름 닿음 %.1f%% · 20%% 더 빠짐 겪음 %.1f%%\n      고점에 팔기(안 접음): 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% (누른 %+.1f%%) 못 온 것 평균 %+.1f%% | 20%% 더 빠지면 접기: 고점 %.1f%% 접음 %.1f%% 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% | 6개월 그냥 둠: 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% (누른 %+.1f%%)\n      띠 종가에 산 사람: 추가 매수하고 고점에 팔기 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% · 추가 안 하고 고점에 팔기 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% · 그 자리에서 팔기 중앙 %+.1f%% 평균 %+.1f%%" % (g, pc(Q["b%d" % g]), len(q), f("wk").median(), pc(f("w") == 1), pc(f("u25")), pc(f("low") <= -.2), pc(r > 0), r.median(), r.mean(), tm(r), r[f("w") != 1].mean(), pc(f("w2") == 1), pc(f("w2") == -1), pc(r2 > 0), r2.median(), r2.mean(), pc(f("h") > 0), f("h").median(), f("h").mean(), tm(f("h")), pc(A > 0), A.median(), A.mean(), pc(S > 0), S.median(), S.mean(), f("cut").median(), f("cut").mean()))
if __name__ == "__main__": main()
