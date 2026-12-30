# 궁금한 것: (1) 20일선 규칙이 평소 종목에서도 통하나 (2) 10·20·50·200일선 중 무엇이 나은가 (3) 비슷한 종목이 같이 오를 때 더 잘 맞나. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
MA = (10, 20, 50, 200); FEE1 = .0025
def curve(o, c, k):                                            # 종가가 k일선 위면 다음 날 시가부터 들고, 아래면 다음 날 시가에 팖. (누적 로그 수익, 누적 매도 횟수, 들고 있나). t일 값 = o[t]→o[t+1] 구간
    m = pd.Series(c).rolling(k).mean().values; held = np.r_[False, (c > m)[:-1]]; lr = np.r_[np.log(o[1:] / o[:-1]), 0.]; sell = held & ~np.r_[held[1:], False]; return np.r_[0, np.cumsum(np.where(held, lr, 0) + np.where(sell, np.log(1 - FEE1), 0))], np.r_[0, np.cumsum(sell)], held
def yr(V, b, n=126): L, S, H = V; return (np.exp(L[b+n] - L[b]) - 1) * 100, S[b+n] - S[b]
def one5(t, x):
    w = weekly(x); n = len(w["c"]); R = []; Z = []
    f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [x[k].values * f for k in ("Open", "High", "Low", "Close")]; N = len(c); ws = (np.array([d.toordinal() for d in w["d"]]) - 1) // 7, w["ac"].astype("float32")
    if N < 760 or n < 160: return R, Z, ws
    V = {k: curve(o, c, k) for k in MA}; C200 = pd.Series(c).rolling(200).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; O, Hi, Lo, C = [x[k].values for k in ("Open", "High", "Low", "Close")]
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (Lo * 6 < np.minimum(O, C)))]
    def row(b, **a):
        v = dict(t=t, hold=(o[b+126] / o[b] - 1) * 100, mdd=(l[b:b+126] / np.maximum.accumulate(h[b:b+126]) - 1).min() * 100, **a)
        for k in MA: v["r%d" % k], v["n%d" % k] = yr(V[k], b)
        return v
    for b in range(330, N - 253, 126):
        if dv[b-1] >= DV and bad[b+253] - bad[b-200] == 0:
            u = c[b-1] > C200[b-1]; s = C200[b-1] / C200[b-127] - 1; Z.append(row(b, d=x.index[b], g="오르는 추세" if u and s > .03 else "내리는 추세" if not u and s < 0 else "그 밖"))
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q or q[0] + 53 > n: continue
        q = q[0]; b = w["e"][q] + 1
        if b + 254 > N or b < 220 or bad[b+253] - bad[b-200] > 0: continue
        p30 = peak(w["ah"][q+1:q+53], w["al"][q+1:q+53], o[b], .3)[0]; R.append(row(b, d=w["d"][q], wk=int(ws[0][q]), dv=dv[b-1], p30=(p30 / o[b] - 1) * 100, dn13=(l[b:b+63].min() / o[b] - 1) * 100))
    return R, Z, ws
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; Z = []; W = {}; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: a, b, W[t] = one5(t, x); R += a; Z += b
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); Z = pd.DataFrame(Z); T = list(W); lo = min(w[0][0] for w in W.values()); hi = max(w[0][-1] for w in W.values()); A = np.full((hi - lo + 1, len(T)), np.nan, "float32")
    for i, t in enumerate(T): A[W[t][0] - lo, i] = W[t][1]
    A = pd.DataFrame(A).ffill(limit=2).values
    with np.errstate(all="ignore"): X = A[1:] / A[:-1] - 1; X = np.vstack([np.full((1, len(T)), np.nan, "float32"), X - np.nanmedian(X, axis=1, keepdims=True)])
    def mate(t, wk):                                           # 그 주까지 52주 동안 전체 움직임을 뺀 주간 수익이 가장 비슷한 8종목의 26주 수익 중앙 - 전체 중앙
        i = T.index(t); k = wk - lo
        if k < 53: return np.nan
        Y = X[k-51:k+1]; y = Y[:, i]; g = ~np.isnan(y)
        if g.sum() < 40: return np.nan
        Y = Y[g]; y = y[g]; ok = ~np.isnan(Y).any(axis=0); ok[i] = False; J = np.where(ok)[0]; Y = Y[:, J]; Y = Y - Y.mean(0); y = y - y.mean(); co = (Y * y[:, None]).sum(0) / (np.sqrt((Y ** 2).sum(0) * (y ** 2).sum()) + 1e-12); J = J[co < .97]; co = co[co < .97]
        if len(J) < 50: return np.nan
        g26 = (A[k] / A[k-26] - 1) * 100; return np.nanmedian(g26[J[np.argsort(-co)[:8]]]) - np.nanmedian(np.delete(g26, i))
    R["mt"] = [mate(t, k) for t, k in zip(R.t, R.wk)]
    def boot(d, tk, B=1000):
        g = np.random.default_rng(1); u, k = np.unique(tk, return_inverse=True); S = np.bincount(k, d); K = np.bincount(k); I = g.integers(0, len(u), (B, len(u))); v = S[I].sum(1) / K[I].sum(1); return np.percentile(v, 2.5), np.percentile(v, 97.5)
    def tab(nm, q):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); return
        print("■ %s %d건 종목 %d · 6개월 안 최대 낙폭 중앙 %.0f%%" % (nm, len(q), q.t.nunique(), q.mdd.median()))
        for k, x in (("hold", "그냥 보유"),) + tuple(("r%d" % k, "%d일선" % k) for k in MA):
            v = q[k]; d = v - q.hold; print("   %-6s 중앙 %+.0f%% 평균 %+.0f%% (위아래 1%% 누른 평균 %+.0f%%) 이익 %.0f%% 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%%s" % (x, v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), pc(v > 0), v.quantile(.1), v.quantile(.9), "" if k == "hold" else " | 보유보다 나음 %.0f%% (%.0f~%.0f) · 6개월에 %.0f번 팖" % ((pc(d > 0),) + boot((d > 0).values * 100., q.t.values) + (q["n%s" % k[1:]].median(),))))
    print("6개월 기준. 종목 %d개 · 6개월씩 · 사고팔 때마다 0.25%% 뺌 · ⚠ 상장폐지 종목 없음" % n); print("\n===== 1. 빨간 띠가 켜진 다음 주부터 6개월 ====="); mid = R.d.median(); tab("모두", R); tab("앞 절반", R[R.d < mid]); tab("뒤 절반", R[R.d >= mid]); tab("거래대금 하루 100만 달러 이상", R[R.dv >= DV])
    print("\n===== 2. 평소 (반년마다 아무 때나, 거래대금 100만 달러 이상) ====="); tab("모두", Z)
    for g in ("오르는 추세", "내리는 추세", "그 밖"): tab(g, Z[Z.g == g])
    print("\n===== 3. 비슷한 8종목이 같이 강할 때 (빨간 띠) ====="); q = R.dropna(subset=["mt"]); a, b = q[q.mt >= 10], q[q.mt < 10]
    for nm, u in (("같이 오름", a), ("혼자 오름", b), ("같이 오름 · 앞 절반", a[a.d < mid]), ("혼자 오름 · 앞 절반", b[b.d < mid]), ("같이 오름 · 뒤 절반", a[a.d >= mid]), ("혼자 오름 · 뒤 절반", b[b.d >= mid]), ("같이 오름 · 거래대금 100만↑", a[a.dv >= DV]), ("혼자 오름 · 거래대금 100만↑", b[b.dv >= DV])):
        if len(u) < 20: continue
        z = boot((u.p30 >= 30).values * 100., u.t.values); print("■ %s %d건 종목 %d | 30%% 빠지기 전 최고점 중앙 %+.0f%% · 30%%↑ %.0f%% (%.0f~%.0f) · 10%%도 못 감 %.0f%% | 13주 안 -20%%↓ %.0f%% | 6개월 뒤 높음 %.0f%% 중앙 %+.0f%% | 20일선 규칙 중앙 %+.0f%% 평균 %+.0f%% 이익 %.0f%%" % (nm, len(u), u.t.nunique(), u.p30.median(), pc(u.p30 >= 30), z[0], z[1], pc(u.p30 < 10), pc(u.dn13 <= -20), pc(u.hold > 0), u.hold.median(), u.r20.median(), u.r20.mean(), pc(u.r20 > 0)))
if __name__ == "__main__": main()
