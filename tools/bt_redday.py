# 일봉 20일선: 빨간 띠(40주선 +150%) 종목이 오르는 동안 20일선 위에 있었나, 종가로 이탈하면 다음 날 시가에 팔기, 이탈 뒤 반등이 20일선에서 막히나. 구글 호출 없음. 앱 변경 없음
from bt_reddow import *
NM2 = ("바로", "20일선 이탈", "20일선 이탈(2일 연속)", "고점 낮아지고 저점 깨짐(주봉)", "20일선 이탈 뒤 반등이 막히면", "1년 보유")
def daybreak(c, m, a, end, k=1):                               # a일부터 종가가 20일선 아래로 k일 연속 끝난 첫날
    for i in range(a, end):
        if i >= k - 1 and all(c[i-j] < m[i-j] for j in range(k)): return i
    return None
def dayfail(c, m, e, end, up=1.05):                            # 이탈 뒤: 'up' 20일선 다시 넘음 · 'fail' 5%↑ 반등했지만 못 넘고 저점(종가) 아래로 · 'flat' 반등 없이 끝 · 'open' 결판 안 남
    lo = c[e]; bn = False
    for i in range(e + 1, end + 1):
        if c[i] > m[i]: return "up", i
        if bn and c[i] < lo: return "fail", i
        if not bn and c[i] >= lo * up: bn = True
        elif not bn and c[i] < lo: lo = c[i]
    return ("open" if bn else "flat"), end
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}; R = []; K = []; Z = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; wo, wh, wl, wc = w["ao"], w["ah"], w["al"], w["ac"]
        f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [x[k].values * f for k in ("Open", "High", "Low", "Close")]; N = len(c); m = pd.Series(c).rolling(20).mean().values; ix = pd.DatetimeIndex(x.index); wk_end = lambda i: int(ix.searchsorted(pd.Timestamp(w["d"][i]), side="right"))   # i주 마지막 거래일 다음 날 번호
        def after(e, g, top): k, i = dayfail(c, m, e, min(e + 60, N - 1)); K.append(dict(t=t, g=g, k=k, w=i - e, dn=(l[e+1:e+64].min() / o[e+1] - 1) * 100, re=h[e+1:e+64].max() > top, re1=h[e+1:e+253].max() > top))
        red = np.zeros(N, bool)
        for i in np.where(G >= 1.5)[0]: j = wk_end(i) - 1; red[max(0, j - 5):j + 1] = True
        rc = np.r_[0, np.cumsum(red)]; i = 280
        while i < N - 254:                                     # 견주기: 1년 안에 빨간 띠가 없던 평소에, 20일 넘게 위에 있다가 이탈
            if c[i] < m[i] and (c[i-20:i] > m[i-20:i]).all() and rc[i+1] - rc[i-252] == 0: after(i, 0, h[i-20:i+1].max()); i += 60
            else: i += 1
        for z in humps(r, wh):
            q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
            if not q or q[0] + 53 > n: continue
            q = q[0]; s = q + 1; b = wk_end(q); E = min(wk_end(s + 51) - 1, N - 1); p = o[b]; tp = b + int(np.argmax(h[b:E+1])); top = h[tp]; p30 = peak(h[b:E+1], l[b:E+1], p, .3); e1 = daybreak(c, m, b, E); e2 = daybreak(c, m, b, E, 2); y = lowerhigh(wo, wh, wl, wc, q, s + 51)
            fl = None
            if e1 is not None:
                fl = next((i for i in range(e1 + 1, E) if c[i] > m[i] or (h[i] >= m[i] * .98 and c[i] < m[i])), None)   # 이탈 뒤 20일선 2% 안까지 올라왔는데 종가는 못 넘은 첫날. 먼저 종가로 넘으면 계속 들고 다음 이탈부터 다시 봄
                while fl is not None and c[fl] > m[fl]:
                    e = daybreak(c, m, fl, E); fl = None if e is None else next((i for i in range(e + 1, E) if c[i] > m[i] or (h[i] >= m[i] * .98 and c[i] < m[i])), None)
                if e1 + 64 < N: after(e1, 1, h[b-5:e1+1].max())
            C = [None if v is None else v + 1 for v in (e1, e2)]; P = [p] + [c[E] if v is None else o[v] for v in C]; W = [0] + [(E if v is None else v) - b for v in C]
            P.append(y[1] if y else c[E]); W.append(wk_end(y[0]) - 1 - b if y else E - b); P.append(o[fl+1] if fl is not None else c[E]); W.append((fl + 1 if fl is not None else E) - b); P.append(c[E]); W.append(E - b); cap = [False, e1 is None, e2 is None, y is None, fl is None, False]
            for a in range(6): j = b + W[a]; R.append(dict(id=(t, q), t=t, d=w["d"][q], a=a, ret=(P[a] / p - 1) * 100, wk=W[a] / 5, cap=cap[a], gap=(P[a] / p30[0] - 1) * 100, more=(max(h[j:E+1].max(), P[a]) / P[a] - 1) * 100, low=c[E] < P[a], dn=(l[j:j+64].min() / P[a] - 1) * 100))
            tq = b + p30[1] - 1 if p30[1] else b - 1; a0 = max(20, b - 65); u = c[a0:tq+1] < m[a0:tq+1]; st = int(u[0]) + int((u[1:] & ~u[:-1]).sum()); Z.append(dict(t=t, ab=(~u).mean() * 100, st=st, st2=int((~u[1:] & u[:-1]).sum()), bt=int((c[b:tq+1] < m[b:tq+1]).any()) if tq >= b else 0, d0=(p / m[b-1] - 1) * 100, tpb=(p30[0] / m[max(b, tq)] - 1) * 100))
    R = pd.DataFrame(R); mid = R.d.median(); V = lambda k, q: q.pivot(index="id", columns="a", values=k); pc = lambda v: v.mean() * 100
    def boot(d, tk, B=2000):
        g = np.random.default_rng(1); by = [d[tk == u] for u in np.unique(tk)]; v = [np.concatenate([by[j] for j in g.integers(0, len(by), len(by))]).mean() for _ in range(B)]; return np.percentile(v, 2.5), np.percentile(v, 97.5)
    print("종목 %d개 · 값은 띠가 켜진 다음 주 첫날 시가(=바로 판 값) 대비 · 신호 없으면 1년 뒤 종가. ⚠ 상장폐지 종목 없음" % len(S)); Z = pd.DataFrame(Z)
    print("\n===== 오르는 동안 20일선 위에 있었나 (띠 켜지기 13주 전 ~ 이번 상승 최고점, %d건) =====\n 종가가 20일선 위였던 날 중앙 %.0f%% 평균 %.0f%% | 이탈이 한 번도 없음 %.0f%% · 1번 %.0f%% · 2번 %.0f%% · 3번↑ %.0f%% | 띠가 켜진 뒤 최고점 전에 이탈 %.0f%% | 띠가 켜졌을 때 20일선보다 중앙 %+.0f%% · 최고점은 20일선보다 %+.0f%%" % (len(Z), Z.ab.median(), Z.ab.mean(), pc(Z.st == 0), pc(Z.st == 1), pc(Z.st == 2), pc(Z.st >= 3), pc(Z.bt), Z.d0.median(), Z.tpb.median()))
    for nm, qq in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid])):
        X = V("ret", qq); tk = np.array([i[0] for i in X.index]); print("\n===== %s %d건 종목 %d =====" % (nm, len(X), len(set(tk))))
        for a, n_ in enumerate(NM2):
            y = qq[qq.a == a]; z = y.ret; print(" %-18s 중앙 %+.0f%% 평균 %+.0f%% 나쁜 10%% %+.0f%% 나쁜 25%% %+.0f%% 좋은 25%% %+.0f%% 좋은 10%% %+.0f%% | 바로보다 나음 %.0f%% | 파는 때 중앙 %.1f주 (신호 없음 %.0f%%) | 이번 상승 최고점보다 중앙 %+.0f%% | 판 뒤 1년 안에 30%%↑ 더 오름 %.0f%% · 중앙 %+.0f%% | 1년째 값이 판 값보다 낮음 %.0f%% | 판 뒤 13주 안 -20%%↓ %.0f%%" % (n_, z.median(), z.mean(), z.quantile(.1), z.quantile(.25), z.quantile(.75), z.quantile(.9), pc(z > 0), y.wk.median(), pc(y.cap), y.gap.median(), pc(y.more >= 30), y.more.median(), pc(y.low), pc(y.dn <= -20)))
        for a, b in ((1, 0), (3, 0), (1, 3), (2, 1), (4, 1)):
            d = (X[a] - X[b]).values; ok = d != 0; w_ = (d[ok] > 0) * 100.; lo, hi = boot(d, tk); print("   %s − %s: 나은 비율 %.0f%% (%.0f~%.0f · 같음 %d건) · 평균 차이 %+.0f%%p (%+.0f~%+.0f) · 중앙 차이 %+.0f%%p" % ((NM2[a], NM2[b], w_.mean()) + boot(w_, tk[ok]) + ((~ok).sum(), d.mean(), lo, hi, np.median(d))))
        g = X.assign(big=V("more", qq)[0])
        for b, nn in ((g[g.big >= 100], "1년 안에 두 배 넘게 간"), (g[g.big < 30], "30%도 더 못 오른")): print("   %s %d건에서 판 값 중앙: %s" % (nn, len(b), " · ".join("%s %+.0f%%" % (NM2[a], b[a].median()) for a in range(6))))
    K = pd.DataFrame(K); print("\n===== 20일선을 종가로 이탈한 뒤 60거래일 =====")
    for g_, nm in ((1, "빨간 띠 뒤 첫 이탈"), (0, "평소 이탈(1년 안 빨간 띠 없음)")):
        q = K[K.g == g_]; v = lambda k: pc(q.k == k); z = q[q.k.isin(["up", "fail"])]; f = (z.k == "fail").values * 100.; print(" %s %d건 종목 %d | 20일선 다시 넘음 %.0f%% · 5%% 반등했지만 못 넘고 다시 하락 %.0f%% · 5%% 반등도 없음 %.0f%% · 결판 안 남 %.0f%% | 넘음/막힘만 보면 막힘 %.0f%% (%.0f~%.0f) | 13주 안 최고점 다시 넘음 %.0f%% · 1년 안 %.0f%% | 13주 안 최저 중앙 %+.0f%% · -20%%↓ %.0f%%" % ((nm, len(q), q.t.nunique(), v("up"), v("fail"), v("flat"), v("open"), f.mean()) + boot(f, z.t.values) + (pc(q.re), pc(q.re1), q.dn.median(), pc(q.dn <= -20))))
        for k, x_ in (("up", "다시 넘은 경우"), ("fail", "막힌 경우")): u = q[q.k == k]; print("     %s %d건: 이탈 뒤 중앙 %.0f일 · 13주 안 최고점 다시 넘음 %.0f%% · 1년 안 %.0f%% · 13주 안 -20%%↓ %.0f%%" % (x_, len(u), u.w.median(), pc(u.re), pc(u.re1), pc(u.dn <= -20)))
    print("\n===== 보내주신 종목 (2026-03부터) =====")
    import yfinance as yf
    for t in "MU SNDK LITE 000660.KS RKLB NTSK".split():
        try:
            x = yf.download(t, start="2024-01-01", auto_adjust=False, progress=False); x.columns = [z[0] if isinstance(z, tuple) else z for z in x.columns]; x = x.dropna(subset=COLS); w = weekly(x); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, c = [x[k].values for k in ("Open", "High", "Close")]; m = pd.Series(c).rolling(20).mean().values; ix = pd.DatetimeIndex(x.index); dd = lambda i: str(ix[i])[:10]
            tp = int(np.argmax(h)); i = max(20, tp - 90); L = []
            while i < len(c):
                if c[i] < m[i] and c[i-1] >= m[i-1]: j = next((v for v in range(i + 1, len(c)) if c[v] > m[v]), None); L.append("%s 종가 %.2f (20일선 %.2f) 다음 날 시가 %s → %s" % (dd(i), c[i], m[i], "%.2f" % o[i+1] if i + 1 < len(c) else "-", "%s 다시 넘음" % dd(j) if j else "아직 못 넘음"))
                i += 1
            u = c[max(20, tp - 90):tp + 1] > m[max(20, tp - 90):tp + 1]; print(" [%s] 최고점 %s %.2f · 그 전 90일 중 20일선 위 %.0f%% · 지금 %.2f (20일선 %.2f)\n    이탈: %s" % (t, dd(tp), h[tp], u.mean() * 100, c[-1], m[-1], "\n          ".join(L[:14])))
        except Exception as e: print("  %s 실패 %s" % (t, str(e)[:80]))
if __name__ == "__main__": main()
