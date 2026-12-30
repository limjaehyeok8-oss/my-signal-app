# 주봉 RSI(14)가 70을 넘으면 다음 주 시가에 사서 들고, 70 아래로 내려오면 다음 주 시가에 팔기. 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
COST = .25                                                      # 한 번 사고파는 비용 %
def trades(r, o):                                               # (넘은 주, 산 주, 판 주). 아직 안 끝난 것은 뺌
    T = []; b = None
    for i in range(1, len(r)):
        if np.isnan(r[i-1]): continue
        if b is None and r[i] >= 70 and r[i-1] < 70: b = i
        elif b is not None and r[i] < 70:
            if i + 1 < len(o): T.append((b, b + 1, i + 1))
            b = None
    return T
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}; R = []; V = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    def run(t, w):
        r = rs(w["ac"], 14); G = (w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1) * 100; o, h, l = w["ao"], w["ah"], w["al"]; Q = []
        for q, s, e in trades(r, o):
            if np.isnan(G[q]): continue
            m = e - s; b = (o[m:] / o[:-m] - 1).mean() * 100; Q.append(dict(t=t, d=w["d"][q], s=w["d"][s], e=w["d"][e], wk=m, g=G[q], mg=np.nanmax(G[q:e]), p=(o[e] / o[s] - 1) * 100 - COST, up=(h[s:e].max() / o[s] - 1) * 100, dn=(l[s:e].min() / o[s] - 1) * 100, give=(o[e] / h[q:e].max() - 1) * 100, base=b))
        return Q
    for t, x in S.items():
        w = weekly(x); Q = run(t, w); R += Q
        if Q and len(w["c"]) > 104: y = (len(w["c"]) - 41) / 52; V.append(dict(t=t, rule=(np.prod([1 + z["p"] / 100 for z in Q]) ** (1 / y) - 1) * 100, hold=((w["ac"][-1] / w["ao"][40]) ** (1 / y) - 1) * 100, inn=sum(z["wk"] for z in Q) / (y * 52) * 100))
    R = pd.DataFrame(R); V = pd.DataFrame(V); mid = R.d.median(); g0 = np.random.default_rng(1)
    print("종목 %d개. 주봉 RSI(14) 70 넘은 다음 주 시가 매수, 70 아래로 내려온 다음 주 시가 매도. 비용 %.2f%% 뺌, 배당 포함. '보통 때' = 같은 종목을 아무 때나 사서 같은 기간 들고 있었을 때 평균. ⚠ 상장폐지 종목 없음" % (len(S), COST))
    def ln(nm, q):
        if len(q) < 10: print("   %-26s %d건 표본 부족" % (nm, len(q))); return
        U = [(a.p - a.base).values for _, a in q.groupby("t")]; B = [np.concatenate([U[j] for j in g0.integers(0, len(U), len(U))]).mean() for _ in range(1000)]; lo, hi = np.percentile(B, [2.5, 97.5])
        print("   %-26s %5d건 종목 %3d | 이익 %2.0f%% 중앙 %+.1f%% 평균 %+.1f%% | 번 때 %+.0f%% 잃은 때 %+.0f%% | 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%% 최악 %+.0f%% | 들고 있던 기간 중앙 %.0f주 · 3주 이하 %.0f%% | 최고가에서 내준 폭 중앙 %+.0f%% | 보통 때 평균 %+.1f%% → 차이 %+.1f (%+.1f~%+.1f) %s" % (nm, len(q), q.t.nunique(), (q.p > 0).mean() * 100, q.p.median(), q.p.mean(), q.p[q.p > 0].mean(), q.p[q.p <= 0].mean(), q.p.quantile(.1), q.p.quantile(.9), q.p.min(), q.wk.median(), (q.wk <= 3).mean() * 100, q.give.median(), q.base.mean(), (q.p - q.base).mean(), lo, hi, "뚜렷" if lo > 0 or hi < 0 else "우연일 수 있음"))
    print("\n[전부]"); ln("모두", R); ln("앞 절반", R[R.d < mid]); ln("뒤 절반", R[R.d >= mid])
    print("\n[넘을 때 40주선보다 얼마나 위였나]")
    for lo, hi in ((-999, 15), (15, 30), (30, 60), (60, 100), (100, 9999)): ln("%s~%s%%" % (lo, hi), R[(R.g >= lo) & (R.g < hi)])
    print("\n[들고 있던 기간]")
    for lo, hi in ((1, 1), (2, 3), (4, 8), (9, 16), (17, 999)): ln("%d~%d주" % (lo, hi), R[(R.wk >= lo) & (R.wk <= hi)])
    q = R.sort_values("p", ascending=False); print("\n전체 수익 합에서 가장 잘된 5%%(%d건)가 차지하는 몫 %.0f%%" % (len(q) // 20, q.p[:len(q) // 20].sum() / q.p.sum() * 100))
    print("\n[종목마다 규칙만 따랐을 때 vs 그냥 들고 있었을 때] 종목 %d개 · 연 수익 중앙: 규칙 %+.1f%% · 그냥 보유 %+.1f%% · 규칙이 나았던 종목 %.0f%% · 규칙이 주식을 들고 있던 시간 중앙 %.0f%%" % (len(V), V.rule.median(), V.hold.median(), (V.rule > V.hold).mean() * 100, V.inn.median()))
    print("\n[보내주신 종목 · 2025년부터]")
    for t in "MU SNDK LITE 000660.KS SOXL RKLB NTSK".split():
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS])
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60])); continue
        r = rs(w["ac"], 14); Q = [z for z in run(t, w) if z["s"].year >= 2025]; print("  [%s] 지금 RSI %.0f · " % (t, r[-1]) + (" / ".join("%s~%s %+.0f%% (중간 최고 %+.0f%%)" % (str(z["s"])[2:10], str(z["e"])[2:10], z["p"], z["up"]) for z in Q) or "끝난 거래 없음"))
if __name__ == "__main__": main()
