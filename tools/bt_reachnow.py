# 빨간 띠가 켜진 그 주 종가(이번 가격)에서, 석 달·6개월 안에 한 번이라도 몇 % 위(아래)를 찍나. bt_reach와 같고 기준 값만 다음 주 시가 → 그 주 종가. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
UP = (10, 20, 30, 40, 50, 70, 100, 200); DN = (10, 20, 30, 40, 50)
def one11(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        p = c[b-1]; R.append(dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / p - 1) * 100, u13=(h[b:b+63].max() / p - 1) * 100, u26=(h[b:E+1].max() / p - 1) * 100, d13=(l[b:b+63].min() / p - 1) * 100, d26=(l[b:E+1].min() / p - 1) * 100, r26=(c[E] / p - 1) * 100))
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one11(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("띠가 켜진 그 주 종가에서 잼 · 6개월 기준. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 100만 달러↑", R[R.dv >= DV]), ("1번째 띠", R[R.k == 1]), ("2번째", R[R.k == 2]), ("3번째", R[R.k == 3]), ("4번째 이상", R[R.k >= 4]), ("20일선까지 25% 안쪽", R[R.gap > -25]), ("20일선까지 25~40%", R[(R.gap <= -25) & (R.gap > -40)]), ("20일선까지 40% 넘게", R[R.gap <= -40]), ("1번째 + 20일선 25% 안쪽", R[(R.k == 1) & (R.gap > -25)])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 종목 %d | 6개월 뒤 높음 %.0f%% 중앙 %+.0f%% 평균 %+.0f%%" % (nm, len(q), q.t.nunique(), pc(q.r26 > 0), q.r26.median(), q.r26.mean()))
        for a, s in (("u13", "석 달"), ("u26", "6개월")): print("   %s 안 찍음: " % s + " ".join("+%d%% %.0f%%" % (g, pc(q[a] >= g)) for g in UP))
        for a, s in (("d13", "석 달"), ("d26", "6개월")): print("   %s 안 빠짐: " % s + " ".join("-%d%% %.0f%%" % (g, pc(q[a] <= -g)) for g in DN))
if __name__ == "__main__": main()
