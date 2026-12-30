# 새 매매 방식 후보 2차: 매달 말 종목 순위를 매겨 위 20개를 똑같이 담고 다음 달 첫날 시가에 바꿈. 견줄 것 = 같은 조건 종목 전체를 똑같이 담은 것(살아남은 종목만 보는 착시를 같이 가짐) + S&P500. 구글 호출 없음. 앱 변경 없음
from bt_auto1 import *
def rows(t, x, me, so, bull):                                  # me 달 마지막 거래일들. 달마다 (종목, 달, 재료들, 다음 달 수익)
    f = (x["Adj Close"] / x["Close"]).values; o, h, c = [x[k].values * f for k in ("Open", "High", "Close")]; C = pd.Series(c); N = len(c); dv = (x.Close * x.Volume).rolling(60).median().values; m200 = C.rolling(200).mean().values; hh = pd.Series(h).rolling(252).max().values; vol = C.pct_change().rolling(126).std().values
    j = np.r_[1, c[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6))]; ii = x.index.searchsorted(me, side="right") - 1; R = []
    for k in range(len(me) - 1):
        i, e = ii[k], ii[k+1]
        if i < 252 or e <= i or e + 1 >= N or (me[k] - x.index[i]).days > 5 or not dv[i] >= 2e7 or not x.Close.values[i] >= 5 or bad[e+2 if e + 2 < N else N] - bad[i-252] > 0: continue
        R.append((t, k, c[i-21] / c[i-252] - 1, c[i] / c[i-126] - 1, c[i] / hh[i], vol[i], c[i] / c[i-21] - 1, c[i] / m200[i] - 1, o[e+1] / o[i+1] - 1))
    return R
def book(q, key, n, hold=None):                                # 달마다 key 큰 순서 n개, 회전 비용 뺌
    out = {}; old = set()
    for k, z in q.groupby("k"):
        z = z[z[key].notna()]; now = set(z.nlargest(n, key).t) if hold is None else None
        if hold: r = z.set_index("t")[key].rank(ascending=False); keep = [t for t in old if r.get(t, 1e9) <= hold]; now = set(keep) | set([t for t in r.sort_values().index if t not in keep][:max(0, n - len(keep))])
        g = z[z.t.isin(now)].f.clip(upper=3).sum() / n; out[k] = g - len(now ^ old) / n * .00125; old = now
    return pd.Series(out)
def line(nm, y, me):
    d = pd.Series(y.values, pd.DatetimeIndex(me)[y.index + 1])
    def s(a, b):
        z = d.loc[a:b]
        if len(z) < 24: return "부족"
        e = (1 + z).cumprod(); return "연 %+.1f%% 낙폭 %.0f%% 샤프 %.2f 최악달 %.0f%%" % ((e.iloc[-1] ** (12 / len(z)) - 1) * 100, min(0, (e / e.cummax().clip(lower=1) - 1).min()) * 100, z.mean() / z.std() * 12 ** .5, z.min() * 100)
    print("■ %-34s" % nm + " | ".join("%s %s" % (k, s(a, b)) for k, a, b in (("2000~2014", "2000-01-01", "2014-12-31"), ("2015~", "2015-01-01", None), ("2021~", "2021-01-01", None))))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); spy = [x for _, x in fetch(["SPY"])][0]; ix = spy.index; m = pd.Series(ix.to_period("M"), ix); me = ix[np.array(m != m.shift(-1))][:-1]; f = spy["Adj Close"] / spy.Close; so = (spy.Open * f); sc = spy["Adj Close"]; bull = (sc > sc.rolling(200).mean()); R = []; n = 0
    for t, x in fetch(names()):
        n += 1
        try: R += rows(t, x, me, so, bull)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80])) if n < 50 else None
    q = pd.DataFrame(R, columns="t k m12 m6 hi vol m1 g200 f".split()); q = q[q.groupby("k").t.transform("size") >= 60].copy(); B = {k: bool(bull.loc[me[k]]) for k in range(len(me))}; q["mv"] = q.m12 / q.vol; q["lv"] = -q.vol; q["rev"] = -q.m1; q["m12u"] = q.m12.where(q.g200 > 0); q["m12c"] = q.m12.where((q.g200 > 0) & (q.g200 < .6)); q["mvc"] = q.mv.where((q.g200 > 0) & (q.g200 < .6)); q["dip"] = (-q.m1).where((q.g200 > 0) & (q.groupby("k").m12.rank(pct=True) > .8)); q["hot"] = q.g200.where(q.g200 >= .6)
    print("종목 %d개 · 거래대금 하루 2천만 달러↑·5달러↑ · 달마다 평균 %d종목 · 비용 뺌 · ⚠ 상장폐지 종목 없음(실제보다 좋게 나옴)" % (n, len(q) / q.k.nunique()))
    k = np.array(sorted(q.k.unique())); fd = [ix[ix.searchsorted(me[i], side="right")] for i in range(len(me))]; line("S&P500", pd.Series([so[fd[i+1]] / so[fd[i]] - 1 for i in k if i + 1 < len(fd)], [i for i in k if i + 1 < len(fd)]), me); line("같은 조건 종목 전부 똑같이", q.groupby("k").f.apply(lambda v: v.clip(upper=3).mean()), me)
    mk = lambda y: pd.Series([v if B[i] else 0. for i, v in y.items()], y.index)
    for nm, key in (("1년 상승률(최근 한 달 뺌) 상위 20", "m12"), ("6개월 상승률 상위 20", "m6"), ("52주 고점에 가까운 20", "hi"), ("덜 출렁이는 20", "lv"), ("한 달 많이 빠진 20", "rev"), ("상승률÷출렁임 상위 20", "mv"), ("1년 상승률 + 200일선 위", "m12u"), ("1년 상승률 + 200일선 +60% 미만", "m12c"), ("상승률÷출렁임 + 200일선 +60% 미만", "mvc"), ("1년 강한 종목 중 한 달 쉰 20", "dip"), ("200일선 +60% 넘는 과열 20", "hot")):
        y = book(q, key, 20); line(nm, y, me)
        if key in ("m12", "mv", "mvc", "m12c", "dip"): line("   └ S&P 200일선 위일 때만", mk(y), me)
    line("상승률÷출렁임, 60위 밖일 때만 교체", book(q, "mv", 20, 60), me); line("   └ S&P 200일선 위일 때만", mk(book(q, "mv", 20, 60)), me); line("상승률÷출렁임 상위 10", book(q, "mv", 10), me); line("상승률÷출렁임 상위 50", book(q, "mv", 50), me)
if __name__ == "__main__": main()
