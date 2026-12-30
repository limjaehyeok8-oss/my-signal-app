# 주봉 삼중 다이버전스(가격 고점은 세 번 높아지는데 RSI 고점은 평평하거나 낮아짐) 뒤 성적. 구글 호출 없음. 앱 변경 없음. 정보 제공용
from bt_hot import *
def rs(c, n):                                                   # 와일더 RSI
    out = np.full(len(c), np.nan); d = np.diff(c)
    if len(d) < n: return out
    u, v = np.maximum(d[:n], 0).mean(), np.maximum(-d[:n], 0).mean(); out[n] = 100 - 100 / (1 + u / (v + 1e-12))
    for i in range(n, len(d)): u = (u * (n - 1) + max(d[i], 0)) / n; v = (v * (n - 1) + max(-d[i], 0)) / n; out[i + 1] = 100 - 100 / (1 + u / (v + 1e-12))
    return out
def tri(h, r, k):                                               # 앞뒤 k주보다 높은 고점 셋이 잇달아 높아진 자리. 확인은 k주 뒤. (고점 번호 셋, 그때 RSI 셋)
    P = [i for i in range(k, len(h) - k) if h[i] >= h[i-k:i+k+1].max()]; Q = []
    for i in P:
        if not Q or i - Q[-1] > 1: Q.append(i)
    out = []
    for a, b, c in zip(Q, Q[1:], Q[2:]):
        if c - a <= 78 and h[a] < h[b] < h[c]:
            v = [np.nanmax(r[max(0, x-1):x+2]) if not np.isnan(r[max(0, x-1):x+2]).all() else np.nan for x in (a, b, c)]
            if not np.isnan(v).any(): out.append(((a, b, c), v))
    return out
