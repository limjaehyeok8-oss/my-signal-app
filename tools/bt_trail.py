# 많이 오른 뒤 도로 뱉는 걸 막는 방법 비교 (빨간 띠 다음 주에 산 것, 최대 6개월). 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
FE = .0025; NW = ("20일선 깨지면 전부 팖", "+30%에 전부 팖 (먼저 깨지면 팖)", "+30%에 반, 나머지 20일선", "+30%에 반, 나머지 최고가 -20%", "+30%에 반, +60%에 반 (깨지면 팖)", "최고가에서 -20% 되면 팖", "최고가에서 -30% 되면 팖", "6개월 그냥 둠")
def ma(o, c, m, s, end):                                       # s일 종가부터 봄, 깨지면 다음 날 시가
    for i in range(s, end):
        if c[i] < m[i]: return o[i+1], i + 1
    return c[end], end
def tr(o, h, l, c, s, end, T, x):                              # 전날까지 최고가 T에서 x 내려온 값에 팖 (그날 고가는 나중일 수 있어 다음 날부터 반영)
    for i in range(s, end + 1):
        if l[i] <= T * (1 - x): return min(o[i], T * (1 - x)), i
        T = max(T, h[i])
    return c[end], end
def hit(o, h, c, m, b, end, g, stop=True):                     # (판 값, 날, 목표에 닿았나)
    p = o[b] * (1 + g)
    for i in range(b, end + 1):
        if h[i] >= p: return max(o[i], p), i, True
        if stop and i < end and c[i] < m[i]: return o[i+1], i + 1, False
    return c[end], end, False
def ways(o, h, l, c, m, b, E):
    a = ma(o, c, m, b, E)[0]; p, i, k = hit(o, h, c, m, b, E, .3); T = h[b:i+1].max(); X = [a, p]
    if k: r1 = ma(o, c, m, i, E)[0]; r2 = tr(o, h, l, c, i + 1, E, T, .2)[0] if i < E else c[E]; p2 = hit(o, h, c, m, b, E, .6)[0]; X += [(p + r1) / 2, (p + r2) / 2, (p + p2) / 2]
    else: X += [p] * 3
    return X + [tr(o, h, l, c, b, E, o[b], .2)[0], tr(o, h, l, c, b, E, o[b], .3)[0], c[E]], k
def one12(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        X, k = ways(o, h, l, c, m, b, E); R.append(dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / o[b] - 1) * 100, hit=k, mx=(h[b:E+1].max() / o[b] - 1) * 100, **{"s%d" % i: u * (1 - FE) / o[b] * 100 for i, u in enumerate(X)}))
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one12(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("6개월 기준. 종목 %d개 · 산 값 = 100원 · 비용 0.25%% · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 100만 달러↑", R[R.dv >= DV]), ("1번째 + 20일선 25% 안쪽 (넷스코프와 닮음)", R[near]), ("20일선 25% 안쪽", R[R.gap > -25]), ("많이 오른 것: 6개월 안 +50% 넘게 찍음", R[R.mx >= 50]), ("많이 오른 것: 두 배 넘게 찍음", R[R.mx >= 100])):
        if len(q) < 20: continue
        print("\n■ %s %d건 종목 %d · 6개월 안 최고 중앙 %.0f원" % (nm, len(q), q.t.nunique(), 100 + q.mx.median()))
        for i, x in enumerate(NW): v = q["s%d" % i]; print("   %s: 중앙 %.0f원 평균 %.1f원 (위아래 1%% 누른 %.1f) 이익 %.0f%% 나쁜 10%% %.0f원 좋은 10%% %.0f원" % (x, v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), pc(v > 100), v.quantile(.1), v.quantile(.9)))
if __name__ == "__main__": main()
