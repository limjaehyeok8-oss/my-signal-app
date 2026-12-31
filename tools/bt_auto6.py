# 새 매매 방식 후보 4차 (가) '크게 빠졌을 때 지수를 사서 6달 들기'를 안 본 자료(1994년 전 미국, 다른 나라 지수)로 확인. VIX가 없는 곳은 20일 출렁임(연율) 30%↑로 대신 (나) 기다렸다 그때만 사기 vs 늘 들고 있기. 구글 호출 없음. 앱 변경 없음
from bt_auto5 import *
def get(t):
    import yfinance as yf
    for _ in range(3):
        try:
            d = yf.download(t, start="1950-01-01", interval="1d", auto_adjust=False, progress=False)
            if len(d): d.columns = [c[0] if isinstance(c, tuple) else c for c in d.columns]; d = d.dropna(subset=["Close"]); return d[d.Close > 0]
        except Exception: pass
        time.sleep(5)
def sig(c):
    C = pd.Series(c); dd = c / np.maximum.accumulate(c) - 1; hi = c / C.rolling(252, min_periods=60).max().values - 1; v = C.pct_change().rolling(20).std().values * 252 ** .5; cr = lambda g: (hi <= -g) & (np.r_[0, hi[:-1]] > -g)
    return [("아무 날 (21일마다)", np.arange(len(c)) % 21 == 0, 1), ("1년 고점 -10% 처음", cr(.1), 63), ("1년 고점 -20% 처음", cr(.2), 63), ("출렁임 30%↑", v >= .3, 63), ("출렁임 30%↑ + 고점 -10%↓", (v >= .3) & (hi <= -.1), 63), ("닷새 -7%↓", c / C.shift(5).values - 1 <= -.07, 63)]
def main():
    sys.stdout.reconfigure(encoding="utf-8"); A = {}; print("(가) 신호 다음 날 종가에 사서 6달(126일) · 지수 값이라 배당·비용 안 넣음 · 3달 안에 또 뜬 건 안 셈")
    G = (("^GSPC", "S&P500 1950~93", "1950", "1994"), ("^IXIC", "나스닥 1971~93", "1971", "1994"), ("^GSPC", "S&P500 1994~", "1994", "2100"), ("^NDX", "나스닥100 1994~", "1994", "2100"), ("^KS11", "코스피", "1990", "2100"), ("^N225", "일본", "1965", "2100"), ("^GDAXI", "독일", "1988", "2100"), ("^FTSE", "영국", "1984", "2100"), ("^FCHI", "프랑스", "1990", "2100"), ("^HSI", "홍콩", "1987", "2100"), ("^TWII", "대만", "1997", "2100"), ("^BSESN", "인도", "1997", "2100"), ("^BVSP", "브라질", "1995", "2100"), ("^AXJO", "호주", "1992", "2100"), ("^GSPTSE", "캐나다", "1979", "2100")); D = {}
    for t, nm, a, b in G:
        if t not in D: D[t] = get(t)
        x = D[t]
        if x is None: print("   못 받음 " + nm); continue
        c = x.Close.values.astype(float); o = np.r_[c[0], c[1:]]; yr = np.array([str(d)[:4] for d in x.index]); out = []
        for k, q, g in sig(c):
            Z = [z for z in dips(o, c, np.nan_to_num(q).astype(bool), hs=(63, 126), gap=g) if a <= yr[z[0]] < b and not np.isnan(z[1][1])]; A.setdefault(k, []).append((nm, Z, [str(x.index[z[0]])[:7] for z in Z]))
            if len(Z): M = np.array([z[1] for z in Z]); out.append("%s %d번 %d%%·%+.1f%%" % (k, len(Z), (M[:, 1] > 0).mean() * 100, M[:, 1].mean() * 100))
        print("   %-14s " % nm + " | ".join(out))
    for lab, ok in (("안 본 자료 모두(1994년 전 미국 + 다른 나라)", lambda n: "1994~" not in n), ("다른 나라만", lambda n: "~93" not in n and "1994~" not in n)):
        print("  ■ " + lab)
        for k, L in A.items():
            z = [v for n, Z, _ in L if ok(n) for v in Z]; e = [m for n, _, d in L if ok(n) for m in d]
            if z: M = np.array([v[1] for v in z]); w = pd.Series(M[:, 1]).groupby(e).mean(); print("     %-20s %5d번(다른 달 %d) | 3달 %d%%·%+.1f%% | 6달 %d%%·%+.1f%% 중앙 %+.1f%% (달로 묶은 평균 %+.1f%%, 오른 달 %d%%) | 6달 안 최저 중앙 %+.0f%% 나쁜 10%% %+.0f%%" % (k, len(z), len(w), (M[:, 0] > 0).mean() * 100, M[:, 0].mean() * 100, (M[:, 1] > 0).mean() * 100, M[:, 1].mean() * 100, np.median(M[:, 1]) * 100, w.mean() * 100, (w > 0).mean() * 100, np.median([v[2] for v in z]) * 100, np.quantile([v[2] for v in z], .1) * 100))
    print("(나) 나스닥100(QQQ, 배당 포함) 2000년부터: 늘 보유 vs 공포 때만 사서 6달 vs 평소 반·공포 때 전부"); q, v = get("QQQ"), get("^VIX"); p = q["Adj Close"].astype(float); vx = v.Close.reindex(p.index).ffill(); P = pd.DataFrame({"QQQ": p}); T = (("전체", "2000-01-01", None), ("~2014", "2000-01-01", "2014-12-31"), ("2015~", "2015-01-01", None), ("2021~", "2021-01-01", None))
    on = lambda z, n: (z.astype(float).rolling(n, min_periods=1).max() > 0).astype(float); L = {"늘 보유": pd.Series(1., p.index), "늘 반만": pd.Series(.5, p.index)}
    for lv in (25, 30, 35, 40): L["VIX %d↑ 뒤 6달만" % lv] = on(vx >= lv, 126)
    L["VIX 30↑ 뒤 3달만"] = on(vx >= 30, 63); L["평소 반 · VIX 30↑ 뒤 6달 전부"] = .5 + .5 * on(vx >= 30, 126); L["평소 200일선 위만 · VIX 30↑ 뒤 6달은 전부"] = np.maximum((p > p.rolling(200).mean()).astype(float), on(vx >= 30, 126)); L["평소 70% · VIX 30↑ 뒤 6달 전부"] = .7 + .3 * on(vx >= 30, 126)
    for nm, w in L.items(): print("■ %-32s" % nm + " | ".join("%s 연 %+.1f%% 낙폭 %.0f%% 샤프 %.2f 보유 %.0f%%" % ((k,) + (lambda s: (s[0], s[1], s[2], s[4]))(stat(pd.DataFrame({"QQQ": w}), P, a, b))) for k, a, b in T))
    d = p.index[(vx >= 30).values & (vx.shift(1).rolling(63, min_periods=1).max() < 30).values]; pp = p.values; print("   VIX 30을 석 달 만에 넘은 날과 6달 뒤 QQQ: " + " · ".join("%s %s" % (str(k)[:7], "%+.0f%%" % ((pp[i+127] / pp[i+1] - 1) * 100) if i + 127 < len(pp) else "진행 중") for k, i in ((k, p.index.get_loc(k)) for k in d)) + " | 지금 VIX %.1f" % vx.iloc[-1])
if __name__ == "__main__": main()
