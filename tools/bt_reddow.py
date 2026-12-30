# 빨간 띠(40주선 +150%, 주봉 RSI(14) 73↑)가 처음 켜진 뒤 파는 법 비교: 바로 · RSI 꺾임(봉우리에서 10↓) · 직전 주봉 저점 깨짐(다우이론). 판정은 그 주까지의 값만, 파는 값은 다음 주 시가. 구글 호출 없음. 앱 변경 없음
from bt_redpeak import *
def lowbreak(l, c, q, k, end):                                 # q주 뒤부터 종가가 '확인된 가장 최근 저점'(앞뒤 k주보다 낮은 주, k주 뒤에 확인) 아래로 내려온 첫 주. 없으면 None
    L = None
    for i in range(max(2 * k, q - 60), end):
        p = i - k
        if all(l[p] < l[j] for j in range(p - k, i + 1) if j != p): L = l[p]
        if i > q and L is not None and c[i] < L: return i
    return None
def linestop(o, l, c, q, end):                                 # 손절선 = 주봉 종가 기준 가장 최근 눌림 저점(앞뒤 1주 종가보다 낮고 다음 주 종가가 올라와 확인된 것). 확인된 다음 주부터 장중에 닿으면 바로 팖(갭이면 시가). (주, 판 값, 선)
    L = None
    for i in range(max(3, q - 60), end + 1):
        p = i - 2                                              # i-1주 종가까지만 보고 선을 정함
        if c[p] < c[p-1] and c[p] < c[p+1]: L = c[p]
        if i > q and L is not None and l[i] <= L: return i, min(o[i], L), L
    return None
def midfail(h, l, c, m, e, end):                               # e주에 볼밴 중단(20주선)을 종가로 이탈한 뒤: 'up' 중단을 종가로 다시 넘음 · 'fail' 10%↑ 반등했지만 못 넘고 이탈 뒤 저점(종가) 아래로 다시 하락 · 'flat' 10% 반등 없이 끝 · 'open' 결판 안 남. (결과, 주, 반등 중 중단에 닿았나)
    lo = c[e]; bn = False; to = False
    for i in range(e + 1, end + 1):
        if c[i] > m[i]: return "up", i, True
        if bn:
            to = to or h[i] >= m[i]
            if c[i] < lo: return "fail", i, to
        elif c[i] >= lo * 1.1: bn = True; to = h[i] >= m[i]
        elif c[i] < lo: lo = c[i]
    return ("open" if bn else "flat"), end, to
def lowerhigh(o, h, l, c, q, end):                             # 다우이론: 최고점 -> 눌림 저점(종가) -> 반등했지만 최고점을 못 넘음 -> 그 저점에 닿으면 바로 팖(갭이면 시가). 새 최고점이 나오면 선을 지움. (주, 판 값, 선, 저점 주)
    b = max(1, q - 10); T = max(h[b:q+1]); tp = b + int(np.argmax(h[b:q+1])); L = None; lp = None
    for i in range(q, end + 1):                                # i주 장중: 선은 i-1주 종가까지로 정해져 있음
        if i > q:
            if L is not None and l[i] <= L: return i, min(o[i], L), L, lp
            if h[i] > T: T, tp, L, lp = h[i], i, None, None
        p = i - 1
        if p >= tp and p >= 1 and c[p] < c[p-1] and c[p] < c[i] and i > tp: L, lp = c[p], p   # i주 종가가 올라와 저점 확인. 그때까지 새 최고점이 없음 = 고점이 낮음
    return None
