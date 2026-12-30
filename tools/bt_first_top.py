# 🔥 첫 초고점이 그대로 고점이 된 비율: 그 주 고가를 52주 동안 거의 못 넘은 경우, 넘었다면 얼마나 더·몇 주 뒤에 꼭대기였나. 앱 판정 코드 그대로. 구글 호출 없음. 정보 제공용
from bt_fire import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🔥 첫 초고점이 처음 켜진 주의 고가(배당 반영) 대비, 그 뒤 52주 최고가. 자료가 52주 남은 것만")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; F = fires(W); R = []
    for t, w in W.items():
        c, l, h = w["ac"], w["al"], w["ah"]; n = len(c)
        if n < 100: continue
        g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; hn = F[t][0]; prev = -99
        for i in range(41, n - 53):
            if hn[i] != 1: continue
            if i - prev <= 5: prev = i; continue
            prev = i
            if np.isnan(g[i]): continue
            y = h[i + 1:i + 53]; k = int(y.argmax()); up = (y[k] / h[i] - 1) * 100; z = l[i + 1 + k:i + 53]
            R.append(dict(t=t, d=w["d"][i], g=g[i], up=up, wk=k + 1 if up > 0 else 0, dn=(l[i + 1:i + 53].min() / h[i] - 1) * 100, aft=(z.min() / max(y[k], h[i]) - 1) * 100))
    D = pd.DataFrame(R); mid = D.d.sort_values().iloc[len(D) // 2]; print("첫 초고점 %d건" % len(D))
    for lab, Q in (("전체 기간", D), ("앞 절반(~%s)" % str(mid)[:7], D[D.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], D[D.d >= mid])):
        print("\n[%s]" % lab)
        for nm, a, b in (("40주선 +60% 미만", -9, .6), ("+60~100%", .6, 1), ("+100~150%", 1, 1.5), ("+150% 이상", 1.5, 99), ("전체", -9, 99)):
            q = Q[(Q.g >= a) & (Q.g < b)]
            if len(q) < 10: print("  %s %d건 표본 부족" % (nm, len(q))); continue
            p = lambda s: 100 * s.mean()
            print("  %-12s %4d건 | 그 주 고가를 한 번도 못 넘음 %.0f%% · 5%%도 더 못 오름 %.0f%% · 10%%도 %.0f%% | 20%%↑ 더 오름 %.0f%% · 50%%↑ %.0f%% | 꼭대기 중앙 +%.0f%%, %.0f주 뒤 (4주 안 %.0f%%) | 꼭대기 뒤 하락 중앙 %.0f%%" % (nm, len(q), p(q.up <= 0), p(q.up < 5), p(q.up < 10), p(q.up >= 20), p(q.up >= 50), q.up.median(), q.wk.median(), p(q.wk <= 4), q.aft.median()))
if __name__ == "__main__": main()
