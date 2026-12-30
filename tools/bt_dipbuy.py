# 빨간 띠(+150%)가 켜진 뒤 6개월 안에 최고가에서 20·30·50% 빠졌을 때 바로 사기 vs 그만큼 빠진 뒤 일봉 20일선을 종가로 회복한 다음 날 사기. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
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
    a = i + (1 if day0 else 0); return dict(d13=(min(l[a:i+63].min(), c[i]) / p - 1) * 100, d52=(l[a:i+126].min() / p - 1) * 100, u52=(h[a:i+126].max() / p - 1) * 100, r13=(c[i+62] / p - 1) * 100, r52=(c[i+125] / p - 1) * 100)
def trend(o, c, m, b, end, own=True, fee=.0025):              # b일 시가에 own이면 사고 시작. 종가가 20일선 아래면 다음 날 시가에 팔고, 위면 다음 날 시가에 삼. end일 종가에 정리. (수익 %, 판 횟수, 거래별 수익 목록)
    V = 1.; p = o[b] if own else None; T = []
    for i in range(b, end):
        if p is not None and c[i] < m[i]: g = o[i+1] / p * (1 - fee); V *= g; T.append((g - 1) * 100); p = None
        elif p is None and c[i] > m[i]: p = o[i+1]
    if p is not None: g = c[end] / p * (1 - fee); V *= g; T.append((g - 1) * 100)
    return (V - 1) * 100, len(T), T
