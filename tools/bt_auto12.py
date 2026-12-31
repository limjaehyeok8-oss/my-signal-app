# 마지막 확인: 나스닥100 며칠 급락 되돌림(RSI2<5에 사고 종가가 5일선 위면 팔기)을 안 본 옛 기간(나스닥 종합 1971~98, 나스닥100 1985~98)과 다른 ETF에서. 옛 지수는 시가가 부정확해서 다음 날 종가 체결도 같이 봄. 구글 호출 없음. 앱 변경 없음
from bt_auto11 import *
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for t, nm, per in (("^IXIC", "나스닥 종합", (("1971~1984", "1971", "1985"), ("1985~1998", "1985", "1999"))), ("^NDX", "나스닥100", (("1985~1998", "1985", "1999"), ("1999~", "1999", "2100"))), ("^GSPC", "S&P500", (("1950~1974", "1950", "1975"), ("1975~1998", "1975", "1999"), ("1999~", "1999", "2100")))):
        x = get(t); y = x.copy(); y["Open"] = y.Close                          # sim은 다음 날 '시가'에 체결하므로, 시가를 그날 종가로 바꾸면 다음 날 종가 체결
        for lv in (5, 10):
            for lab, z in (("시가 체결", x), ("종가 체결", y)):
                if (z.Open <= 0).any(): z = z.assign(Open=z.Open.where(z.Open > 0, z.Close))
                for p, a, b in per: r = rep(t, z, a, b, lv=lv); print("%-8s RSI2<%-2d %s %s " % (nm, lv, lab, p) + (S % V(r) if r else "부족"))
    print("■ QQQ RSI2<5 해마다"); q = get("QQQ"); f = (q["Adj Close"] / q["Close"]).values; o, c = q.Open.values * f, q.Close.values * f; Z = go(o, c, 5); r = pd.Series([o[e] / o[s] - 1 - .001 for s, e in Z]); d = q.index[[s for s, _ in Z]]; g = r.groupby(d.year); print("  " + " · ".join("%d %d번 %+.1f%%" % (k, len(v), ((1 + v).prod() - 1) * 100) for k, v in g)); lo = [c[s:e].min() / o[s] - 1 for s, e in Z]
    print("  모두 %d번 이김 %.0f%% 중앙 %+.2f%% 평균 %+.2f%% | 이긴 것 평균 %+.2f%% 진 것 평균 %+.2f%% | 들고 있던 거래일 중앙 %d | 도중 종가 최저 중앙 %+.1f%% 나쁜 10%% %+.1f%% | 비용 0.1%% 뺌" % (len(r), (r > 0).mean() * 100, r.median() * 100, r.mean() * 100, r[r > 0].mean() * 100, r[r <= 0].mean() * 100, np.median([e - s for s, e in Z]), np.median(lo) * 100, np.quantile(lo, .1) * 100)); print("  지금 QQQ RSI2 %.0f · 종가 %.2f · 5일선 %.2f (%s)" % (rsi(c, 2)[-1], q.Close.iloc[-1], q.Close.rolling(5).mean().iloc[-1], str(q.index[-1])[:10]))
    print("■ 다른 ETF RSI2<5"); A = []
    for t in "SPY DIA IWM MDY XLK XLF XLE XLV XLI XLP XLY XLU XLB SOXX SMH IBB EFA EEM EWJ EWY EWG FXI".split():
        x = get(t)
        for p, a, b in (("1999~2009", "1999", "2010"), ("2010~2019", "2010", "2020"), ("2020~", "2020", "2100")):
            z = rep(t, x, a, b, lv=5) if x is not None else None
            if z: A.append(dict(z, tk=t, per=p))
    A = pd.DataFrame(A)
    for p, g in A.groupby("per"): print("  %s ETF %d개: 비용 빼고도 그냥 든 것보다 나음 %d개 · t 2↑ %d개 · 한 번 %+.2f%% vs 그냥 %+.2f%%" % (p, len(g), (g.avg - .1 > g.base).sum(), (g.t > 2).sum(), g.avg.mean(), g.base.mean()))
if __name__ == "__main__": main()
