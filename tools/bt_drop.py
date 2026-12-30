# 빨간 띠(+150%)가 켜진 뒤 이번 상승 최고점에서 바닥까지 얼마나 빠졌나. 최고점 = 최고가에서 30% 빠지기 전 최고가. 바닥 = 그 최고점을 다시 넘기 전까지(최대 52주·104주) 가장 낮은 값. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
def fall(h, l, m, wk):                                         # h·l = 기준 주부터. (최고가, 최고 주, 바닥, 바닥까지 주, 다시 넘은 주 또는 None). 30% 하락이 없으면 None
    t, w = m, 0; i = 0
    while i < len(h):
        if l[i] <= t * .7: break
        if h[i] > t: t, w = h[i], i
        i += 1
    else: return None
    lo, lw = l[i], i
    for k in range(i, min(len(h), w + wk + 1)):
        if k > i and h[k] > t: return t, w, lo, lw - w, k - w
        if l[k] < lo: lo, lw = l[k], k
    return t, w, lo, lw - w, None
def one2(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l = w["ao"], w["ah"], w["al"]; H = humps(r, h)
    if not H: return R
    O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; a = C * f; N = len(C); dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; e = w["e"]; j = np.r_[1, a[1:] / a[:-1]]; j2 = np.r_[1, (O * f)[1:] / a[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in H:
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q or q[0] + 53 > n: continue
        q = q[0]; s = q + 1; E = min(n, s + 156)
        if dv[e[q]] >= DV and bad[e[E-1] + 1] - bad[max(0, e[q] - 200)] == 0:
            v = fall(h[s:E], l[s:E], o[s], 52); u = fall(h[s:E], l[s:E], o[s], 104); R.append(dict(t=t, d=w["d"][q], no=v is None) if v is None else dict(t=t, d=w["d"][q], no=False, up=(v[0] / o[s] - 1) * 100, dr=(v[2] / v[0] - 1) * 100, vs=(v[2] / o[s] - 1) * 100, lw=v[3], rec=v[4] is not None, rw=v[4], full=s + v[1] + 52 < n, dr2=(u[2] / u[0] - 1) * 100, rec2=u[4] is not None, full2=s + v[1] + 104 < n))
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; k = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        k += 1
        try: R += one2(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); print("종목 %d개 · 빨간 띠 %d건 · 30%% 하락이 3년 안에 한 번도 없음 %d건 · ⚠ 상장폐지 종목 없음" % (k, len(R), R.no.sum())); R = R[(~R.no) & (R.full == True)]; mid = R.d.median(); Q = lambda v: " ".join("%d%%째 %+.0f%%" % (a * 100, v.quantile(a)) for a in (.1, .25, .5, .75, .9))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("1년 안에 최고점을 다시 넘은 경우", R[R.rec == True]), ("1년 안에 못 넘은 경우", R[R.rec != True]), ("최고점이 기준보다 30%↑ 높았던 경우", R[R.up >= 30])):
        if len(q) < 5: continue
        d = q.dr; print("\n■ %s %d건 종목 %d\n   최고점에서 바닥까지(1년 안) %s | -30~-40%% %.0f%% · -40~-50%% %.0f%% · -50~-60%% %.0f%% · -60~-70%% %.0f%% · -70%%↓ %.0f%%\n   바닥까지 중앙 %.0f주 (25%%째 %.0f · 75%%째 %.0f) | 바닥이 띠 다음 주 시가보다 중앙 %+.0f%% (%s) · 그 시가 아래로 내려감 %.0f%% | 1년 안에 최고점 다시 넘음 %.0f%% (넘기까지 중앙 %.0f주)" % (nm, len(q), q.t.nunique(), Q(d), pc(d > -40), pc((d <= -40) & (d > -50)), pc((d <= -50) & (d > -60)), pc((d <= -60) & (d > -70)), pc(d <= -70), q.lw.median(), q.lw.quantile(.25), q.lw.quantile(.75), q.vs.median(), Q(q.vs), pc(q.vs < 0), pc(q.rec), q.rw.astype(float).median()))
    q = R[R.full2 == True]; print("\n■ 2년까지 보면 %d건: 바닥까지 %s · 2년 안에 최고점 다시 넘음 %.0f%%" % (len(q), Q(q.dr2), pc(q.rec2)))
if __name__ == "__main__": main()