NM = ("바로", "RSI 꺾임", "저점 깨짐(앞뒤 1주)", "저점 깨짐(앞뒤 2주)", "반은 바로·반은 저점 깨짐", "1년 보유", "손절선(반등 저점) 닿으면 바로", "손절선을 주 종가로 깨면 다음 주", "반은 바로·반은 손절선", "고점 낮아지고 저점 깨짐", "반은 바로·반은 고점 낮아지고 저점 깨짐", "주봉 20선을 종가로 깨면 다음 주", "20선 이탈 뒤 반등이 20선에서 막히면")
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}; R = []; M = []; K = []
    def ev(h, l, c, m, e, n, t, g, top):
        k, i, to = midfail(h, l, c, m, e, e + 26); z = min(n, e + 53); return dict(t=t, g=g, k=k, to=to, w=i - e, dep=(c[e] / m[e] - 1) * 100, low=(l[e+1:z].min() / c[e] - 1) * 100, re=h[e+1:z].max() > top, aft=(l[i:min(n, i+27)].min() / c[i] - 1) * 100)
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
        mm = pd.Series(c).rolling(20).mean().values; i = 60
        while i < n - 27:                                      # 견주기: 빨간 띠가 1년 안에 없던 평소에, 10주 넘게 20주선 위에 있다가 처음 이탈
            if c[i] < mm[i] and (c[i-10:i] > mm[i-10:i]).all() and not (G[i-52:i+1] >= 1.5).any(): K.append(ev(h, l, c, mm, i, n, t, 0, h[i-10:i+1].max())); i += 26
            else: i += 1
        for z in humps(r, h):
            q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
            if not q or q[0] + 53 > n: continue
            q = q[0]; s = q + 1; m = o[s]; E = s + 51; top = h[s:s+52].max(); p30 = peak(h[s:s+52], l[s:s+52], m, .3)[0]; ex = [q, z["e"], lowbreak(l, c, q, 1, E), lowbreak(l, c, q, 2, E)]; P = []; W = []; C = []
            for e in ex:
                cap = e is None or e + 1 > E; i = E if cap else e + 1; P.append(c[E] if cap else o[i]); W.append(i - s); C.append(cap)
            P += [(P[0] + P[2]) / 2, c[E]]; W += [W[2], 51]; C += [C[2], False]; T = [0 if v else 0 for v in W]; y = linestop(o, l, c, q, E); P.append(y[1] if y else c[E]); W.append(y[0] - s if y else 51); C.append(y is None); T.append(1)
            LL = None; e = None
            for i in range(max(3, q - 60), E):
                if c[i-1] < c[i-2] and c[i-1] < c[i]: LL = c[i-1]
                if i > q and LL is not None and c[i] < LL: e = i; break
            P.append(o[e+1] if e else c[E]); W.append(e + 1 - s if e else 51); C.append(e is None); T.append(0); P.append((P[0] + P[6]) / 2); W.append(W[6]); C.append(C[6]); T.append(1); y = lowerhigh(o, h, l, c, q, E); P.append(y[1] if y else c[E]); W.append(y[0] - s if y else 51); C.append(y is None); T.append(1); P.append((P[0] + P[9]) / 2); W.append(W[9]); C.append(C[9]); T.append(1)
            m20 = pd.Series(c).rolling(20).mean().values; e = next((i for i in range(q + 1, E) if c[i] < m20[i]), None); P.append(o[e+1] if e else c[E]); W.append(e + 1 - s if e else 51); C.append(e is None); T.append(0)
            f = None if e is None else next((i for i in range(e + 1, E) if h[i] >= m20[i] * .97 and c[i] < m20[i]), None); P.append(o[f+1] if f else c[E]); W.append(f + 1 - s if f else 51); C.append(f is None); T.append(0)
            e2 = next((i for i in range(q + 1, min(q + 53, n)) if c[i] < m20[i]), None)
            if e2 and e2 + 26 < n: K.append(ev(h, l, c, m20, e2, n, t, 1, h[q:e2+1].max()))
            if y:                                              # 첫 하락이 20주선 위에서 멈췄나
                i, f, _, lp = y; z2 = next((j for j in range(i, min(i + 27, n - 1)) if c[j] < c[j-1] and c[j] < c[j+1]), None); M.append(dict(t=t, a=c[lp] > m20[lp], al=l[lp] > m20[lp], ga=(c[lp] / m20[lp] - 1) * 100, b=f > m20[i-1], gb=(f / m20[i-1] - 1) * 100, c1=np.nan if z2 is None else c[z2] > m20[z2], d13=bool((c[i:i+13] < m20[i:i+13]).any()), d26=bool((c[i:i+26] < m20[i:i+26]).any())))
            for a, nm in enumerate(NM):
                i = s + W[a]; u = l[i:i+13]; R.append(dict(id=(t, q), t=t, d=w["d"][q], a=a, ret=(P[a] / m - 1) * 100, wk=W[a], cap=C[a], gap=(P[a] / p30 - 1) * 100, gy=(P[a] / top - 1) * 100, low=c[E] < P[a], more=(max(h[i+T[a]:s+52].max() if i + T[a] < s + 52 else 0, P[a]) / P[a] - 1) * 100, dn=(u.min() / P[a] - 1) * 100))
    R = pd.DataFrame(R); mid = R.d.median(); V = lambda k, q: q.pivot(index="id", columns="a", values=k); pc = lambda v: v.mean() * 100
    def boot(d, tk, f=np.mean, B=2000):                        # 종목 단위로 다시 뽑아 95% 범위
        g = np.random.default_rng(1); by = [d[tk == u] for u in np.unique(tk)]; v = [f(np.concatenate([by[j] for j in g.integers(0, len(by), len(by))])) for _ in range(B)]; return np.percentile(v, 2.5), np.percentile(v, 97.5)
    print("종목 %d개 · 값은 모두 띠가 켜진 다음 주 시가(=바로 판 값) 대비 · 1년 안에 신호가 없으면 1년 뒤 종가로 셈. ⚠ 상장폐지 종목 없음" % len(S))
    for nm, qq in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid])):
        X = V("ret", qq); tk = np.array([i[0] for i in X.index]); print("\n===== %s %d건 종목 %d =====" % (nm, len(X), len(set(tk))))
        for a, n_ in enumerate(NM):
            y = qq[qq.a == a]; z = y.ret; print(" %-18s 중앙 %+.0f%% 평균 %+.0f%% 나쁜 10%% %+.0f%% 나쁜 25%% %+.0f%% 좋은 25%% %+.0f%% 좋은 10%% %+.0f%% | 바로보다 나음 %.0f%% | 파는 때 중앙 %.0f주 (신호 없음 %.0f%%) | 이번 상승 최고점보다 중앙 %+.0f%% · 1년 최고점보다 %+.0f%% | 판 뒤 1년 안에 더 오른 폭 중앙 %+.0f%% · 30%%↑ 더 오름 %.0f%% | 1년째 값이 판 값보다 낮음 %.0f%% | 판 뒤 13주 안 -20%%↓ %.0f%%" % (n_, z.median(), z.mean(), z.quantile(.1), z.quantile(.25), z.quantile(.75), z.quantile(.9), pc(z > 0), y.wk.median(), pc(y.cap), y.gap.median(), y.gy.median(), y.more.median(), pc(y.more >= 30), pc(y.low), pc(y.dn <= -20)))
        for a, b in ((12, 0), (12, 11), (9, 0), (9, 1), (9, 6), (9, 2), (10, 0), (11, 0), (11, 9), (6, 0), (6, 1), (6, 2), (6, 7), (8, 0), (2, 0), (1, 0), (2, 1), (3, 2), (4, 0)):
            d = (X[a] - X[b]).values; w_ = np.where(d == 0, np.nan, d > 0) * 100; ok = ~np.isnan(w_); lo, hi = boot(d, tk); print("   %s − %s: 나은 비율 %.0f%% (%.0f~%.0f · 같음 %d건) · 평균 차이 %+.0f%%p (%+.0f~%+.0f) · 중앙 차이 %+.0f%%p" % ((NM[a], NM[b], np.nanmean(w_)) + boot(w_[ok], tk[ok]) + ((~ok).sum(), d.mean(), lo, hi, np.median(d))))
        F = V("wk", qq); print("   저점 깨짐이 RSI 꺾임보다 먼저 %.0f%% · 같은 주 %.0f%% · 나중 %.0f%%" % (pc(F[2] < F[1]), pc(F[2] == F[1]), pc(F[2] > F[1])))
        g = V("ret", qq).assign(big=V("more", qq)[0]); b = g[g.big >= 100]; print("   1년 안에 두 배 넘게 간 %d건에서 판 값 중앙: %s" % (len(b), " · ".join("%s %+.0f%%" % (NM[a], b[a].median()) for a in range(len(NM))))); b = g[g.big < 30]; print("   30%%도 더 못 오른 %d건에서 판 값 중앙: %s" % (len(b), " · ".join("%s %+.0f%%" % (NM[a], b[a].median()) for a in range(len(NM)))))
    M = pd.DataFrame(M); print("\n===== 첫 하락과 주봉 20선 (고점이 낮아지고 저점이 깨진 %d건) =====" % len(M))
    print(" 최고점 뒤 첫 눌림 저점: 종가가 20주선 위 %.0f%% · 장중 저가도 위 %.0f%% · 20주선보다 중앙 %+.0f%%" % (pc(M.a), pc(M.al), M.ga.median())); print(" 그 저점이 깨져 판 순간: 20주선 위 %.0f%% · 중앙 %+.0f%%" % (pc(M.b), M.gb.median())); print(" 깨진 뒤 처음 멈춘 저점(종가): 20주선 위 %.0f%% | 깨진 뒤 13주 안에 20주선을 종가로 깸 %.0f%% · 26주 안 %.0f%%" % (pc(M.c1.dropna().astype(float)), pc(M.d13), pc(M.d26)))
    K = pd.DataFrame(K); print("\n===== 볼밴 중단(20주선)을 종가로 이탈한 뒤 26주 =====")
    for g_, nm in ((1, "빨간 띠 뒤 첫 이탈"), (0, "평소 이탈(1년 안 빨간 띠 없음)")):
        q = K[K.g == g_]; v = lambda k: pc(q.k == k); z = q[q.k.isin(["up", "fail"])]; f = (z.k == "fail").values * 100.; print(" %s %d건 종목 %d | 반등했지만 중단 못 넘고 다시 하락 %.0f%% (그중 중단에 닿기는 함 %.0f%%) · 중단 다시 넘음 %.0f%% · 10%% 반등도 없음 %.0f%% · 결판 안 남 %.0f%% | 넘음/막힘만 보면 막힘 %.0f%% (%.0f~%.0f) | 이탈 뒤 1년 최저 중앙 %+.0f%% · 최고점 다시 넘음 %.0f%%" % ((nm, len(q), q.t.nunique(), v("fail"), pc(q.to[q.k == "fail"].astype(float)), v("up"), v("flat"), v("open"), f.mean()) + boot(f, z.t.values) + (q.low.median(), pc(q.re))))
        for k, x in (("up", "중단을 다시 넘은 경우"), ("fail", "막히고 다시 하락한 경우")): u = q[q.k == k]; print("     %s: %d건 · 이탈 뒤 중앙 %.0f주 · 그 뒤 26주 안 최저 중앙 %+.0f%% · 1년 안 최고점 다시 넘음 %.0f%%" % (x, len(u), u.w.median(), u.aft.median(), pc(u.re)))
if __name__ == "__main__": main()
