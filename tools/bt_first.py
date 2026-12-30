# 🔥 첫 초고점 뒤: 52주 안에 두 번째가 오는 비율, 그 전에 얼마나 빠지나, 첫 번째에 팔기 / 두 번째에 팔기 / 계속 보유 비교. 앱 판정 코드 그대로(bt_fire.js). 구글 호출 없음. 정보 제공용
from bt_fire import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🔥 첫 초고점이 처음 켜진 주(그 주까지의 봉만 씀)부터 52주. 값은 모두 다음 주 시가 대비, 배당 포함. 자료가 52주 남은 것만")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; F = fires(W); R = []
    for t, w in W.items():
        c, o, l, h = w["ac"], w["ao"], w["al"], w["ah"]; n = len(c)
        if n < 100: continue
        g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; hn = F[t][0]; prev = -99
        for i in range(41, n - 53):
            if hn[i] != 1: continue
            if i - prev <= 5: prev = i; continue                      # 같은 덩어리는 처음 켜진 주만
            prev = i
            if np.isnan(g[i]): continue
            e = o[i + 1]; z = [j for j in range(i + 1, i + 53) if hn[j] >= 2]; j = z[0] if z else None; r = lambda k: (c[i + k] / e - 1) * 100
            lo = l[i + 1:(j if j else i + 52) + 1].min() / e - 1; p2 = (o[j + 1] / e - 1) * 100 if j else np.nan
            R.append(dict(t=t, d=w["d"][i], g=g[i], two=j is not None, wk=(j - i) if j else np.nan, g2=g[j] if j else np.nan, p2=p2, lo=lo * 100, r4=r(4), r13=r(13), r26=r(26), r52=r(52), dn13=(l[i + 1:i + 14].min() / e - 1) * 100, up13=(h[i + 1:i + 14].max() / e - 1) * 100, s2=p2 if j else r(52)))
    D = pd.DataFrame(R); print("종목 %d개 · 첫 초고점 %d건" % (D.t.nunique(), len(D)))
    BK2 = (("40주선 +30% 미만", -9, .3), ("+30~60%", .3, .6), ("+60~100%", .6, 1), ("+100~150%", 1, 1.5), ("+150% 이상", 1.5, 99), ("+60% 이상 전체", .6, 99), ("전체", -9, 99)); mid = D.d.sort_values().iloc[len(D) // 2]
    for lab, f in (("전체 기간", lambda q: q), ("앞 절반(~%s)" % str(mid)[:7], lambda q: q[q.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], lambda q: q[q.d >= mid])):
        print("\n[%s]" % lab); Q = f(D)
        for nm, a, b in BK2:
            q = Q[(Q.g >= a) & (Q.g < b)]
            if len(q) < 10: print("  ■ %s %d건 표본 부족" % (nm, len(q))); continue
            y, x = q[q.two], q[~q.two]; print("  ■ %s · %d건 종목 %d%s" % (nm, len(q), q.t.nunique(), "  ⚠ 표본 부족" if len(q) < 30 else ""))
            print("     뒤 중앙값 4주 %+.1f 13주 %+.1f 26주 %+.1f 52주 %+.1f%% | 13주 평균 %+.1f 오름 %.0f%% | 13주 안 -20%%↓ %.0f%% -30%%↓ %.0f%% · +20%%↑ %.0f%%" % (q.r4.median(), q.r13.median(), q.r26.median(), q.r52.median(), q.r13.mean(), (q.r13 > 0).mean() * 100, (q.dn13 <= -20).mean() * 100, (q.dn13 <= -30).mean() * 100, (q.up13 >= 20).mean() * 100))
            print("     52주 안에 2번째 옴 %.0f%% (%d건, 중앙 %.0f주 뒤, 그때 가격 중앙 %+.1f%%, 그때 40주선 +150%%↑ %.0f%%) | 2번째 오기 전에 -20%%↓ 겪음 %.0f%%" % (q.two.mean() * 100, len(y), y.wk.median(), y.p2.median(), (y.g2 >= 1.5).mean() * 100, (y.lo <= -20).mean() * 100) if len(y) else "     2번째 없음")
            if len(x): print("     2번째 안 온 %d건: 52주 뒤 중앙 %+.1f%%, 52주 안 -20%%↓ %.0f%% -30%%↓ %.0f%%" % (len(x), x.r52.median(), (x.lo <= -20).mean() * 100, (x.lo <= -30).mean() * 100))
            print("     52주 비교: 첫 번째에 팔기 0%% | 2번째에 팔기(안 오면 52주 보유) 평균 %+.1f 중앙 %+.1f | 계속 보유 평균 %+.1f 중앙 %+.1f 하위10%% %+.0f" % (q.s2.mean(), q.s2.median(), q.r52.mean(), q.r52.median(), q.r52.quantile(.1)))
if __name__ == "__main__": main()
