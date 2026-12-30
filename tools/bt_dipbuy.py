# 빨간 띠(+150%)가 켜진 뒤 1년 안에 최고가에서 20·30·50% 빠졌을 때 바로 사기 vs 그만큼 빠진 뒤 일봉 20일선을 종가로 회복한 다음 날 사기. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
CUT = (.2, .3, .5)
def entries(o, h, l, c, m, b, end):                            # b일 시가부터 본 최고가 기준. {(종류, 폭): (산 날, 산 값, 그때 최고가)}. 최고가는 전날까지만
    T = o[b]; out = {}; hit = {}
    for i in range(b, end):
        for x in CUT:
            if x not in hit and l[i] <= T * (1 - x): hit[x] = i; out["바로", x] = (i, min(o[i], T * (1 - x)), T)
            if x in hit and ("회복", x) not in out and i > hit[x] and c[i] > m[i] and c[i-1] <= m[i-1] and i + 1 < end: out["회복", x] = (i + 1, o[i+1], T)
        if len(out) == 2 * len(CUT): break
        if h[i] > T: T = h[i]
    return out
def res(o, h, l, c, i, p, day0):                               # 산 날 i, 산 값 p. day0 = 장중에 샀으면 그날 고가는 안 셈
    a = i + (1 if day0 else 0); return dict(d13=(min(l[a:i+63].min(), c[i]) / p - 1) * 100, d52=(l[a:i+252].min() / p - 1) * 100, u52=(h[a:i+252].max() / p - 1) * 100, r13=(c[i+62] / p - 1) * 100, r52=(c[i+251] / p - 1) * 100)
def one4(t, x):
    w = weekly(x); n = len(w["c"]); R = []; Z = []
    if n < 160: return R, Z
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; e = w["e"]
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for i in range(300, N - 253, 126):                         # 견주기: 같은 종목들을 아무 때나(반년마다) 샀을 때
        if dv[i-1] >= DV and bad[i+252] - bad[i-200] == 0: Z.append(dict(t=t, **res(o, h, l, c, i, o[i], False)))
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = e[q] + 1
        if b + 506 > N or not dv[b-1] >= DV or bad[b+505] - bad[max(0, b - 200)] > 0: continue
        R.append(dict(id=(t, q), t=t, d=w["d"][q], k="띠 켜진 다음 주", x=0, w=0, top=0., **res(o, h, l, c, b, o[b], False)))
        for (k, y), (i, p, T) in entries(o, h, l, c, m, b, b + 253).items(): R.append(dict(id=(t, q), t=t, d=w["d"][q], k=k, x=y, w=(i - b) / 5, top=(p / T - 1) * 100, **res(o, h, l, c, i, p, k == "바로")))
    return R, Z
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; Z = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: a, b = one4(t, x); R += a; Z += b
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); Z = pd.DataFrame(Z); mid = R.d.median(); ev = R.id.nunique(); print("종목 %d개 · 빨간 띠 %d건 · 산 뒤 1년 · ⚠ 상장폐지 종목 없음" % (n, ev))
    def boot(d, tk, B=1000):
        g = np.random.default_rng(1); u, k = np.unique(tk, return_inverse=True); S = np.bincount(k, d); K = np.bincount(k); I = g.integers(0, len(u), (B, len(u))); v = S[I].sum(1) / K[I].sum(1); return np.percentile(v, 2.5), np.percentile(v, 97.5)
    def ln(nm, q, m=None):
        if len(q) < 10: print("  %-16s %d건 표본 부족" % (nm, len(q))); return
        lo, hi = boot((q.r52 > 0).values * 100., q.t.values); v = q.r52; print("  %-16s %6d건 종목 %4d%s | 산 뒤 더 빠짐: 13주 안 -20%%↓ %.0f%% · 1년 최저 중앙 %+.0f%% · 1년 안 -50%%↓ %.0f%% | 1년 안 한 번은 +30%%↑ %.0f%% · 두 배↑ %.0f%% | 13주 뒤 높음 %.0f%% 중앙 %+.0f%% | 1년 뒤 높음 %.0f%% (%.0f~%.0f) 중앙 %+.0f%% 평균 %+.0f%% (위아래 1%% 누른 평균 %+.0f%%) 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%" % (nm, len(q), q.t.nunique(), "" if m is None else " · 띠 뒤 중앙 %.0f주 · 최고가보다 %+.0f%%" % (q.w.median(), q.top.median()), pc(q.d13 <= -20), q.d52.median(), pc(q.d52 <= -50), pc(q.u52 >= 30), pc(q.u52 >= 100), pc(q.r13 > 0), q.r13.median(), pc(v > 0), lo, hi, v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), v.quantile(.1), v.quantile(.9)))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid])):
        print("\n===== %s =====" % nm); ln("띠 켜진 다음 주", q[q.x == 0])
        for y in CUT:
            for k in ("바로", "회복"): ln("-%d%% %s" % (y * 100, k), q[(q.x == y) & (q.k == k)], 1)
            P = q[q.x == y].pivot(index="id", columns="k", values="r52").dropna()
            if len(P) >= 10: d = (P["회복"] - P["바로"]); tk = np.array([i[0] for i in P.index]); print("     같은 자리에서 회복 − 바로: 회복이 나음 %.0f%% (%.0f~%.0f) · 중앙 차이 %+.0f%%p · %d건" % ((pc(d > 0),) + boot((d > 0).values * 100., tk) + (d.median(), len(P))))
    print("\n===== 견주기: 같은 종목들을 아무 때나 샀을 때 ====="); ln("아무 때나", Z)
if __name__ == "__main__": main()
