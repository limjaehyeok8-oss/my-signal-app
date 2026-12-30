# 빨간 띠가 켜진 뒤 20일선 위에 있는 동안만 나눠 사고, 종가로 20일선을 이탈하면 다음 날 시가에 전부 팔기. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
WAY = (("한 번에 (띠 켜진 다음 주)", (0,)), ("나눠: 바로·-10%·-20%", (0, .1, .2)), ("나눠: -10·-20·-30%", (.1, .2, .3)), ("한 번에: -10%에서", (.1,)), ("한 번에: -20%에서", (.2,)))
def play(o, h, l, c, m, b, end, way, stop=True, fee=.0025):    # 전날 종가가 20일선 위일 때만, 최고가(전날까지)에서 정해 둔 폭만큼 내려오면 그 값에 삼. stop=이탈하면 다음 날 시가에 전부 팔고 끝. (판 날, 산 값들, 판 값)
    T = o[b]; B = []; left = list(way)
    if left and left[0] == 0: B.append(o[b]); left.pop(0)
    for i in range(b, end):
        if c[i-1] > m[i-1] or not stop:
            while left and l[i] <= T * (1 - left[0]): B.append(min(o[i], T * (1 - left.pop(0))))
        if stop and c[i] < m[i]: return i + 1, B, o[i+1] * (1 - fee)
        T = max(T, h[i])
    return end, B, c[end] * (1 - fee)
def one6(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1
        if b + 254 > N or bad[b+253] - bad[max(0, b - 200)] > 0: continue
        v = dict(t=t, d=w["d"][q], dv=dv[b-1], gap=(o[b] / m[b-1] - 1) * 100)
        for k, (_, y) in enumerate(WAY):
            for s in (1, 0):
                i, B, p = play(o, h, l, c, m, b, b + 125, y, bool(s)); v["n%d%d" % (k, s)] = len(B); v["a%d%d" % (k, s)] = sum(p / u - 1 for u in B) / len(y) * 100; v["i%d%d" % (k, s)] = (sum(p / u for u in B) / len(B) - 1) * 100 if B else np.nan; v["w%d%d" % (k, s)] = (i - b) / 5
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one6(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); g = lambda v: "중앙 %+.1f%% 평균 %+.1f%% (위아래 1%% 누른 평균 %+.1f%%) 이익 %.0f%% 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%" % (v.median(), v.mean(), v.clip(v.quantile(.01), v.quantile(.99)).mean(), pc(v > 0), v.quantile(.1), v.quantile(.9)); print("6개월 기준. 종목 %d개 · 빨간 띠 %d건 · 띠 켜진 다음 주 시가는 20일선보다 중앙 %+.0f%% · 사고파는 비용 0.25%% · ⚠ 상장폐지 종목 없음" % (n, len(R), R.gap.median()))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 하루 100만 달러 이상", R[R.dv >= DV])):
        if len(q) < 20: continue
        print("\n===== %s %d건 =====" % (nm, len(q)))
        for k, (x, y) in enumerate(WAY):
            for s, sx in ((1, "20일선 위에서만 사고 이탈하면 팖"), (0, "20일선 안 보고 6개월 보유")):
                a = q["i%d%d" % (k, s)].dropna(); print("  %s · %s\n     산 적 있음 %.0f%% · 다 삼 %.0f%% · 파는 때 중앙 %.1f주 | 산 돈 기준 %s | 준비한 돈 전체 기준 중앙 %+.1f%% 평균 %+.1f%% 나쁜 10%% %+.0f%%" % (x, sx, pc(q["n%d%d" % (k, s)] > 0), pc(q["n%d%d" % (k, s)] == len(y)), q["w%d%d" % (k, s)].median(), g(a), q["a%d%d" % (k, s)].median(), q["a%d%d" % (k, s)].mean(), q["a%d%d" % (k, s)].quantile(.1)))
if __name__ == "__main__": main()
