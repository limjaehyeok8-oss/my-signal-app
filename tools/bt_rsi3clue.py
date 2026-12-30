# 과열 중 40주선 +X%를 처음 넘은 주: 시작이었나 끝이었나를 그때 보이던 네 단서로 가를 수 있나. 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
CL = (("sp", "13주 동안 오른 폭 %"), ("age", "40주선 위로 올라선 지(주)"), ("vol", "거래량: 최근 4주 / 그 앞 40주(배)"), ("k", "몇 번째 과열"))
def clue(r, h, c, v, G, a, q):                                 # q주까지의 값만 씀
    P = humps(r[:q+1], h[:q+1]); p = a + int(np.argmax(r[a:q+1])); y = P[-1] if P else None
    k = y["k"] + 1 if y and p - y["p"] <= 40 and h[a:q+1].max() > y["top"] and np.nanmin(r[y["p"]:p+1]) >= 40 else 1
    b = np.flatnonzero(G[:q+1] < 0); f = np.flatnonzero(~np.isnan(G[:q+1]))
    return dict(sp=(c[q] / c[q-13] - 1) * 100 if q >= 13 else np.nan, age=float(q - b[-1]) if len(b) else float(q - f[0]), vol=v[q-3:q+1].mean() / v[q-43:q-3].mean() if q >= 43 and v[q-43:q-3].mean() > 0 else np.nan, k=float(k))
def out(h, l, e, up=1.5, dn=.7):                               # 1 시작, -1 끝, 0 둘 다 아님. 같은 주에 둘 다면 순서를 몰라 끝으로 셈
    a = np.flatnonzero(h >= e * up); b = np.flatnonzero(l <= e * dn); a = a[0] if len(a) else 999; b = b[0] if len(b) else 999
    return 0 if a == b == 999 else 1 if a < b else -1
def bt(A, B, f, N=2000):                                       # 종목 단위로 다시 뽑은 차이의 95% 범위
    g = np.random.default_rng(1); T = sorted(set(A.t) | set(B.t)); a = {t: f(x).values for t, x in A.groupby("t")}; b = {t: f(x).values for t, x in B.groupby("t")}; z = np.array([]); D = []
    for _ in range(N):
        s = [T[i] for i in g.integers(0, len(T), len(T))]; u = np.concatenate([a.get(t, z) for t in s]); w = np.concatenate([b.get(t, z) for t in s])
        if len(u) and len(w): D.append(u.mean() - w.mean())
    lo, hi = np.percentile(D, [2.5, 97.5]); return "%+.0f%%p (%+.0f~%+.0f) %s" % (f(A).mean() - f(B).mean(), lo, hi, "뚜렷" if lo > 0 or hi < 0 else "우연일 수 있음")
