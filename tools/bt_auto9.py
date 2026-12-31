# 새 매매 방식 후보 6차: 빨간 띠(주봉 종가 40주선 +150%↑, 주봉 RSI14 73↑, 반년 만에 처음)가 켜진 주 종가에 들고 있을 때 나눠 파는 방법 비교, 최대 6개월. 값 = 그 주 종가를 100으로 봤을 때 손에 쥔 돈. 판단 종가·체결 다음 날 시가, 목표가는 장중 지정가. 파는 비용 0.125%. 구글 호출 없음. 앱 변경 없음
from bt_auto1 import *
def plan(p, o, h, l, c, m, tg, trail=None, ma=False, be=False, mx=126, left_trail=None):   # tg [(목표 %, 몫)], 남은 몫은 trail(종가 고점 대비 %) 또는 20일선 이탈 또는 기간 끝에 정리. be 첫 목표 뒤 본전 밑 종가면 정리
    n = min(mx, len(c) - 1); left = 1.; got = 0.; top = p; tg = list(tg); hit = False
    for i in range(n):
        while tg and h[i] >= p * (1 + tg[0][0]): s = min(left, tg[0][1]); got += s * max(o[i], p * (1 + tg[0][0])); left -= s; tg.pop(0); hit = True
        if left <= 1e-9: break
        top = max(top, c[i]); tr = left_trail if hit and left_trail else trail
        if (tr and c[i] <= top * (1 - tr)) or (ma and c[i] < m[i]) or (be and hit and c[i] < p): got += left * o[i+1]; left = 0; break
    if left > 1e-9: got += left * c[n-1]
    return got / p * (1 - .00125) - 1
P = {"그날 다 팔기": None, "6달 그냥 들기": ([],), "+10%에 다 팔기, 고점 -20%면 정리": ([(.1, 1)], .2), "+20%에 다 팔기, 고점 -20%면 정리": ([(.2, 1)], .2), "+30%에 다 팔기, 고점 -20%면 정리": ([(.3, 1)], .2), "고점 -10%면 정리": ([], .1), "고점 -15%면 정리": ([], .15), "고점 -20%면 정리": ([], .2), "고점 -30%면 정리": ([], .3), "20일선 이탈에 정리": ([], None, True),
 "+10%에 반, 나머지 고점 -20%": ([(.1, .5)], .2), "+20%에 반, 나머지 고점 -20%": ([(.2, .5)], .2), "+20%에 반, 나머지 고점 -30%": ([(.2, .5)], .3), "+10·20·50%에 1/3씩, 고점 -20%": ([(.1, 1/3), (.2, 1/3), (.5, 1)], .2), "+20·50·100%에 1/3씩, 고점 -20%": ([(.2, 1/3), (.5, 1/3), (1, 1)], .2), "+10%에 반, 그 뒤 본전 밑이면 정리·고점 -20%": ([(.1, .5)], .2, False, True), "+20%에 반, 나머지 20일선": ([(.2, .5)], None, True)}
def ev(t, x):
    w = weekly(x); f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [x[k].values * f for k in ("Open", "High", "Low", "Close")]; m = pd.Series(c).rolling(20).mean().values; r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; q = np.nan_to_num((r >= 73) & (G >= 1.5)).astype(bool); q = first(q, 26); dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6) | (j2 > 6) | (j2 < 1 / 6))]; R = []
    for i in np.flatnonzero(q):
        b = w["e"][i] + 1; p = c[b-1]
        if b + 127 >= len(c) or not dv[b-1] >= 1e6 or bad[b+127] - bad[max(0, b-200)] > 0: continue
        z = slice(b, b + 127); R.append(dict(t=t, d=x.index[b-1], near=p / m[b-1] - 1 <= .25, **{k: (-.00125 if a is None else plan(p, o[z], h[z], l[z], c[z], m[z], *a)) for k, a in P.items()}))
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0
    for t, x in fetch(names()):
        n += 1
        try: R += ev(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80])) if n < 50 else None
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개 · 하루 거래대금 100만 달러↑ · ⚠ 상장폐지 종목 없음(실제보다 좋게 나옴) · 가운데 날짜 %s" % (n, str(mid)[:10]))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("2021~", R[R.d >= "2021-01-01"]), ("20일선 25% 안쪽", R[R.near])):
        print("■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for k in P: v = q[k] * 100; s = v.clip(v.quantile(.01), v.quantile(.99)); print("   %-34s 이익 %.0f%% | 중앙 %+.1f%% | 평균 %+.1f%% (±%.1f) | 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%" % (k, (v > 0).mean() * 100, v.median(), s.mean(), 2 * s.groupby(q.d.dt.to_period("Q")).mean().std() / q.d.dt.to_period("Q").nunique() ** .5, v.quantile(.1), v.quantile(.9)))
if __name__ == "__main__": main()
