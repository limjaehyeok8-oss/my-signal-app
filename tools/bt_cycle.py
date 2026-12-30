# 띠가 켜진 주 종가에 들고 있던 사람이: 10% 오르면 팔고(그 전에 고점에서 20% 빠지면 거기서 팖) → 띠 뒤 고점에서 30% 빠지면 다시 사고 → 오르면 다시 팖. 통째로 세어 지금 팔기·지금 팔고 30%에 사기·그냥 들고 있기와 견줌. 띠부터 12개월(252거래일)까지, 다시 사는 건 6개월 안. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
F = .9975                                                      # 사고팔 한 번에 0.25%
def plan(p, o, h, l, c, up=10, cut=20, dip=30, tg=30, wait=126):   # (결과 배수, 처음 판 까닭, 다시 샀나, 두 번째가 목표에 닿았나, 두 번째 배수, 산 값/p)
    top = p; m = None; why = "끝"; n = len(h)
    if up is None: m, i0, why = F, 0, "바로"
    else:
        for i in range(n):
            y = top * (1 - cut / 100)
            if l[i] <= y: m = min(o[i], y) / p * F; why = "20% 빠져서"; top = max(top, min(h[i], top)); i0 = i + 1; break
            if h[i] >= p * (1 + up / 100): m = max(o[i], p * (1 + up / 100)) / p * F; why = "올라서"; top = max(top, h[i]); i0 = i + 1; break
            top = max(top, h[i])
        if m is None: return c[-1] / p * F, why, False, False, 1., np.nan
    for i in range(i0, min(n - 1, wait)):
        y = top * (1 - dip / 100)
        if l[i] <= y:
            b = min(o[i], y); T = top if tg == "고점" else b * (1 + tg / 100)
            for k in range(i + 1, n):
                if h[k] >= T: r = max(o[k], T) / b * F; return m * r, why, True, True, r, b / p
            r = c[-1] / b * F; return m * r, why, True, False, r, b / p
        top = max(top, h[i])
    return m, why, False, False, 1., np.nan
WAY = (("10%에 팔고 -30%에 사서 +30%에 팔기", dict()), ("10%에 팔고 -30%에 사서 고점에 팔기", dict(tg="고점")), ("20%에 팔고 -30%에 사서 +30%에 팔기", dict(up=20)), ("지금 팔고 -30%에 사서 +30%에 팔기", dict(up=None)))
def one20(t, x):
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
        A = (o[b:b+252], h[b:b+252], l[b:b+252], c[b:b+252]); v["hold"] = (A[3][-1] / p * F - 1) * 100; v["h6"] = (A[3][125] / p * F - 1) * 100
        for i_, (nm, kw) in enumerate(WAY): v["r%d" % i_], v["y%d" % i_], v["b%d" % i_], v["t%d" % i_], v["q%d" % i_], v["z%d" % i_] = plan(p, *A, **kw)
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100; tm = lambda v: v.clip(v.quantile(.01), v.quantile(.99)).mean()
    for t, x in fetch(names()):
        n += 1
        try: R += one20(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("띠가 켜진 그 주 종가 = 0%%. 지금 팔면 -0.25%%. 띠부터 12개월까지. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("1번째 띠", R[R.k == 1]), ("닮은 묶음", R[near]), ("모두 앞 절반", R[R.d < mid]), ("모두 뒤 절반", R[R.d >= mid]), ("거래대금 100만 달러↑", R[R.dv >= DV])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for i, (w, _) in enumerate(WAY):
            r = (q["r%d" % i] - 1) * 100; g = q[q["b%d" % i].astype(bool)]; z = (g["q%d" % i] - 1) * 100; hit = g["t%d" % i].astype(bool); print("   %s: 지금 판 것보다 나음 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% (누른 %+.1f%%) 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%% | 처음: 올라서 팖 %.1f%% 20%% 빠져서 팖 %.1f%% | 다시 삼 %.1f%% (산 값 처음보다 중앙 %+.0f%%) → 목표 닿음 %.1f%% 두 번째만 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% 못 닿은 것 평균 %+.1f%%" % (w, pc(r > -.25 + 1e-9), r.median(), r.mean(), tm(r), r.quantile(.1), r.quantile(.9), pc(q["y%d" % i] == "올라서"), pc(q["y%d" % i] == "20% 빠져서"), pc(q["b%d" % i]), (g["z%d" % i].median() - 1) * 100, pc(hit), pc(z > 0), z.median(), z.mean(), z[~hit].mean()))
        for k, w in (("h6", "6개월 그냥 둠"), ("hold", "12개월 그냥 둠")): print("   %s: 나음 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% (누른 %+.1f%%)" % (w, pc(q[k] > 0), q[k].median(), q[k].mean(), tm(q[k])))
if __name__ == "__main__": main()
