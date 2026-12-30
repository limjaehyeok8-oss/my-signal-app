# 20일선이 깨졌을 때 어떻게 파나 (빨간 띠가 켜진 다음 주에 들고 있던 것, 최대 6개월). 판정은 그날 종가까지, 파는·사는 값은 다음 날 시가. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
FE = .0025
NW = ("깨지면 다음 날 전부 팖", "반만 팔고, 나머지는 5일 안에 회복 못 하면 팖", "3일 기다려 회복 못 하면 전부 팖", "5일 기다려 회복 못 하면 전부 팖", "20일선보다 3% 넘게 깨지면 전부 팖", "20일선보다 5% 넘게 깨지면 전부 팖", "전부 팔고, 회복하면 다시 삼", "20일선 안 보고 6개월 보유")
def wait(o, c, m, b, end, k):                                  # 종가가 20일선 아래로 k일 연속이면 다음 날 시가에 팖 (k=1 바로). (판 날, 값)
    n = 0
    for i in range(b, end):
        n = n + 1 if c[i] < m[i] else 0
        if n >= k: return i + 1, o[i+1] * (1 - FE)
    return end, c[end] * (1 - FE)
def deep(o, c, m, b, end, x):
    for i in range(b, end):
        if c[i] < m[i] * (1 - x): return i + 1, o[i+1] * (1 - FE)
    return end, c[end] * (1 - FE)
def again(o, c, m, b, end):
    V = 1.; p = o[b]; n = 0
    for i in range(b, end):
        if p is not None and c[i] < m[i]: V *= o[i+1] / p * (1 - FE); p = None; n += 1
        elif p is None and c[i] > m[i]: p = o[i+1]
    if p is not None: V *= c[end] / p * (1 - FE)
    return V, n
def half(o, c, m, b, end):                                     # 깨지면 절반 팖. 5일 안에 종가로 회복하면 나머지는 계속 들고 다음 깨짐 때 전부, 5일 연속 못 넘으면 전부
    e = next((i for i in range(b, end) if c[i] < m[i]), None)
    if e is None: return c[end] * (1 - FE), end
    a = o[e+1] * (1 - FE); r = next((i for i in range(e + 1, min(e + 5, end)) if c[i] > m[i]), None); i, p = wait(o, c, m, e if r is None else r, end, 5 if r is None else 1); return (a + p) / 2, i
def one7(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 70 > N or bad[E+69] - bad[max(0, b - 200)] > 0: continue
        p = o[b]; a = wait(o, c, m, b, E, 1); H = half(o, c, m, b, E); X = [a[1], H[0], wait(o, c, m, b, E, 3)[1], wait(o, c, m, b, E, 5)[1], deep(o, c, m, b, E, .03)[1], deep(o, c, m, b, E, .05)[1]]; V, k = again(o, c, m, b, E); v = dict(t=t, d=w["d"][q], dv=dv[b-1], nt=k, **{"s%d" % i: (u / p - 1) * 100 for i, u in enumerate(X)}); v["s6"] = (V - 1) * 100; v["s7"] = (c[E] / p * (1 - FE) - 1) * 100
        e = next((i for i in range(b, E) if c[i] < m[i]), None)
        if e is not None:                                      # 깨진 뒤 며칠 만에 회복했나, 회복 여부별 그 뒤
            y = next((i for i in range(e + 1, e + 61) if c[i] > m[i]), None); v.update(rd=np.nan if y is None else y - e, dp=(c[e] / m[e] - 1) * 100, dn=(l[e+1:e+61].min() / o[e+1] - 1) * 100, up=(h[e+1:e+61].max() / o[e+1] - 1) * 100, br=1)
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one7(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개 · 빨간 띠 %d건 · 띠 켜진 다음 주 시가 대비 · 최대 6개월 · 비용 0.25%% · ⚠ 상장폐지 종목 없음" % (n, len(R)))
    def boot(d, tk, B=1000):
        g = np.random.default_rng(1); u, k = np.unique(tk, return_inverse=True); S = np.bincount(k, d); K = np.bincount(k); I = g.integers(0, len(u), (B, len(u))); v = S[I].sum(1) / K[I].sum(1); return np.percentile(v, 2.5), np.percentile(v, 97.5)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 하루 100만 달러 이상", R[R.dv >= DV])):
        if len(q) < 20: continue
        print("\n===== %s %d건 종목 %d =====" % (nm, len(q), q.t.nunique())); s0 = q.s0
        for i, x in enumerate(NW):
            v = q["s%d" % i]; d = v - s0; k = d.abs() > 1e-9; bb = boot((d[k] > 0).values * 100., q.t[k].values) if k.sum() > 5 else (0, 0); bm = boot(d.clip(d.quantile(.01), d.quantile(.99)).values, q.t.values); print("  %-22s 중앙 %+.1f%% 평균 %+.1f%% (위아래 1%% 누른 평균 %+.1f%%) 이익 %.0f%% 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%%s" % (x, v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), pc(v > 0), v.quantile(.1), v.quantile(.9), "" if not i else " | 전부 팔기보다 나음 %.0f%% (%.0f~%.0f · 같음 %d건) 평균 차이 %+.1f~%+.1f%%p" % (pc(d[k] > 0), bb[0], bb[1], (~k).sum(), bm[0], bm[1])))
        z = q[q.br == 1]; rr = z.rd; print("  다시 사는 방법은 6개월에 중앙 %.0f번 팖 | 깨진 뒤 회복: 3일 안 %.0f%% · 5일 안 %.0f%% · 10일 안 %.0f%% · 20일 안 %.0f%% · 60일 안 %.0f%%" % (q.nt.median(), pc(rr <= 3), pc(rr <= 5), pc(rr <= 10), pc(rr <= 20), pc(rr <= 60)))
        for x, u in (("5일 안에 회복", z[rr <= 5]), ("5일 안에 회복 못 함", z[~(rr <= 5)]), ("깨진 날 20일선보다 3% 안쪽", z[z.dp > -3]), ("깨진 날 3~8% 아래", z[(z.dp <= -3) & (z.dp > -8)]), ("깨진 날 8% 넘게 아래", z[z.dp <= -8])):
            if len(u) >= 10: print("     %s %d건 | 판 다음 날 값에서 60일 안: +20%%↑ %.0f%% · -20%%↓ %.0f%% · 5일 안 회복 %.0f%%" % (x, len(u), pc(u.up >= 20), pc(u.dn <= -20), pc(u.rd <= 5)))
if __name__ == "__main__": main()
