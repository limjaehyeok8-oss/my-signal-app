# 빨간 띠(주봉 종가가 40주선 +150% 이상)가 반복될수록 더 잘 무너지나. 한 번의 상승(주봉 종가가 40주선 아래로 내려가면 끝) 안에서 1·2·3·4번째로 나눔. 최대 6개월. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_redband import bands
def number(G):                                                 # [(시작, 끝, 번호)] 번호는 그 띠가 켜진 주까지의 값만 씀
    L = []; k = 0; e = None
    for a, b in bands(G): k = k + 1 if e is not None and (G[e:a+1] >= 0).all() else 1; L.append((a, b, k)); e = b
    return L
def one10(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; f = (x["Adj Close"] / x["Close"]).values; O, H, L, C = [x[k].values * f for k in ("Open", "High", "Low", "Close")]
    j = np.r_[1, C[1:] / C[:-1]]; j2 = np.r_[1, O[1:] / C[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (H > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]; E = w["e"]; first = None
    for a, b, k in number(G):
        if k == 1: first = o[a+1] if a + 1 < n else None
        s = a + 1; z = b + 1                                   # z = 띠가 꺼진 주
        if z + 27 > n or s + 26 > n or bad[E[min(n - 1, z + 26)] + 1] - bad[max(0, E[a] - 200)] > 0: continue
        p = o[s]; top = h[a:z+1].max(); q = o[z+1]; hh, ll = h[z+1:z+27], l[z+1:z+27]; v = dict(t=t, d=w["d"][a], k=k, dv=dv[E[a]], g=G[a] * 100, up=(p / first - 1) * 100 if first else np.nan, u13=(h[s:s+13].max() / p - 1) * 100, u26=(h[s:s+26].max() / p - 1) * 100, d13=(l[s:s+13].min() / p - 1) * 100, d26=(l[s:s+26].min() / p - 1) * 100, r13=(c[s+12] / p - 1) * 100, r26=(c[s+25] / p - 1) * 100, again=hh.max() > top, low=(min(l[z], ll.min()) / top - 1) * 100, q26=(c[z+26] / q - 1) * 100, nxt=False)
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one10(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개 · 최대 6개월 · 산 값 = 띠가 켜진 다음 주 시가 · ⚠ 상장폐지 종목 없음" % n)
    def boot(d, tk, B=1000):
        g = np.random.default_rng(1); u, k = np.unique(tk, return_inverse=True); S = np.bincount(k, d); K = np.bincount(k); I = g.integers(0, len(u), (B, len(u))); v = S[I].sum(1) / K[I].sum(1); return np.percentile(v, 2.5), np.percentile(v, 97.5)
    def ln(nm, q):
        if len(q) < 20: print("  %s %d건 표본 부족" % (nm, len(q))); return
        a = boot(q.again.values * 100., q.t.values); b = boot((q.d26 <= -50).values * 100., q.t.values); c = boot((q.u26 >= 30).values * 100., q.t.values)
        print("  %s %d건 종목 %d | 켜진 다음 주에 사서: +30%%↑ 석 달 %.0f%% 6개월 %.0f%% (%.0f~%.0f) · -20%%↓ 석 달 %.0f%% · -50%%↓ 6개월 %.0f%% (%.0f~%.0f) · 석 달 뒤 중앙 %+.0f%% · 6개월 뒤 중앙 %+.0f%% 평균 %+.0f%% 높음 %.0f%% | 꺼진 뒤 6개월: 띠 고점 다시 넘음 %.0f%% (%.0f~%.0f) · 고점에서 최저 중앙 %.0f%% | 1번째 띠보다 산 값 중앙 %+.0f%%" % (nm, len(q), q.t.nunique(), pc(q.u13 >= 30), pc(q.u26 >= 30), c[0], c[1], pc(q.d13 <= -20), pc(q.d26 <= -50), b[0], b[1], q.r13.median(), q.r26.median(), q.r26.mean(), pc(q.r26 > 0), pc(q.again), a[0], a[1], q.low.median(), q.up.median()))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 하루 100만 달러 이상", R[R.dv >= DV])):
        print("\n===== %s =====" % nm)
        for k in (1, 2, 3, 4): ln("%d번째" % k, q[q.k == k])
        ln("5번째 이상", q[q.k >= 5]); ln("4번째 이상", q[q.k >= 4])
    print("\n===== 새 고점에서 켜진 띠만: 1번째 띠 때보다 비싸게 산 것 =====")
    for lo, hi in ((0, 50), (50, 150), (150, 1e9)): ln("1번째보다 +%d%%~" % lo, R[(R.k > 1) & (R.up >= lo) & (R.up < hi)])
if __name__ == "__main__": main()
