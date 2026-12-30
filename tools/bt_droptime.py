# 빨간 띠(+150%)가 켜진 뒤 몇 주 만에 크게 빠지나(최고가에서 -20%·-30%) + 띠가 이어진 기간과의 관계. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
def times(h, l, m, cut):                                       # 기준 값 m에서 시작한 최고가 대비 cut 하락을 처음 겪은 주(0부터), 그때까지 최고가의 주(-1 = 더 못 오름), 최고가. 없으면 None
    t, w = m, -1
    for i in range(len(h)):
        if l[i] <= t * (1 - cut): return i, w, t
        if h[i] > t: t, w = h[i], i
    return None
def one3(t, x):
    w = weekly(x); n = len(w["c"]); R = []; K = []
    if n < 100: return R, K
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; H = humps(r, h)
    if not H: return R, K
    O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; a = C * f; N = len(C); dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; e = w["e"]; j = np.r_[1, a[1:] / a[:-1]]; j2 = np.r_[1, (O * f)[1:] / a[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in H:
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q or q[0] + 105 > n: continue
        q = q[0]; s = q + 1; E = s + 104
        if not (dv[e[q]] >= DV and bad[e[E-1] + 1] - bad[max(0, e[q] - 200)] == 0): continue
        b = q
        while b < n and G[b] >= 1.5: b += 1                    # b = 띠가 처음 꺼진 주
        A = times(h[s:E], l[s:E], o[s], .2); B = times(h[s:E], l[s:E], o[s], .3); v = dict(t=t, d=w["d"][q], bl=b - q, a=A[0] + 1 if A else np.nan, b=B[0] + 1 if B else np.nan, pk=(B[1] + 1) if B else np.nan)      # 주 수는 띠가 켜진 주를 0으로
        if b + 1 < n: tp = max(o[s], h[s:b+1].max() if b >= s else 0); v.update(off=(c[b] / tp - 1) * 100, offb=(c[b] / o[s] - 1) * 100, aft=(l[b+1:b+14].min() / o[b+1] - 1) * 100, mor=h[b+1:b+53].max() > tp)
        R.append(v)
        for k in range(1, b - q + 1):                          # k주째 켜져 있음을 본 다음 주 시가부터
            i = q + k
            if i + 14 > n: break
            K.append(dict(t=t, k=k, dn4=l[i:i+4].min() / o[i] - 1, dn13=l[i:i+13].min() / o[i] - 1, up13=h[i:i+13].max() / o[i] - 1, r13=c[i+12] / o[i] - 1, f4=(times(h[i:i+4], l[i:i+4], o[i], .3) is not None), f13=(times(h[i:i+13], l[i:i+13], o[i], .3) is not None)))
    return R, K
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; K = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: a, b = one3(t, x); R += a; K += b
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); K = pd.DataFrame(K); mid = R.d.median(); print("종목 %d개 · 빨간 띠 %d건 (2년 뒤까지 있는 것) · 주 수는 띠가 켜진 주가 0 · ⚠ 상장폐지 종목 없음" % (n, len(R)))
    q3 = lambda v: "중앙 %.0f주 (25%%째 %.0f · 75%%째 %.0f)" % (v.median(), v.quantile(.25), v.quantile(.75))
    def ln(nm, q):
        if len(q) < 10: print("■ %s %d건 표본 부족" % (nm, len(q))); return
        cum = lambda v: " · ".join("%d주 안 %.0f%%" % (k, pc(v <= k)) for k in (1, 2, 4, 8, 13, 26, 52)); print("■ %s %d건 종목 %d | 최고점까지 %s\n   -20%% 처음: %s | %s\n   -30%% 처음: %s | %s\n   -30%%가 띠 꺼지기 전 %.0f%% · 꺼진 주 %.0f%% · 뒤 4주 안 %.0f%% · 더 뒤 %.0f%% | 띠 꺼진 주 종가: 최고점보다 중앙 %+.0f%% · 기준 값보다 %+.0f%% | 꺼진 다음 주부터 13주 안 최저 중앙 %+.0f%% · 1년 안 최고점 다시 넘음 %.0f%%" % (nm, len(q), q.t.nunique(), q3(q.pk), q3(q.a), cum(q.a), q3(q.b), cum(q.b), pc(q.b < q.bl), pc(q.b == q.bl), pc((q.b > q.bl) & (q.b <= q.bl + 4)), pc((q.b > q.bl + 4) | q.b.isna()), q.off.median(), q.offb.median(), q.aft.median(), pc(q.mor.dropna())))
    ln("모두", R); ln("앞 절반", R[R.d < mid]); ln("뒤 절반", R[R.d >= mid])
    for a, b, nm in ((1, 1, "띠 1주"), (2, 3, "띠 2~3주"), (4, 8, "띠 4~8주"), (9, 999, "띠 9주 이상")): ln(nm, R[(R.bl >= a) & (R.bl <= b)])
    print("\n===== 지금 k주째 켜져 있을 때 (다음 주 시가부터) =====")
    for a, b in ((1, 1), (2, 2), (3, 3), (4, 5), (6, 8), (9, 12), (13, 999)):
        q = K[(K.k >= a) & (K.k <= b)]
        if len(q) >= 20: print("  %d~%d주째 %d건 종목 %d | 최고가에서 -30%% 겪음: 4주 안 %.0f%% · 13주 안 %.0f%% | 그 값보다 -20%%↓ 4주 안 %.0f%% · 13주 안 %.0f%% | 13주 안 +30%%↑ %.0f%% | 13주 뒤 더 높음 %.0f%% 중앙 %+.0f%%" % (a, b, len(q), q.t.nunique(), pc(q.f4), pc(q.f13), pc(q.dn4 <= -.2), pc(q.dn13 <= -.2), pc(q.up13 >= .3), pc(q.r13 > 0), q.r13.median() * 100))
if __name__ == "__main__": main()
