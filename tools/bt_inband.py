# 빨간 띠가 켜진 그 주 종가에서, 띠가 켜져 있는 동안(꺼진 주까지) 최고 몇 %까지 오르나. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
def one14(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; h, l, c = w["ah"], w["al"], w["ac"]; O, H, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; j = np.r_[1, C[1:] / C[:-1]]; j2 = np.r_[1, O[1:] / C[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (H > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]; E = w["e"]
    for a, b, k in number(G):
        if b + 2 > n - 1 or bad[E[b+1] + 1] - bad[max(0, E[a] - 200)] > 0: continue     # 아직 안 끝난 띠, 자료가 튄 것 뺌
        hh = h[a+1:b+2]; i = int(np.argmax(hh)); top = max(hh[i], c[a]); R.append(dict(t=t, d=w["d"][a], k=k, dv=dv[E[a]], wk=b - a + 1, up=(hh.max() / c[a] - 1) * 100, dn=(l[a+1:b+2].min() / c[a] - 1) * 100, off=(c[b+1] / c[a] - 1) * 100, fall=(c[b+1] / top - 1) * 100, pw=i + 1))
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one14(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개 · 기준 = 띠가 켜진 그 주 종가 · 띠 안 = 다음 주부터 꺼진 주까지 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("1번째 띠", R[R.k == 1]), ("거래대금 100만 달러↑", R[R.dv >= DV]), ("1주짜리", R[R.wk == 1]), ("2~3주", R[R.wk.between(2, 3)]), ("4~8주", R[R.wk.between(4, 8)]), ("9주↑", R[R.wk >= 9])):
        if len(q) < 20: continue
        print("■ %s %d번 종목 %d | 띠 안 최고: %s | %s | 최고까지 중앙 %.0f주 · 이어진 기간 중앙 %.0f주 | 띠 안 -20%%↓ %.0f%% | 꺼진 주 종가: 켜진 주보다 중앙 %+.0f%% · 띠 안 최고보다 중앙 %.0f%% (20%%↓ %.0f%%)" % (nm, len(q), q.t.nunique(), " ".join("%d%%째 %+.0f%%" % (a * 100, q.up.quantile(a)) for a in (.1, .25, .5, .75, .9)), " ".join("+%d%%↑ %.0f%%" % (g, pc(q.up >= g)) for g in (10, 20, 30, 40, 50, 100)), q.pw.median(), q.wk.median(), pc(q.dn <= -20), q.off.median(), q.fall.median(), pc(q.fall <= -20)))
if __name__ == "__main__": main()
