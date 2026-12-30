# 빨간 띠 다음 주에 사고, 산 값에서 정한 만큼 빠지면 같은 돈으로 더 사고(물타기), 평균 산 값보다 정한 만큼 오르면 전부 팔기. 20일선 안 봄, 최대 6개월. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
FE = .0025
WAY = (("물 안 탐", ()), ("80원에 한 번", (.2,)), ("45원에 한 번", (.55,)), ("80·70·50원에 세 번", (.2, .3, .5)))
TG = (0, .1, .2, .3)
def play(o, h, l, c, b, end, way, g):                          # 하루 안 순서를 모르니 그날 산 뒤에는 그날 안 팖(나쁜 쪽으로). (목표 도달, 판 값/평균, 쓴 돈 몫 수, 판 날, 준비한 돈 전체 기준 수익)
    p = o[b]; Q = 1 / p; K = 1; left = list(way); M = len(way) + 1
    for i in range(b, end + 1):
        T = K / Q * (1 + g) / (1 - FE); hit = i > b and o[i] >= T
        if hit: return 1, o[i] * Q / K * (1 - FE), K, i, (o[i] * Q * (1 - FE) - K) / M
        n = 0
        while left and l[i] <= p * (1 - left[0]): u = min(o[i], p * (1 - left.pop(0))); Q += 1 / u; K += 1; n = 1
        if not n and i > b and h[i] >= T: return 1, 1 + g, K, i, g * K / M
    return 0, c[end] * Q / K * (1 - FE), K, end, (c[end] * Q * (1 - FE) - K) / M
def one9(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        v = dict(t=t, d=w["d"][q], dv=dv[b-1], lo=(l[b:E+1].min() / o[b] - 1) * 100, hi=(h[b:E+1].max() / o[b] - 1) * 100, hi13=(h[b:b+63].max() / o[b] - 1) * 100)
        for a, (_, y) in enumerate(WAY):
            for k, g in enumerate(TG): s, u, m, i, e = play(o, h, l, c, b, E, y, g); v.update({"s%d%d" % (a, k): s, "u%d%d" % (a, k): u * 100, "m%d%d" % (a, k): m, "w%d%d" % (a, k): (i - b) / 5, "e%d%d" % (a, k): e * 100})
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one9(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개 · 최대 6개월 · 비용 0.25%% · 산 값 = 100원 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 하루 100만 달러 이상", R[R.dv >= DV])):
        if len(q) < 20: continue
        print("\n===== %s %d건 종목 %d | 6개월 안 130원↑ 찍음 %.0f%% (석 달 %.0f%%) · 80원↓ %.0f%% · 50원↓ %.0f%% · 45원↓ %.0f%% · 최저 중앙 %.0f원 =====" % (nm, len(q), q.t.nunique(), pc(q.hi >= 30), pc(q.hi13 >= 30), pc(q.lo <= -20), pc(q.lo <= -50), pc(q.lo <= -55), 100 + q.lo.median()))
        for a, (x, y) in enumerate(WAY):
            print("■ %s" % x)
            for k, g in enumerate(TG):
                K = "%d%d" % (a, k); s, u, m, e = q["s"+K], q["u"+K], q["m"+K], q["e"+K]; z = u[s == 0]
                print("   평균보다 +%d%%에 팔기: 성공 %.0f%% (중앙 %.1f주) · 실패한 것 100원당 중앙 %.0f원 나쁜 25%% %.0f원 | 쓴 돈 100원당 평균 %.1f원 중앙 %.1f원 | 준비한 돈 전체 평균 %+.1f%% (위아래 1%% 누른 %+.1f%%) 나쁜 10%% %+.0f%% | 물 탄 적 있음 %.0f%% · 물 탄 것만 성공 %.0f%% 평균 %.1f원" % (g * 100, pc(s == 1), q["w"+K][s == 1].median(), z.median(), z.quantile(.25), u.mean(), u.median(), e.mean(), e.clip(e.quantile(.01), e.quantile(.99)).mean(), e.quantile(.1), pc(m > 1), pc(s[m > 1] == 1) if (m > 1).any() else np.nan, u[m > 1].mean()))
if __name__ == "__main__": main()