def one4(t, x):
    w = weekly(x); n = len(w["c"]); R = []; Z = []; Y = []
    if n < 160: return R, Z, Y
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; e = w["e"]
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for i in range(300, N - 253, 126):                         # 견주기: 같은 종목들을 아무 때나(반년마다) 샀을 때
        if dv[i-1] >= DV and bad[i+126] - bad[i-200] == 0: Z.append(dict(t=t, **res(o, h, l, c, i, o[i], False)))
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = e[q] + 1
        if b + 506 > N or not dv[b-1] >= DV or bad[b+505] - bad[max(0, b - 200)] > 0: continue
        R.append(dict(id=(t, q), t=t, d=w["d"][q], k="띠 켜진 다음 주", x=0, w=0, top=0., **res(o, h, l, c, b, o[b], False)))
        X = entries(o, h, l, c, m, b, b + 127); a = trend(o, c, m, b, b + 125); u = dict(id=(t, q), t=t, d=w["d"][q], hold=(c[b+125] / o[b] - 1) * 100, tr=a[0], nt=a[1], one=a[2][0], win=np.mean(np.array(a[2]) > 0) * 100)
        if ("바로", .2) in X:                                  # 분할: 20·30·50%에서 3분의 1씩. 첫 매수부터 1년 뒤 종가로 셈. 안 산 몫은 현금
            i0 = X["바로", .2][0]; z_ = i0 + 125; F = [X["바로", y][1] for y in CUT if ("바로", y) in X and X["바로", y][0] <= z_]; u.update(sp=sum(c[z_] / v - 1 for v in F) / 3 * 100, si=(sum(c[z_] / v for v in F) / len(F) - 1) * 100, nf=len(F), all20=(c[z_] / F[0] - 1) * 100, tr20=trend(o, c, m, min(i0 + 1, z_ - 1), z_, False)[0])
        Y.append(u)
        for (k, y), (i, p, T) in X.items(): R.append(dict(id=(t, q), t=t, d=w["d"][q], k=k, x=y, w=(i - b) / 5, top=(p / T - 1) * 100, **res(o, h, l, c, i, p, k == "바로")))
    return R, Z, Y
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; Z = []; Y = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: a, b, u = one4(t, x); R += a; Z += b; Y += u
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); Z = pd.DataFrame(Z); mid = R.d.median(); ev = R.id.nunique(); print("종목 %d개 · 빨간 띠 %d건 · 6개월 기준 · ⚠ 상장폐지 종목 없음" % (n, ev))
    def boot(d, tk, B=1000):
        g = np.random.default_rng(1); u, k = np.unique(tk, return_inverse=True); S = np.bincount(k, d); K = np.bincount(k); I = g.integers(0, len(u), (B, len(u))); v = S[I].sum(1) / K[I].sum(1); return np.percentile(v, 2.5), np.percentile(v, 97.5)
    def ln(nm, q, m=None):
        if len(q) < 10: print("  %-16s %d건 표본 부족" % (nm, len(q))); return
        lo, hi = boot((q.r52 > 0).values * 100., q.t.values); v = q.r52; print("  %-16s %6d건 종목 %4d%s | 산 뒤 더 빠짐: 13주 안 -20%%↓ %.0f%% · 6개월 최저 중앙 %+.0f%% · 6개월 안 -50%%↓ %.0f%% | 6개월 안 한 번은 +30%%↑ %.0f%% · 두 배↑ %.0f%% | 13주 뒤 높음 %.0f%% 중앙 %+.0f%% | 6개월 뒤 높음 %.0f%% (%.0f~%.0f) 중앙 %+.0f%% 평균 %+.0f%% (위아래 1%% 누른 평균 %+.0f%%) 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%" % (nm, len(q), q.t.nunique(), "" if m is None else " · 띠 뒤 중앙 %.0f주 · 최고가보다 %+.0f%%" % (q.w.median(), q.top.median()), pc(q.d13 <= -20), q.d52.median(), pc(q.d52 <= -50), pc(q.u52 >= 30), pc(q.u52 >= 100), pc(q.r13 > 0), q.r13.median(), pc(v > 0), lo, hi, v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), v.quantile(.1), v.quantile(.9)))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid])):
        print("\n===== %s =====" % nm); ln("띠 켜진 다음 주", q[q.x == 0])
        u_ = q[q.x == 0].u52; print("     6개월 안 최고점: " + " ".join("%d%%째 %+.0f%%" % (a * 100, u_.quantile(a)) for a in (.1, .25, .5, .75, .9)) + " · 20%%↑ %.0f%% · 30%%↑ %.0f%%" % (pc(u_ >= 20), pc(u_ >= 30)))
        for y in CUT:
            for k in ("바로", "회복"): ln("-%d%% %s" % (y * 100, k), q[(q.x == y) & (q.k == k)], 1)
            P = q[q.x == y].pivot(index="id", columns="k", values="r52").dropna()
            if len(P) >= 10: d = (P["회복"] - P["바로"]); tk = np.array([i[0] for i in P.index]); print("     같은 자리에서 회복 − 바로: 회복이 나음 %.0f%% (%.0f~%.0f) · 중앙 차이 %+.0f%%p · %d건" % ((pc(d > 0),) + boot((d > 0).values * 100., tk) + (d.median(), len(P))))
    Y = pd.DataFrame(Y); g = lambda v: "중앙 %+.0f%% 평균 %+.0f%% (위아래 1%% 누른 평균 %+.0f%%) 이익 %.0f%% 나쁜 10%% %+.0f%% 나쁜 25%% %+.0f%% 좋은 25%% %+.0f%% 좋은 10%% %+.0f%%" % (v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), pc(v > 0), v.quantile(.1), v.quantile(.25), v.quantile(.75), v.quantile(.9))
    for nm, q in (("모두", Y), ("앞 절반", Y[Y.d < mid]), ("뒤 절반", Y[Y.d >= mid])):
        print("\n===== 20일선 추세 규칙과 분할 매수 · %s %d건 =====" % (nm, len(q))); d = q.tr - q.hold; print("  띠 켜진 다음 주부터 6개월 그냥 보유      %s\n  20일선 이탈하면 팔고 회복하면 다시 삼 (6개월) %s | 거래 중앙 %.0f번 · 거래 하나가 이익인 비율 %.0f%% · 보유보다 나음 %.0f%% (%.0f~%.0f)\n  20일선 처음 이탈 때 팔고 끝            %s" % ((g(q.hold), g(q.tr), q.nt.median(), q.win.mean(), pc(d > 0)) + boot((d > 0).values * 100., q.t.values) + (g(q.one),)))
        z = q.dropna(subset=["sp"]); d = z["sp"] - z.all20; e_ = z.tr20 - z["sp"]; print("  [20%% 빠진 뒤 6개월 · %d건] 20%%에서 한 번에 %s\n     20·30·50%%에서 3분의 1씩 (안 산 몫은 현금) %s | 세 번 다 삼 %.0f%% · 두 번 %.0f%% · 한 번 %.0f%% · 산 돈만 보면 %s | 한 번에보다 나음 %.0f%%\n     20일선 위일 때만 들고 있기 %s | 분할보다 나음 %.0f%% (%.0f~%.0f)" % ((len(z), g(z.all20), g(z["sp"]), pc(z.nf == 3), pc(z.nf == 2), pc(z.nf == 1), g(z.si), pc(d > 0), g(z.tr20), pc(e_ > 0)) + boot((e_ > 0).values * 100., z.t.values)))
    print("\n===== 견주기: 같은 종목들을 아무 때나 샀을 때 ====="); ln("아무 때나", Z)
if __name__ == "__main__": main()
