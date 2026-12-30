# 새 매매 방식 후보 찾기 1: 미국 상장 보통주 전체, 신호 다음 날 시가에 사서 규칙대로 팔기(최대 6개월). 미리 정한 합격선 = 2015년 전·후 둘 다 S&P500과 '아무 날' 보다 나음. 왕복 0.25% 뺌. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
COST = .0025; CUT = pd.Timestamp("2015-01-01")
def rsi(c, n):
    d = np.diff(c, prepend=c[0]); u = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean().values; v = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean().values
    return 100 * u / np.maximum(u + v, 1e-12)
def sim(o, c, sig, ex, mx, stop=None, trail=None, tgt=None):   # sig 날 종가 확인 -> 다음 날 시가 매수. 파는 판단은 종가, 체결은 다음 날 시가. [(산 날, 판 날)]
    R = []; last = -1; N = len(c)
    for i in np.flatnonzero(sig):
        if i < last or i + 2 >= N: continue
        b = i + 1; p = o[b]; top = c[b]; e = None
        for j in range(b, min(b + mx, N - 1)):
            top = max(top, c[j])
            if ex[j] or (stop and c[j] <= p * (1 - stop)) or (trail and c[j] <= top * (1 - trail)) or (tgt and c[j] >= p * (1 + tgt)) or j == b + mx - 1: e = j + 1; break
        if e is None: continue                                 # 아직 안 끝난 거래는 뺌
        R.append((b, e)); last = e
    return R
def first(q, n): s = pd.Series(q.astype(float)); return q & (s.shift(1).rolling(n, min_periods=1).max().fillna(0).values == 0)
def signals(x):
    f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [x[k].values * f for k in ("Open", "High", "Low", "Close")]; v = x.Volume.values.astype(float); C = pd.Series(c); N = len(c)
    ma = lambda n: C.rolling(n).mean().values; m5, m20, m50, m200 = ma(5), ma(20), ma(50), ma(200); hh = pd.Series(h).rolling(252).max().values; ph = pd.Series(h).shift(1); r2 = rsi(c, 2); av = pd.Series(v).shift(1).rolling(50).mean().values
    dv = pd.Series(x.Close.values * v).rolling(60).median().values; liq = (dv >= 5e6) & (x.Close.values >= 5); up = (c > m200) & (m200 > pd.Series(m200).shift(20).values); pc = C.shift(1).values; no = np.zeros(N, bool)
    r3 = c / C.shift(3).values - 1; r126 = c / C.shift(126).values - 1; rg = (pd.Series(h).rolling(20).max() / pd.Series(l).rolling(20).min() - 1); tight = (rg <= rg.rolling(120).min() * 1.05).shift(1).fillna(False).values.astype(bool)
    new = c > ph.rolling(252).max().values; gap = (o >= pc * 1.08) & (v >= 3 * av) & (c >= o); t50 = (l <= m50) & (c > m50) & (c > pc) & up & (r126 >= .3); g200 = c / m200 - 1
    band = pd.Series(g200 >= 1.5).rolling(126, min_periods=1).max().values > 0; mx = pd.Series(h).shift(1).rolling(126, min_periods=20).max().values; deep = pd.Series(l).rolling(60, min_periods=5).min().values <= mx * .8; reb = band & (c > mx) & deep
    S = {"아무 날 (200일선 위) 5일": (no | (np.arange(N) % 21 == 0) & up, no, 5, {}), "아무 날 (200일선 위) 20일": ((np.arange(N) % 21 == 0) & up, no, 20, {}), "아무 날 (200일선 위) 60일": ((np.arange(N) % 21 == 0) & up, no, 60, {}),
     "급락 되돌림: 상승추세 + RSI2<5 → 5일선 위에서 팔기": (up & (r2 < 5), c > m5, 10, {}), "사흘 -15% 급락(상승추세) → 5일선 위": (up & (r3 <= -.15), c > m5, 10, {}), "사흘 -15% 급락(하락추세) → 5일선 위": (~up & (m200 > 0) & (r3 <= -.15), c > m5, 10, {}),
     "52주 신고가(석 달 만) → 50일선 이탈": (first(new, 60), c < m50, 126, {}), "52주 신고가(석 달 만) → 고점 -20%": (first(new, 60), no, 126, dict(trail=.2)), "신고가 + 거래량 2배 → 고점 -20%": (first(new, 60) & (v >= 2 * av), no, 126, dict(trail=.2)),
     "갭 +8%·거래량 3배 → 60일": (gap, no, 60, {}), "갭 +8%·거래량 3배(상승추세) → 고점 -15%": (gap & up, no, 126, dict(trail=.15)), "갭 +8%·거래량 3배 → 20일": (gap, no, 20, {}),
     "조여졌다 20일 고점 돌파 → 20일선 이탈": (tight & up & (c > ph.rolling(20).max().values) & (c >= hh * .85), c < m20, 126, {}), "조여졌다 20일 고점 돌파 → 고점 -15%": (tight & up & (c > ph.rolling(20).max().values) & (c >= hh * .85), no, 126, dict(trail=.15)),
     "반년 +30% 종목 50일선 첫 눌림 → +20% / -10%": (first(t50, 40), no, 60, dict(stop=.1, tgt=.2)), "반년 +30% 종목 50일선 첫 눌림 → 고점 -15%": (first(t50, 40), no, 126, dict(trail=.15)),
     "빨간 띠 뒤 20% 조정, 고점 재돌파 → 고점 -20%": (first(reb, 20), no, 126, dict(trail=.2)), "빨간 띠 뒤 고점 재돌파 → +20% / -10%": (first(reb, 20), no, 60, dict(stop=.1, tgt=.2))}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6) | (j2 > 6) | (j2 < 1 / 6))]
    return o, c, liq & (m200 > 0), S, bad
