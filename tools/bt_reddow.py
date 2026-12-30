# 빨간 띠(40주선 +150%, 주봉 RSI(14) 73↑)가 처음 켜진 뒤 파는 법 비교: 바로 · RSI 꺾임(봉우리에서 10↓) · 직전 주봉 저점 깨짐(다우이론). 판정은 그 주까지의 값만, 파는 값은 다음 주 시가. 구글 호출 없음. 앱 변경 없음
from bt_redpeak import *
def lowbreak(l, c, q, k, end):                                 # q주 뒤부터 종가가 '확인된 가장 최근 저점'(앞뒤 k주보다 낮은 주, k주 뒤에 확인) 아래로 내려온 첫 주. 없으면 None
    L = None
    for i in range(max(2 * k, q - 60), end):
        p = i - k
        if all(l[p] < l[j] for j in range(p - k, i + 1) if j != p): L = l[p]
        if i > q and L is not None and c[i] < L: return i
    return None
NM = ("바로", "RSI 꺾임", "저점 깨짐(앞뒤 1주)", "저점 깨짐(앞뒤 2주)", "반은 바로·반은 저점 깨짐", "1년 보유")
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}; R = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
        for z in humps(r, h):
            q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
            if not q or q[0] + 53 > n: continue
            q = q[0]; s = q + 1; m = o[s]; E = s + 51; top = h[s:s+52].max(); p30 = peak(h[s:s+52], l[s:s+52], m, .3)[0]; ex = [q, z["e"], lowbreak(l, c, q, 1, E), lowbreak(l, c, q, 2, E)]; P = []; W = []; C = []
            for e in ex:
                cap = e is None or e + 1 > E; i = E if cap else e + 1; P.append(c[E] if cap else o[i]); W.append(i - s); C.append(cap)
            P += [(P[0] + P[2]) / 2, c[E]]; W += [W[2], 51]; C += [C[2], False]
            for a, nm in enumerate(NM):
                i = s + W[a]; u = l[i:i+13]; R.append(dict(id=(t, q), t=t, d=w["d"][q], a=a, ret=(P[a] / m - 1) * 100, wk=W[a], cap=C[a], gap=(P[a] / p30 - 1) * 100, gy=(P[a] / top - 1) * 100, low=c[E] < P[a], more=(h[i:s+52].max() / P[a] - 1) * 100, dn=(u.min() / P[a] - 1) * 100))
    R = pd.DataFrame(R); mid = R.d.median(); V = lambda k, q: q.pivot(index="id", columns="a", values=k); pc = lambda v: v.mean() * 100
    def boot(d, tk, f=np.mean, B=2000):                        # 종목 단위로 다시 뽑아 95% 범위
        g = np.random.default_rng(1); by = [d[tk == u] for u in np.unique(tk)]; v = [f(np.concatenate([by[j] for j in g.integers(0, len(by), len(by))])) for _ in range(B)]; return np.percentile(v, 2.5), np.percentile(v, 97.5)
    print("종목 %d개 · 값은 모두 띠가 켜진 다음 주 시가(=바로 판 값) 대비 · 1년 안에 신호가 없으면 1년 뒤 종가로 셈. ⚠ 상장폐지 종목 없음" % len(S))
    for nm, qq in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid])):
        X = V("ret", qq); tk = np.array([i[0] for i in X.index]); print("\n===== %s %d건 종목 %d =====" % (nm, len(X), len(set(tk))))
        for a, n_ in enumerate(NM):
            y = qq[qq.a == a]; z = y.ret; print(" %-18s 중앙 %+.0f%% 평균 %+.0f%% 나쁜 10%% %+.0f%% 나쁜 25%% %+.0f%% 좋은 25%% %+.0f%% 좋은 10%% %+.0f%% | 바로보다 나음 %.0f%% | 파는 때 중앙 %.0f주 (신호 없음 %.0f%%) | 이번 상승 최고점보다 중앙 %+.0f%% · 1년 최고점보다 %+.0f%% | 판 뒤 1년 안에 더 오른 폭 중앙 %+.0f%% · 30%%↑ 더 오름 %.0f%% | 1년째 값이 판 값보다 낮음 %.0f%% | 판 뒤 13주 안 -20%%↓ %.0f%%" % (n_, z.median(), z.mean(), z.quantile(.1), z.quantile(.25), z.quantile(.75), z.quantile(.9), pc(z > 0), y.wk.median(), pc(y.cap), y.gap.median(), y.gy.median(), y.more.median(), pc(y.more >= 30), pc(y.low), pc(y.dn <= -20)))
        for a, b in ((2, 0), (1, 0), (2, 1), (3, 2), (4, 0)):
            d = (X[a] - X[b]).values; w_ = np.where(d == 0, np.nan, d > 0) * 100; ok = ~np.isnan(w_); lo, hi = boot(d, tk); print("   %s − %s: 나은 비율 %.0f%% (%.0f~%.0f · 같음 %d건) · 평균 차이 %+.0f%%p (%+.0f~%+.0f) · 중앙 차이 %+.0f%%p" % ((NM[a], NM[b], np.nanmean(w_)) + boot(w_[ok], tk[ok]) + ((~ok).sum(), d.mean(), lo, hi, np.median(d))))
        F = V("wk", qq); print("   저점 깨짐이 RSI 꺾임보다 먼저 %.0f%% · 같은 주 %.0f%% · 나중 %.0f%%" % (pc(F[2] < F[1]), pc(F[2] == F[1]), pc(F[2] > F[1])))
        g = V("ret", qq).assign(big=V("more", qq)[0]); b = g[g.big >= 100]; print("   1년 안에 두 배 넘게 간 %d건에서 판 값 중앙: %s" % (len(b), " · ".join("%s %+.0f%%" % (NM[a], b[a].median()) for a in range(6)))); b = g[g.big < 30]; print("   30%%도 더 못 오른 %d건에서 판 값 중앙: %s" % (len(b), " · ".join("%s %+.0f%%" % (NM[a], b[a].median()) for a in range(6))))
if __name__ == "__main__": main()