def line(nm, q): print("     %-26s %4d건 종목 %3d | 시작 %2.0f%% 끝 %2.0f%% 어중간 %2.0f%% | 26주 뒤 중앙 %+.0f%% 1년 뒤 중앙 %+.0f%% 평균 %+.0f%% 오른 비율 %.0f%%" % (nm, len(q), q.t.nunique(), (q.y == 1).mean() * 100, (q.y == -1).mean() * 100, (q.y == 0).mean() * 100, q.r26.median(), q.r52.median(), q.r52.mean(), (q.r52 > 0).mean() * 100))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}; R = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    def prep(x): w = weekly(x); return w, rs(w["ac"], 14), (w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1) * 100, x["Volume"].groupby(x.index.to_period("W-FRI")).sum().values.astype(float)
    for t, x in S.items():
        w, r, G, v = prep(x); n = len(w["c"]); o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; assert len(v) == n, (t, len(v), n)
        for z in humps(r, h):
            for X in (100, 150):
                q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= X]
                if not q or q[0] + 53 > n: continue
                q = q[0]; s = q + 1; e = o[s]; R.append(dict(X=X, t=t, d=w["d"][q], y=out(h[s:s+52], l[s:s+52], e), r26=(c[s+25] / e - 1) * 100, r52=(c[s+51] / e - 1) * 100, **clue(r, h, c, v, G, z["a"], q)))
    R = pd.DataFrame(R); st = lambda q: (q.y == 1) * 100.
    print("종목 %d개. 시작 = 30%% 빠지기 전에 50%% 더 오름, 끝 = 50%% 오르기 전에 30%% 빠짐 (1년 안, 넘은 다음 주 시가 기준). 단서는 넘은 주까지의 값만 씀. ⚠ 상장폐지 종목 없음" % len(S))
    for X in (150, 100):
        A = R[R.X == X].sort_values("d"); mid = A.d.median(); H1, H2 = A[A.d < mid], A[A.d >= mid]; print("\n===== 40주선 +%d%% 처음 넘음 =====" % X); line("전체", A); line("앞 절반", H1); line("뒤 절반", H2); W = {}
        for c_, nm in CL:
            q = A.dropna(subset=[c_]); print("   ■ " + nm)
            if c_ == "k": G_ = [("1번째", q[q.k == 1]), ("2번째", q[q.k == 2]), ("3번째 이상", q[q.k >= 3])]; lo, hi = q[q.k == 1], q[q.k >= 2]; cut = 1.5
            else: a, b = q[c_].quantile([1/3, 2/3]); G_ = [("낮은 3분의 1 (~%.1f)" % a, q[q[c_] <= a]), ("가운데", q[(q[c_] > a) & (q[c_] <= b)]), ("높은 3분의 1 (%.1f~)" % b, q[q[c_] > b])]; lo, hi = G_[0][1], G_[2][1]; cut = q[q.d < mid][c_].median()
            for m, u in G_:
                if len(u): line(m, u)
            f = lambda P, J: "%+.0f" % (st(P[J(P)]).mean() - st(lo[J(lo)]).mean()) if len(P[J(P)]) and len(lo[J(lo)]) else "?"
            print("     높은 쪽 - 낮은 쪽: 시작 비율 %s | 앞 절반 %s · 뒤 절반 %s %%p" % (bt(hi, lo, st), f(hi, lambda u: u.d < mid), f(hi, lambda u: u.d >= mid)))
            h1 = H1.dropna(subset=[c_]); W[c_] = (cut, np.sign(st(h1[h1[c_] > cut]).mean() - st(h1[h1[c_] <= cut]).mean()) or 1)
        sc = lambda P: sum(((P[c_] > cu) == (sg > 0)).astype(int) for c_, (cu, sg) in W.items())          # 앞 절반에서 배운 방향으로 점수 0~4, 뒤 절반에서 확인
        print("   ■ 네 단서 합치기 (앞 절반에서 정한 기준: %s)" % ", ".join("%s %s %.1f" % (c_, ">" if sg > 0 else "<=", cu) for c_, (cu, sg) in W.items()))
        for m, P in (("앞 절반(배운 곳)", H1), ("뒤 절반(처음 보는 곳)", H2)):
            P = P.dropna(subset=[c_ for c_, _ in CL]); s_ = sc(P); a, b = P[s_ >= 3], P[s_ <= 1]; print("    " + m)
            for u, j in ((a, "시작 쪽 단서 3~4개"), (P[s_ == 2], "2개"), (b, "0~1개")):
                if len(u): line(j, u)
            if min(len(a), len(b)) >= 5: print("     차이: 시작 비율 %s" % bt(a, b, st))
        for t in ("NTSK",) if X == 150 else ():
            try:
                x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); x = x[(x[COLS[:5]] > 0).all(axis=1)][COLS]; w, r, G, v = prep(x); n = len(r); i = n - 1
                a = i
                while a > 0 and not (r[a] <= np.nanmax(r[a:i+1]) - 10): a -= 1
                print("   [%s] 마지막 주 %s · RSI %.0f · 40주선 %+.0f%% · 그때 단서 %s" % (t, str(w["d"][-1])[:10], r[-1], G[-1], {k: round(z, 1) for k, z in clue(r, w["ah"], w["ac"], v, G, a, i).items()}))
            except Exception as E: print("  NTSK 실패", str(E)[:80])
if __name__ == "__main__": main()