def trades(t, x, spy, sg=signals):
    o, c, liq, S, bad = sg(x); so = spy.reindex(x.index).ffill().values; ix = x.index; R = []
    for nm, (q, ex, mx, kw) in S.items():
        for b, e in sim(o, c, np.nan_to_num(q).astype(bool) & liq, ex, mx, **kw):
            if bad[e+1] - bad[max(0, b - 200)] > 0 or not so[b] > 0: continue
            r = o[e] / o[b] - 1 - COST; R.append((nm, t, ix[b], r, r - (so[e] / so[b] - 1), e - b))
    return R
def show(R):
    R = pd.DataFrame(R, columns=["s", "t", "d", "r", "x", "h"])
    print("%-44s | %s" % ("방식", "전체 / 2015년 전 / 2015년부터: 건수 · 이긴 비율 · 중앙 · 평균(위아래 1% 누름) · S&P500보다 평균 · 월별 t값 · 나쁜 10% · 보유일"))
    for nm, q in R.groupby("s", sort=False):
        print("■ " + nm)
        for k, z in (("전체", q), ("2015전", q[q.d < CUT]), ("2015~", q[q.d >= CUT]), ("2021~", q[q.d >= "2021-01-01"])):
            if len(z) < 30: print("   %-6s %d건 부족" % (k, len(z))); continue
            cl = lambda v: v.clip(v.quantile(.01), v.quantile(.99)); m = cl(z.x).groupby(z.d.dt.to_period("M")).mean(); print("   %-6s %6d건 종목 %4d | 이김 %.1f%% | 중앙 %+.2f%% 평균 %+.2f%% | S&P보다 %+.2f%% (하루 %+.3f%%) t %.1f | 나쁜10%% %+.1f%% | %.0f일" % (k, len(z), z.t.nunique(), (z.r > 0).mean() * 100, z.r.median() * 100, cl(z.r).mean() * 100, cl(z.x).mean() * 100, cl(z.x).mean() / z.h.mean() * 100, m.mean() / (m.std() / len(m) ** .5), z.r.quantile(.1) * 100, z.h.median()))
def run(sg=signals):
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; spy = [x for _, x in fetch(["SPY"])][0]; spy = spy.Open * spy["Adj Close"] / spy.Close
    for t, x in fetch(names()):
        n += 1
        try: R += trades(t, x, spy, sg)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80])) if n < 50 else None
    print("종목 %d개 · 하루 거래대금 500만 달러↑, 5달러↑만 · 왕복 0.25%% 뺌 · ⚠ 상장폐지 종목 없음" % n); show(R)
if __name__ == "__main__": run()
