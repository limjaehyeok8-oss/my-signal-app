# 🔥 MU(와 비슷한 반도체·저장장치)에서 주봉 초고점이 고점을 얼마나 잘 찾았나. 앱 판정 코드 그대로(bt_fire.js). 구글 호출 없음. 앱 변경 없음. 정보 제공용
from bt_fire import *
import yfinance as yf
L = "MU NVDA AMD AVGO LRCX AMAT KLAC WDC STX SNDK TSM ASML INTC QCOM MRVL".split()
def rsiw(c): return rsi14(c)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); S = {}
    for t in L:
        x = yf.download(t, start="1994-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); x = x[(x[COLS[:5]] > 0).all(axis=1)][COLS]
        if len(x) > 260: S[t] = x
    W = {t: weekly(x) for t, x in S.items()}; F = fires(W); A = []; TP = []
    for t, w in W.items():
        c, h, l, n = w["ac"], w["ah"], w["al"], len(w["c"]); hn = F[t][0]; g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; r = rsiw(w["c"]); lit = ~np.isnan(hn); prev = -99; fr = []
        for i in range(41, n):
            if not lit[i]: continue
            if i - prev > 5: fr.append(i)
            prev = i
        for i in fr:
            z = min(i + 52, n - 1); full = i + 52 < n; k = i + 1 + int(np.argmax(h[i+1:z+1])) if z > i else i; mx = (max(h[k], h[i]) / c[i] - 1) * 100
            q = dict(t=t, d=str(w["d"][i])[:10], px=w["c"][i], n=int(hn[i]), g=g[i] * 100, rsi=r[i], full=full, up=mx, wk=k - i, dn=(l[k:min(k + 52, n - 1) + 1].min() / h[k] - 1) * 100, y=(c[z] / c[i] - 1) * 100, q13=(c[i+13] / c[i] - 1) * 100 if i + 13 < n else np.nan, m13=(l[i+1:i+14].min() / c[i] - 1) * 100 if i + 13 < n else np.nan); A.append(q)
        for i in range(60, n - 26):                                # 큰 고점: 앞뒤 26주에서 제일 높고 그 뒤 1년 안에 35% 넘게 빠진 주
            if h[i] >= h[i-26:i+27].max() and l[i:i+53].min() / h[i] - 1 <= -.35:
                b = [j for j in range(i - 26, i + 3) if lit[j]]; TP.append(dict(t=t, d=str(w["d"][i])[:10], px=w["h"][i], drop=(l[i:i+53].min() / h[i] - 1) * 100, rsi=r[i-2:i+2].max(), g=g[i] * 100, on=any(i - j <= 4 for j in b), first=(i - b[0]) if b else None))
    A = pd.DataFrame(A); TP = pd.DataFrame(TP); print("🔥 = 주봉 RSI 80↑ + 주봉 고가가 볼린저 상단 이상. 처음 뜬 주만 셈. 수익률은 그 주 종가 기준, 배당 포함. ⚠ 살아남은 회사만")
    w = W["MU"]; c = pd.Series(w["c"]); m = c.rolling(20).mean(); up = m + 2 * c.rolling(20).std(); r = rsiw(w["c"]); hn = F["MU"][0]
    print("\n[MU 지금] %s 주 종가 $%.2f 고가 $%.2f · 주봉 RSI %.1f · 볼린저 상단 $%.2f · 40주선 대비 %+.0f%% · 🔥 %s" % (str(w["d"][-1])[:10], w["c"][-1], w["h"][-1], r[-1], up.iloc[-1], (w["c"][-1] / c.rolling(40).mean().iloc[-1] - 1) * 100, "안 뜸" if np.isnan(hn[-1]) else "%d번째" % hn[-1]))
    print("  최근 12주: " + " | ".join("%s 종가 %.0f RSI %.0f%s" % (str(w["d"][i])[5:10], w["c"][i], r[i], "" if np.isnan(hn[i]) else " 🔥%d" % hn[i]) for i in range(-12, 0)))
    print("\n[MU 과거 🔥 전부]")
    for q in A[A.t == "MU"].to_dict("records"): print("  %s $%.2f %d번째 · 40주선 %+.0f%% RSI %.0f | 1년 안 최고 %+.0f%% (%d주 뒤), 그 꼭대기에서 %.0f%% | 13주 뒤 %+.0f%% (중간 최저 %+.0f%%) | 1년 뒤 %+.0f%%%s" % (q["d"], q["px"], q["n"], q["g"], q["rsi"], q["up"], q["wk"], q["dn"], q["q13"], q["m13"], q["y"], "" if q["full"] else " (1년 안 지남)"))
    print("\n[MU 큰 고점: 그 뒤 1년 안에 35% 넘게 빠진 자리]")
    for q in TP[TP.t == "MU"].to_dict("records"): print("  %s $%.2f 뒤 %.0f%% | 그때 RSI 최고 %.0f 40주선 %+.0f%% | 🔥 %s%s" % (q["d"], q["px"], q["drop"], q["rsi"], q["g"], "꼭대기 4주 안에 켜짐" if q["on"] else "꼭대기 무렵엔 안 켜짐", "" if q["first"] is None or np.isnan(q["first"]) else " (반년 안 첫 🔥는 %d주 전)" % q["first"]))
    def sm(nm, q):
        q = q[q.full]
        if len(q) < 5: print("  %-22s %d건 표본 부족" % (nm, len(q))); return
        print("  %-22s %3d건 | 1년 안 최고 중앙 %+.0f%% (%d주 뒤) | 10%%도 더 못 오름 %.0f%% | 꼭대기 뒤 중앙 %.0f%% | 13주 안 -20%%↓ %.0f%% | 1년 뒤 중앙 %+.0f%% 이익 %.0f%%" % (nm, len(q), q.up.median(), q.wk.median(), (q.up < 10).mean() * 100, q.dn.median(), (q.m13 <= -20).mean() * 100, q.y.median(), (q.y > 0).mean() * 100))
    print("\n[MU와 비슷한 %d종목 합쳐서]" % len(W)); sm("MU만", A[A.t == "MU"]); sm("전체", A)
    for a, b, k in ((-99, 60, "40주선 +60% 미만"), (60, 100, "+60~100%"), (100, 999, "+100% 이상")): sm(k, A[(A.g >= a) & (A.g < b)])
    sm("첫 번째 🔥", A[A.n == 1]); sm("두 번째 이상", A[A.n >= 2]); print("  큰 고점 %d번 중 꼭대기 4주 안에 🔥가 켜져 있던 것 %d번 (%.0f%%), 그때 RSI 70 넘은 것 %.0f%%" % (len(TP), TP.on.sum(), TP.on.mean() * 100, (TP.rsi >= 70).mean() * 100))
    print("\n[종목별 지금] " + " · ".join("%s RSI %.0f 40주선 %+.0f%%%s" % (t, rsiw(w["c"])[-1], (w["c"][-1] / w["c"][-40:].mean() - 1) * 100, "" if np.isnan(F[t][0][-1]) else " 🔥%d" % F[t][0][-1]) for t, w in W.items()))
if __name__ == "__main__": main()
