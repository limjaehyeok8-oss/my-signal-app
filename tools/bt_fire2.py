# 🔥🔥(초고점 2번째 이상) × 상장한 지 얼마나 됐나 · 변동성 · 40주선 +100%↑. PL 같은 종목을 거를 수 있나. 구글 호출 없음. 정보 제공용
import bt_hot as B
from bt_hot import *
from bt_fire import fires
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🔥🔥 × 상장 기간 · 변동성 · 위치. 초고점이 떠 있는 주마다 한 건. 다음 주 시가 매수 가정, 13주 (배당 포함)")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음). 건수만큼 독립은 아님")
    print("상장 기간 = 1994년 이후 새로 상장한 종목만 자료 첫 주부터 셈(그 전 종목은 '오래됨'). 변동성 = 직전 26주 주간 수익률 표준편차 x 연환산(루트 52)")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; F = fires(W); R = []
    for t, w in W.items():
        c = w["ac"]; n = len(c)
        if n < 100: continue
        ipo = w["d"][0] > pd.Timestamp("1994-09-01"); g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; hn, hs = F[t]
        vol = pd.Series(np.r_[np.nan, np.diff(np.log(c))]).rolling(26).std().values * np.sqrt(52)
        for i in range(41, n - 13):
            if np.isnan(g[i]) or np.isnan(vol[i]): continue
            e = w["ao"][i + 1]; R.append(dict(t=t, d=w["d"][i], g=g[i], n=hn[i], s=hs[i], age=(i if ipo else 9999), vol=vol[i], f13=(c[i + 13] / e - 1) * 100, mn=(w["al"][i + 1:i + 14].min() / e - 1) * 100, mx=(w["ah"][i + 1:i + 14].max() / e - 1) * 100))
    D = pd.DataFrame(R); print("종목 %d개 · 주 %d개 · 초고점이 뜬 주 %d건" % (D.t.nunique(), len(D), D.n.notna().sum()))
    def line(nm, q):
        if len(q) < 5: print("     %-34s %6d건 표본 부족" % (nm, len(q))); return
        print("     %-34s %6d건 종목%3d | 13주 뒤 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% | 13주 안 -20%%↓ %3.0f%% -30%%↓ %3.0f%% | +50%%↑ %3.0f%%" % (nm, len(q), q.t.nunique(), q.f13.mean(), q.f13.median(), (q.f13 > 0).mean() * 100, (q.mn <= -20).mean() * 100, (q.mn <= -30).mean() * 100, (q.mx >= 50).mean() * 100))
    hot = D[D.n.notna()]; ff = hot[hot.n >= 2]
    for nm, lo, hi in (("40주선 +60~150%", .6, 1.5), ("40주선 +100% 이상", 1, 99), ("40주선 +60% 이상", .6, 99)):
        print("\n■ %s" % nm); Q = D[(D.g >= lo) & (D.g < hi)]; H = ff[(ff.g >= lo) & (ff.g < hi)]
        line("(비교) 같은 위치 아무 주", Q); line("🔥🔥 2번째 이상 (전부)", H); line("  └ 상장 2년(104주) 안", H[H.age < 104]); line("  └ 상장 2년 넘음·오래됨", H[H.age >= 104])
        line("  └ 변동성 연 100% 이상", H[H.vol >= 1.0]); line("  └ 변동성 연 100% 미만", H[H.vol < 1.0])
        line("(비교) 상장 2년 안 아무 주", Q[Q.age < 104]); line("(비교) 변동성 연 100%↑ 아무 주", Q[Q.vol >= 1.0])
main()
