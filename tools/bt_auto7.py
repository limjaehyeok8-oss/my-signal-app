# 새 매매 방식 후보 4차: VIX가 석 달 만에 30을 넘은 다음 날 개별 종목을 산다면 어떤 종목이 나았나(3·6달). 견줄 것 = 같은 날 조건 맞는 종목 전부, 나스닥100. 평소 날(매달)도 같이. 구글 호출 없음. 앱 변경 없음
from bt_auto1 import *
from bt_auto6 import get
def main():
    sys.stdout.reconfigure(encoding="utf-8"); q, v = get("QQQ"), get("^VIX"); ix = q.index; vx = v.Close.reindex(ix).ffill(); f = q["Adj Close"] / q.Close; qo = (q.Open * f).values; qc = q["Adj Close"].values; pn = ix[(vx >= 30).values & (vx.shift(1).rolling(63, min_periods=1).max() < 30).values]; al = ix[260::21]; days = sorted(set(pn) | set(al)); R = []; n = 0
    for t, x in fetch(names()):
        n += 1
        try:
            g = (x["Adj Close"] / x["Close"]).values; o, h, c = [x[k].values * g for k in ("Open", "High", "Close")]; C = pd.Series(c); m2 = C.rolling(200).mean().values; hh = pd.Series(h).rolling(252).max().values; vo = C.pct_change().rolling(126).std().values; dv = (x.Close * x.Volume).rolling(60).median().values; j = np.r_[1, c[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6))]; at = x.index.get_indexer(days)
            for d, i in zip(days, at):
                if i < 252 or i + 127 >= len(c) or not dv[i] >= 2e7 or not x.Close.values[i] >= 5 or bad[i+128] - bad[i-252] > 0: continue
                R.append((t, d, c[i] / hh[i] - 1, c[i] / c[i-126] - 1, vo[i], c[i] / m2[i] - 1, c[i+63] / o[i+1] - 1 - COST, c[i+126] / o[i+1] - 1 - COST, c[i+1:i+127].min() / o[i+1] - 1))
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80])) if n < 50 else None
    z = pd.DataFrame(R, columns="t d hi m6 vo g r3 r6 lo".split()); by = z.groupby("d"); z = z[by.t.transform("size") >= 60].copy(); rk = lambda k: z.groupby("d")[k].rank(pct=True); a, b, c_ = rk("hi"), rk("m6"), rk("vo"); Q = {d: (qc[i+63] / qo[i+1] - 1, qc[i+126] / qo[i+1] - 1) for d, i in ((d, ix.get_loc(d)) for d in days) if i + 127 < len(qc)}
    print("종목 %d개 · 하루 2천만 달러↑·5달러↑ · 비용 0.25%% 뺌 · ⚠ 상장폐지 종목 없음 — 많이 빠진 종목일수록 실제보다 훨씬 좋게 나옴" % n); G = (("전부", z.t.notna()), ("덜 빠진 20% (1년 고점에 가까움)", a > .8), ("가장 많이 빠진 20%", a <= .2), ("6달 상승률 위 20%", b > .8), ("6달 상승률 아래 20%", b <= .2), ("덜 출렁이는 20%", c_ <= .2), ("많이 출렁이는 20%", c_ > .8), ("아직 200일선 위", z.g > 0), ("고점 -30~-50%", (z.hi <= -.3) & (z.hi > -.5)), ("고점 -50%↓", z.hi <= -.5), ("많이 출렁 + 6달 상승률 위 20%", (c_ > .7) & (b > .8)))
    for lab, D in (("VIX 30 넘은 날", set(pn)), ("평소(매달, VIX 30 미만)", set(d for d in al if vx[d] < 30))):
        for per, y0, y1 in (("전체", "1999", "2100"), ("2015~", "2015", "2100")):
            w = z.d.isin(D) & (z.d >= y0) & (z.d < pd.Timestamp("2262-01-01") if y1 == "2100" else True); ds = sorted(z.d[w].unique()); ds = [d for d in ds if pd.Timestamp(d) in Q]
            if not ds: continue
            qq = np.array([Q[pd.Timestamp(d)] for d in ds]); print("===== %s · %s · %d일 | 나스닥100 3달 %+.1f%% 6달 %+.1f%% (오른 날 %d%%)" % (lab, per, len(ds), qq[:, 0].mean() * 100, qq[:, 1].mean() * 100, (qq[:, 1] > 0).mean() * 100))
            for nm, k in G:
                s = z[w & k]; m = s.groupby("d")[["r3", "r6"]].mean().reindex(ds); e = m.r6.values - qq[:, 1]
                if len(s) < 50: continue
                print("   %-30s %6d건 | 3달 %+.1f%% 6달 %+.1f%% | 종목 이긴 비율 %d%% 중앙 %+.1f%% | 나스닥보다 평균 %+.1f%% 나은 날 %d%% | 6달 안 최저 중앙 %+.0f%%" % (nm, len(s), m.r3.mean() * 100, m.r6.mean() * 100, (s.r6 > 0).mean() * 100, s.r6.median() * 100, np.nanmean(e) * 100, (e[~np.isnan(e)] > 0).mean() * 100, s.lo.median() * 100))
if __name__ == "__main__": main()