def kind(v): return "strict" if v[0] > v[1] > v[2] else "flat" if v[2] < max(v[0], v[1]) and v[2] <= v[0] + 3 else "none"
def boot(a, b, col, f):
    A, B_ = f(a[col]).astype(float), f(b[col]).astype(float); ya, yb = a.d.dt.year, b.d.dt.year; Y = np.union1d(ya, yb); M = np.array([[A[ya == y].sum(), (ya == y).sum(), B_[yb == y].sum(), (yb == y).sum()] for y in Y], float)
    q = M[np.random.default_rng(7).integers(0, len(Y), (3000, len(Y)))].sum(1); v = q[:, 0] / np.maximum(q[:, 1], 1) - q[:, 2] / np.maximum(q[:, 3], 1); lo, hi = np.percentile(v, [2.5, 97.5]); return "%+.0f (%+.0f~%+.0f) %s" % (A.mean() - B_.mean(), lo, hi, "뚜렷" if lo * hi > 0 else "우연일 수 있음")
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; print("주봉 삼중 다이버전스 뒤 성적. 고점 = 앞뒤 몇 주보다 높은 주봉 고가, 확인된 다음 주 시가부터 잼(배당 포함). 고점 셋은 1년 반 안. 종목 %d개" % len(W))
    print("⚠ 상장폐지 종목이 없음: 실제로는 떨어진 경우가 더 많았을 수 있음"); print("다이버전스(뚜렷) = RSI 고점이 세 번 연속 낮아짐 / (평평) = 마지막 RSI 고점이 앞의 최고보다 낮고 첫 고점과 비슷하거나 낮음 / 없음 = 가격이 세 번 높아질 때 RSI도 같이 높아짐")
    def out(w, s, top):                                         # s주 시가부터의 성적
        o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; n = len(c)
        if s + 52 > n: return None
        e = o[s]; lo = l[s:s+26].min() / e - 1; lo2 = l[s:s+52].min() / e - 1; return dict(r13=(c[s+12] / e - 1) * 100, r26=(c[s+25] / e - 1) * 100, r52=(c[s+51] / e - 1) * 100, m26=lo * 100, m52=lo2 * 100, x52=(h[s:s+52].max() / e - 1) * 100, np=h[s:s+52].max() > top)
    for per in (9, 14):
        for k in (4, 2):
            R = []; B_ = []; X = {"MU": [], "SNDK": []}
            for t, w in W.items():
                n = len(w["c"]); r = rs(w["ac"], per); g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1
                for (a, b, c), v in tri(w["ah"], r, k):
                    q = dict(t=t, d=w["d"][c], kd=kind(v), g=g[c] * 100 if not np.isnan(g[c]) else np.nan, hot=min(v) >= 70)
                    if t in X: X[t].append((w["d"][a], w["d"][b], w["d"][c], v, q["kd"], out(w, c + k + 1, w["ah"][c]), q["g"]))
                    z = out(w, c + k + 1, w["ah"][c])
                    if z: R.append({**q, **z})
                if k == 4 and per == 9:
                    for i in range(60, n - 53, 4): z = out(w, i, 0); B_.append(dict(t=t, d=w["d"][i], **z))
            R = pd.DataFrame(R); dv = R.kd != "none"; print("\n===== RSI(%d) · 고점 확인 %d주%s =====" % (per, k, "  ← 앱 차트와 같은 RSI" if per == 9 else ""))
            def ln(nm, q):
                if len(q) < 8: print("  %-34s %4d건 표본 부족" % (nm, len(q))); return
                print("  %-34s %4d건 종목 %3d | 반년 안 -20%%↓ %2.0f%% | 1년 안 -20%%↓ %2.0f%% -30%%↓ %2.0f%% -50%%↓ %2.0f%% | 1년 내내 -10%%도 안 빠짐 %2.0f%%%s | 뒤 수익 중앙 13주 %+.0f%% 26주 %+.0f%% 1년 %+.0f%% (이익 %.0f%%, 평균 %+.0f%%)" % (nm, len(q), q.t.nunique(), (q.m26 <= -20).mean() * 100, (q.m52 <= -20).mean() * 100, (q.m52 <= -30).mean() * 100, (q.m52 <= -50).mean() * 100, (q.m52 > -10).mean() * 100, " | 1년 안 새 고점 %2.0f%%" % (q.np.mean() * 100) if "kd" in q else "", q.r13.median(), q.r26.median(), q.r52.median(), (q.r52 > 0).mean() * 100, q.r52.mean()))
            for nm, m in (("전부", R.d.notna()), ("세 번 다 RSI 70 이상", R.hot), ("그리고 40주선 +60% 이상", R.hot & (R.g >= 60)), ("RSI 상관없이 40주선 +60% 이상", R.g >= 60)):
                q = R[m]; print(" ■ " + nm); ln("다이버전스 (뚜렷)", q[q.kd == "strict"]); ln("다이버전스 (뚜렷+평평)", q[q.kd != "none"]); ln("없음 (RSI도 같이 오름)", q[q.kd == "none"]); a, b = q[q.kd != "none"], q[q.kd == "none"]
                if min(len(a), len(b)) >= 20: print("     다이버전스 있음 - 없음: 1년 안 -30%%↓ %s %%p | 1년 수익 평균 %s %%p" % (boot(a, b, "m52", lambda s: (s <= -30) * 100), boot(a, b, "r52", lambda s: s)))
            if len(B_): ln("(비교) 아무 주나", pd.DataFrame(B_))
            for t in X:
                print("  [%s]" % t + ("" if X[t] else " 고점 셋이 확인된 자리 없음"))
                for a, b, c, v, kd, z, g in X[t]: print("    %s → %s → %s · RSI %.0f→%.0f→%.0f · %s · 40주선 %+.0f%%%s" % (str(a)[:7], str(b)[:7], str(c)[:10], *v, {"strict": "다이버전스 뚜렷", "flat": "다이버전스 평평", "none": "없음"}[kd], g, " · 확인 뒤 1년: 최저 %+.0f%% 최고 %+.0f%% 끝 %+.0f%%" % (z["m52"], z["x52"], z["r52"]) if z else " · 1년 안 지남"))
if __name__ == "__main__": main()
