# 새 매매 방식 후보 7차: 지수·업종 ETF 며칠 급락 되돌림(2일 RSI가 낮으면 사고, 종가가 5일선 위로 오면 팔기)을 다음 날 시가 체결로 다시. 기준 숫자를 바꿔 보고, 고를 때 안 본 ETF·옛 기간에서 확인. 왕복 0.1%·0.25% 둘 다. 구글 호출 없음. 앱 변경 없음
from bt_auto6 import get
from bt_auto1 import *
def go(o, c, lv, ex=5, mx=10, trend=False, stop=None): r = rsi(c, 2); C = pd.Series(c); m = C.rolling(ex).mean().values; q = r < lv; q = q & (np.arange(len(c)) >= 200); q = q & (c > C.rolling(200).mean().values) if trend else q; return sim(o, c, q, c > m, mx, stop=stop)
def rep(nm, x, a, b, **k):
    f = (x["Adj Close"] / x["Close"]).values; o, c = x.Open.values * f, x.Close.values * f; ix = x.index; Z = [(s, e) for s, e in go(o, c, **k) if pd.Timestamp(a) <= ix[s] < pd.Timestamp(b)]; I = np.flatnonzero((ix >= a) & (ix < b))
    if len(Z) < 15 or len(I) < 300: return None
    r = np.array([o[e] / o[s] - 1 for s, e in Z]); d = sum(e - s for s, e in Z); yr = len(I) / 252; hold = np.log(c[I[-1]] / c[I[0]]) / len(I); base = np.expm1(hold * d / len(Z)); eq = np.cumprod(1 + r - .001); cg = eq[-1] ** (1 / yr) - 1; cg2 = np.cumprod(1 + r - .0025)[-1] ** (1 / yr) - 1
    return dict(n=len(Z), py=len(Z) / yr, win=(r > .001).mean() * 100, avg=r.mean() * 100, base=base * 100, t=(r.mean() - base) / (r.std() / len(r) ** .5), cg=cg * 100, cg2=cg2 * 100, dd=(eq / np.maximum.accumulate(np.r_[1, eq])[1:] - 1).min() * 100, inn=d / len(I) * 100, hold=np.expm1(hold * 252) * 100, worst=r.min() * 100)
S = "%4d번(해마다 %4.1f) 이김 %d%% 한 번 %+.2f%% (그냥 들었으면 %+.2f%%, t %.1f) | 연 %+.1f%% (비용 0.25%%면 %+.1f%%) 낙폭 %.0f%% 들고 있던 날 %d%% 최악 %+.0f%% | 늘 보유 연 %+.1f%%"
V = lambda z: tuple(z[k] for k in ("n", "py", "win", "avg", "base", "t", "cg", "cg2", "dd", "inn", "worst", "hold"))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); q = get("QQQ"); PER = (("1999~2009", "1999", "2010"), ("2010~2019", "2010", "2020"), ("2020~", "2020", "2100"))
    print("■ QQQ 기준 숫자 바꿔 보기 (다음 날 시가에 사고 다음 날 시가에 팖)")
    for nm, k in (("RSI2<5", dict(lv=5)), ("RSI2<10", dict(lv=10)), ("RSI2<15", dict(lv=15)), ("RSI2<20", dict(lv=20)), ("RSI2<10, 3일선", dict(lv=10, ex=3)), ("RSI2<10, 10일선", dict(lv=10, ex=10, mx=20)), ("RSI2<10, 200일선 위만", dict(lv=10, trend=True)), ("RSI2<10, -5% 손절", dict(lv=10, stop=.05))):
        for per, a, b in PER: z = rep(nm, q, a, b, **k); print("   %-20s %-9s " % (nm, per) + (S % V(z) if z else "부족"))
    print("■ 안 본 ETF·지수 (RSI2<10, 5일선, 규칙 고정)"); A = []
    for t in "SPY DIA IWM MDY XLK XLF XLE XLV XLI XLP XLY XLU XLB SOXX SMH IBB XRT KRE EFA EEM EWJ EWY EWG EWU EWZ FXI INDA VNQ GLD SLV TLT HYG".split():
        x = get(t)
        if x is None: print("   못 받음 " + t); continue
        for per, a, b in PER:
            z = rep(t, x, a, b, lv=10)
            if z: A.append(dict(z, tk=t, per=per)); print("   %-5s %-9s " % (t, per) + S % V(z))
    A = pd.DataFrame(A)
    for per in [p[0] for p in PER]: g = A[A.per == per]; print("   ▶ %s: ETF %d개 중 한 번 수익이 그냥 든 것보다 나은 것 %d개, 비용(0.1%%) 빼도 나은 것 %d개, t 2 넘는 것 %d개 · 한 번 평균 %+.2f%% vs 그냥 %+.2f%%" % (per, len(g), (g.avg > g.base).sum(), (g.avg - .1 > g.base).sum(), (g.t > 2).sum(), g.avg.mean(), g.base.mean()))
if __name__ == "__main__": main()
