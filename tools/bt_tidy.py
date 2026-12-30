# 앱의 "여기서 정리"(주봉 🔥 초고점 2번째 이상 + 40주선 +150%)가 실시간으로 처음 뜬 주에 팔았으면? 차트에 남는 자리는 나중에 가장 높은 주로 옮겨 붙은 것. 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
def tidy(o, h, l, c):                                          # 덩어리마다 (처음 뜬 주, 나중에 남는 주 또는 None, 덩어리 마지막 주, 몇 번째). 처음 뜬 주는 그 주까지의 값만 씀
    r = rs(c, 14); s = pd.Series(c); mu, sd = s.rolling(20).mean().values, s.rolling(20).std().values; G = c / s.rolling(40).mean().values - 1; n = len(c)
    hot = np.array([i >= 20 and h[i] >= mu[i] + 2 * sd[i] and r[i] >= 80 for i in range(n)]); out = []; i = 0; cnt = 0; prev = -99
    while i < n:
        if not hot[i]: i += 1; continue
        e = b = k = i; f = None
        while k < n and k - e <= 4:
            if hot[k]:
                e = k
                if h[k] >= h[b]: b = k
                if f is None and b == k and G[k] >= 1.5 and (1 if k - prev > 52 else cnt + 1) >= 2: f = k
            k += 1
        cnt = 1 if b - prev > 52 else cnt + 1; prev = b
        if f is not None: out.append((f, b if G[b] >= 1.5 and cnt >= 2 else None, e, cnt))
        i = e + 1
    return out
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}; R = []; Z = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); T = tidy(w["o"], w["h"], w["l"], w["c"]); o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; r = rs(c, 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1
        for f, b, e, k in T:
            s = f + 1
            if s + 52 > n: continue
            m = o[s]; R.append(dict(t=t, d=w["d"][f], k=k, mv=(b or f) - f, fin=(c[b] / m - 1) * 100 if b else np.nan, r13=(c[s+12] / m - 1) * 100, r26=(c[s+25] / m - 1) * 100, r52=(c[s+51] / m - 1) * 100, up=(h[s:s+52].max() / m - 1) * 100, dn13=(l[s:s+13].min() / m - 1) * 100, dn=(l[s:s+52].min() / m - 1) * 100))
        F = [f for f, *_ in T]
        for z in humps(r, c * 0 + h):                           # +150%를 처음 넘은 주에서: 바로 팔기 vs 정리가 뜨면 팔기
            q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
            if not q or q[0] + 53 > n: continue
            s = q[0] + 1; m = o[s]; g = [i for i in F if q[0] <= i < s + 51]; brk = min(z["e"] + 1, s + 51); u = o[g[0]+1] if g else c[s+51]; v = o[min(g[0] + 1, brk)] if g else o[brk]
            Z.append(dict(t=t, hit=bool(g), same=bool(g) and g[0] == q[0], wt=(g[0] - q[0]) if g else np.nan, tidy=(u / m - 1) * 100, both=(v / m - 1) * 100, brk=(o[brk] / m - 1) * 100, hold=(c[s+51] / m - 1) * 100))
    R = pd.DataFrame(R); Z = pd.DataFrame(Z); mid = R.d.median(); P = lambda v: v.mean() * 100
    print("종목 %d개. ⚠ 상장폐지 종목 없음. 파는 값 = 처음 뜬 다음 주 시가" % len(S)); print("\n[1] '여기서 정리'가 실시간으로 처음 뜬 뒤 1년")
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("2번째", R[R.k == 2]), ("3번째 이상", R[R.k >= 3])):
        if len(q) < 10: print("   %s %d건 표본 부족" % (nm, len(q))); continue
        y = q.fin.dropna(); print("   %-8s %3d건 종목 %2d | 표시가 나중에 옮겨 붙음 %.0f%% · 옮긴 주 수 중앙 %.0f · 차트에 남은 자리 종가가 처음 뜬 값보다 중앙 %+.0f%% 평균 %+.0f%% · 표시가 아예 사라짐 %.0f%% | 13주 뒤 중앙 %+.0f%% 26주 %+.0f%% 1년 중앙 %+.0f%% 평균 %+.0f%% · 1년 뒤 더 높음 %.0f%% | 13주 안 -20%%↓ %.0f%% -30%%↓ %.0f%% · 1년 안 -30%%↓ %.0f%% -50%%↓ %.0f%% | 1년 안 20%% 넘게 더 오름 %.0f%% · 최고 중앙 %+.0f%%" % (nm, len(q), q.t.nunique(), P(q.mv > 0), q.mv.median(), y.median(), y.mean(), P(q.fin.isna()), q.r13.median(), q.r26.median(), q.r52.median(), q.r52.mean(), P(q.r52 > 0), P(q.dn13 <= -20), P(q.dn13 <= -30), P(q.dn <= -30), P(q.dn <= -50), P(q.up >= 20), q.up.median()))
    print("\n[2] 40주선 +150%%를 처음 넘은 %d건: 0%% = 바로 판 값. 정리가 1년 안에 뜬 적 %.0f%%(바로 그 주에 뜬 것 %.0f%%) · 뜰 때까지 중앙 %.0f주" % (len(Z), P(Z.hit), P(Z.same), Z.wt.median()))
    for k, nm in (("tidy", "정리 뜨면 팔기 (안 뜨면 1년 뒤)"), ("both", "정리나 꺾임 중 먼저"), ("brk", "꺾이면 팔기"), ("hold", "1년 들고 있기")):
        g = np.random.default_rng(1); U = [a.values for _, a in Z.groupby("t")[k]]; B = [np.concatenate([U[j] for j in g.integers(0, len(U), len(U))]).mean() for _ in range(1000)]
        print("   %-26s 바로 판 것보다 나음 %2.0f%% 같음 %2.0f%% 못함 %2.0f%% | 중앙 %+.0f%% 평균 %+.0f%% (%+.0f~%+.0f) | 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%" % (nm, P(Z[k] > 0), P(Z[k] == 0), P(Z[k] < 0), Z[k].median(), Z[k].mean(), *np.percentile(B, [2.5, 97.5]), Z[k].quantile(.1), Z[k].quantile(.9)))
    print("\n[3] 보내주신 종목")
    for t in "MU SNDK LITE 000660.KS SOXL RKLB NTSK".split():
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS])
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60])); continue
        o, h, l, c, d = w["o"], w["h"], w["l"], w["c"], w["d"]; n = len(c); L = [z for z in tidy(o, h, l, c) if d[z[0]].year >= 2024]; print("  [%s] %s" % (t, " / ".join("처음 뜬 주 %s, 다음 주 시가 %.0f → 차트에 남은 자리 %s(고가 %s) · 그 뒤 최고 %.0f 최저 %.0f 지금 %.0f" % (str(d[f])[:10], o[min(f+1, n-1)], str(d[b])[:10] if b else "없음", "%.0f" % h[b] if b else "-", h[f+1:].max() if f + 1 < n else h[f], l[f+1:].min() if f + 1 < n else l[f], c[-1]) for f, b, e, k in L) or "2024년부터 뜬 적 없음"))
if __name__ == "__main__": main()
