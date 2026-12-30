# 빨간 띠가 켜진 뒤 고점에서 20% 빠진 값에 사서, 그 고점에 오면 팔고 산 값에서 10·20·30% 더 빠지면 접으면 이득인가. 산 뒤 최대 6개월(125거래일). 띠 정의·종목은 bt_updrop 그대로. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
ST = (10, 20, 30, None)
def buy(p, o, h, l, g=20):                                     # 고점은 전날까지의 최고(처음은 p). (며칠째, 산 값, 고점). 시가가 더 낮으면 시가에 삼
    top = p
    for i in range(len(h)):
        y = top * (1 - g / 100)
        if l[i] <= y + p * 1e-9: return i, min(o[i], y), top
        top = max(top, h[i])
    return None
def sell(o, h, l, c, T, S):                                    # 산 다음 날부터. 같은 날 둘 다 닿으면 접은 것으로 셈. (판 값, 1 고점/-1 접음/0 끝까지)
    for i in range(len(h)):
        if S and l[i] <= S: return min(o[i], S), -1
        if h[i] >= T: return max(o[i], T), 1
    return c[-1], 0
def one17(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        p = c[b-1]; v = dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / p - 1) * 100, gap2=(m[b-1] / o[b] - 1) * 100)
        z_ = buy(p, o[b:b+125], h[b:b+125], l[b:b+125])
        if z_ is None: continue
        i, y, T = z_; i += b; Z = i + 126
        if Z > N or bad[Z] - bad[max(0, b - 200)] > 0: continue
        A = (o[i+1:Z], h[i+1:Z], l[i+1:Z], c[i+1:Z]); v["wk"] = (i - b + 1) / 5; v["hold"] = (c[Z-1] / y * .9975 - 1) * 100; v["low"] = (A[2].min() / y - 1) * 100; v["hit"] = A[1].max() >= T
        for q_ in ST: x_, w_ = sell(*A, T, y * (1 - q_ / 100) if q_ else None); v["r%s" % q_] = (x_ / y * .9975 - 1) * 100; v["w%s" % q_] = w_
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100; tm = lambda v: v.clip(v.quantile(.01), v.quantile(.99)).mean()
    for t, x in fetch(names()):
        n += 1
        try: R += one17(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); a = R.k == 1; mid = R[a].d.median(); near = a & (R.gap > -25); print("고점에서 20%% 빠진 값에 삼 · 산 뒤 최대 6개월 · 비용 0.25%% 뺌. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("1번째 띠", R[a]), ("닮은 묶음", R[near]), ("1번째 앞 절반", R[a & (R.d < mid)]), ("1번째 뒤 절반", R[a & (R.d >= mid)]), ("1번째 거래대금 100만 달러↑", R[a & (R.dv >= DV)]), ("닮은 앞 절반", R[near & (R.d < mid)]), ("닮은 뒤 절반", R[near & (R.d >= mid)]), ("모든 띠", R)):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 종목 %d | 띠 뒤 중앙 %.1f주에 삼 | 6개월 안 고점 다시 넘음 %.1f%% | 산 값 -20%% 아래 겪음 %.1f%%" % (nm, len(q), q.t.nunique(), q.wk.median(), pc(q.hit), pc(q.low <= -20)))
        for s in ST: r, w = q["r%s" % s], q["w%s" % s]; print("   고점에 팔기, %s: 고점에 팖 %.1f%% 접음 %.1f%% 끝까지 %.1f%% | 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% (위아래 1%% 누른 %+.1f%%) | 이긴 평균 %+.1f%% 진 평균 %+.1f%%" % ("-%d%%에 접기" % s if s else "안 접음", pc(w == 1), pc(w == -1), pc(w == 0), pc(r > 0), r.median(), r.mean(), tm(r), r[r > 0].mean(), r[r <= 0].mean()))
        r = q.hold; print("   6개월 그냥 둠: 이익 %.1f%% 중앙 %+.1f%% 평균 %+.1f%% (누른 %+.1f%%)" % (pc(r > 0), r.median(), r.mean(), tm(r)))
if __name__ == "__main__": main()
