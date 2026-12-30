# 앱 주봉 차트에 보이는 RSI(14)로 큰 덩어리를 셈 (봉우리 73 이상, 10 내려오면 끝). 앱 안내 숫자용: 40주선 거리별 + 몇 번째인지. 구글 호출 없음
from bt_rsi3big import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; BK = ((-999, 30), (30, 60), (60, 100), (100, 150), (150, 9999))
    print("앱과 같은 주봉 RSI(14) 큰 덩어리. 종목 %d개. 덩어리가 끝난 다음 주 시가 기준. ⚠ 상장폐지 종목 없음" % len(W))
    def ln(nm, q):
        if len(q) < 10: print("   %-14s %5d건 표본 부족" % (nm, len(q))); return
        print("   %-14s %5d건 종목 %3d | 꼭대기에서 1년 안 -30%%↓ %.0f%% | 끝난 뒤 가격에서 -20%%↓ %.0f%% -30%%↓ %.0f%% | 새 고점 %.0f%% | 1년 뒤 오른 비율 %.0f%% 중앙 %+.0f%%" % (nm, len(q), q.t.nunique(), (q.t52 <= -30).mean() * 100, (q.m52 <= -20).mean() * 100, (q.m52 <= -30).mean() * 100, q.np.mean() * 100, (q.r52 > 0).mean() * 100, q.r52.median()))
    for big in (73, 80):
        R = []
        for t, w in W.items():
            n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
            for z in humps(r, h, big=big):
                s = z["e"] + 1; g = G[z["a"]:z["e"]+1]
                if s + 52 > n or np.isnan(g).all(): continue
                R.append(dict(t=t, d=w["d"][z["e"]], k=z["k"], g=np.nanmax(g) * 100, r52=(c[s+51] / o[s] - 1) * 100, m52=(l[s:s+52].min() / o[s] - 1) * 100, t52=(l[z["e"]:s+52].min() / z["top"] - 1) * 100, np=h[s:s+52].max() > z["top"]))
        R = pd.DataFrame(R); mid = R.d.median(); print("\n===== 봉우리 %d 이상 =====" % big)
        for lo, hi in ((-999, 9999),) + BK:
            q = R[(R.g >= lo) & (R.g < hi)]; print("  ■ 40주선 %s~%s%%" % (lo, hi)); ln("모두", q); ln("앞 절반", q[q.d < mid]); ln("뒤 절반", q[q.d >= mid])
            for a, b, x in ((1, 1, "1번째"), (2, 2, "2번째"), (3, 3, "3번째"), (4, 99, "4번째 이상")): ln(x, q[(q.k >= a) & (q.k <= b)])
    print("\n===== 보내주신 종목 =====")
    for t in "MU SNDK LITE 000660.KS SOXL RKLB NTSK".split():
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS])
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60])); continue
        r = rs(w["ac"], 14); n = len(r); print("  [%s] 지금 RSI %.0f · " % (t, r[-1]) + " / ".join("%s RSI %.0f %d번째 그 뒤 최고 %+.0f%% 최저 %+.0f%%" % (str(w["d"][z["p"]])[:10], r[z["p"]], z["k"], (w["ah"][z["e"]:].max() / z["top"] - 1) * 100, (w["al"][z["e"]:].min() / z["top"] - 1) * 100) for z in humps(r, w["ah"]) if z["p"] >= n - 75))
if __name__ == "__main__": main()
