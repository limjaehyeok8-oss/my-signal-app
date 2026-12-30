# 앱 주봉 차트의 빨간 띠(종가가 40주선 +150% 이상)가 몇 주 이어지나. 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
def bands(G, gap=0):                                           # (시작, 끝) 주. gap주 이하로 끊긴 것은 한 띠로 봄
    q = np.flatnonzero(G >= 1.5); L = []
    for i in q:
        if L and i - L[-1][1] <= gap + 1: L[-1][1] = int(i)
        else: L.append([int(i), int(i)])
    return L
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; gg = lambda w: w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; print("종목 %d개. 빨간 띠 = 주봉 종가가 40주선보다 +150%% 이상. ⚠ 상장폐지 종목 없음" % len(S))
    for gap, nm in ((0, "한 주라도 꺼지면 끝"), (4, "4주 이하로 잠깐 꺼진 것은 이어진 것으로")):
        R = []
        for t, w in W.items():
            G = gg(w); n = len(G); o, h, c = w["ao"], w["ah"], w["ac"]
            for a, b in bands(G, gap):
                if b + 2 + gap >= n: continue                  # 아직 안 끝난 띠는 뺌
                m = o[a+1]; p = a + int(np.argmax(h[a:b+2])); R.append(dict(t=t, d=w["d"][a], new=a == 39, wk=b - a + 1, pk=p - a, up=(h[a+1:b+2].max() / m - 1) * 100, end=(o[b+2] / m - 1) * 100))
        R = pd.DataFrame(R); mid = R.d.median(); print("\n===== %s =====" % nm)
        for x, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("상장 초기(40주선이 생기자마자 빨강) 뺌", R[~R.new])):
            print("  %s %d번 종목 %d | 이어진 기간 중앙 %.0f주 평균 %.1f주 | 1주 %.0f%% 2~3주 %.0f%% 4~8주 %.0f%% 9~16주 %.0f%% 17주~ %.0f%% 최장 %d주 | 켜진 뒤 띠 안 최고가까지 중앙 %.0f주 | 켜진 다음 주 시가보다: 띠 안 최고 중앙 %+.0f%% · 꺼진 다음 주 시가 중앙 %+.0f%% (더 높음 %.0f%%)" % (x, len(q), q.t.nunique(), q.wk.median(), q.wk.mean(), (q.wk == 1).mean() * 100, q.wk.between(2, 3).mean() * 100, q.wk.between(4, 8).mean() * 100, q.wk.between(9, 16).mean() * 100, (q.wk >= 17).mean() * 100, q.wk.max(), q.pk.median(), q.up.median(), q.end.median(), (q.end > 0).mean() * 100))
        print("  이미 k주 이어졌을 때: " + " / ".join("%d주째 %d번 → 다음 주에도 켜짐 %.0f%%, 4주 더 감 %.0f%%, 남은 기간 중앙 %.0f주" % (k, (R.wk >= k).sum(), (R.wk > k).sum() / (R.wk >= k).sum() * 100, (R.wk >= k + 4).sum() / (R.wk >= k).sum() * 100, (R.wk[R.wk >= k] - k).median()) for k in (1, 2, 4, 8, 12) if (R.wk >= k).sum() >= 10))
        for lo, hi in ((1, 1), (2, 3), (4, 8), (9, 999)):
            q = R[R.wk.between(lo, hi)]
            if len(q) >= 8: print("  %d~%d주짜리 %d번: 띠 안 최고 중앙 %+.0f%% · 꺼진 다음 주 시가 중앙 %+.0f%%" % (lo, hi, len(q), q.up.median(), q.end.median()))
    print("\n===== 보내주신 종목 (2024년부터, 한 주라도 꺼지면 끝) =====")
    for t in "MU SNDK LITE 000660.KS SOXL RKLB NTSK".split():
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS])
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60])); continue
        G = gg(w); n = len(G); L = [z for z in bands(G) if w["d"][z[0]].year >= 2024]; print("  [%s] 지금 %+.0f%% · " % (t, G[-1] * 100) + (" / ".join("%s부터 %d주%s%s · 시작 종가 %.0f 띠 안 최고 %.0f 끝 종가 %.0f" % (str(w["d"][a])[:10], b - a + 1, "(아직 켜짐)" if b == n - 1 else "", "(40주선이 생기자마자)" if a == 39 else "", w["c"][a], w["h"][a:b+1].max(), w["c"][b]) for a, b in L) or "없음"))
if __name__ == "__main__": main()
