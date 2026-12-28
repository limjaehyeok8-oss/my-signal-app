# 신호로 산 뒤 파는 방법 3가지. 정보 제공용
from bt_c_lib import *
head("#7 매도 신호에 바로 팔기(A) vs 손절선까지 보유(B) vs 섞기(C)"); D = load()
print("손절선 = 산 가격 대비 채권·금리 -3%, 그 외 -10%. 장중에 닿으면 그 값에, 시가가 이미 더 낮으면 시가에 팖. 매도 신호는 다음 날 시가에 팖.")
print("C의 '신호 2번 연속' = 매수 전환 없이 매도 전환이 두 번 나온 것. B는 손절에 안 닿으면 끝까지 들고 있어서, 아직 안 판 것은 지금 가격으로 계산함. 팔기 전에 뜬 새 매수 신호는 안 삼.")
def sim(x, stop, how):
    o, h, l, c, a = [x[k].values.astype(float) for k in COLS[:5]]; f = a / c; n = len(c); O, L, C = o * f, l * f, a; be, se = flags(o, h, l, c); out = []; i = 252
    while i < n - 1:
        if not be[i]: i += 1; continue
        e = i + 1; px = O[e]; line = px * (1 - stop / 100); cnt = 0; j = e; end = None; r = []; prev = px
        while j < n:
            if how != "A" and L[j] <= line: end = (min(O[j], line), "손절"); r.append(end[0] / prev - 1); break
            r.append(C[j] / prev - 1); prev = C[j]
            if be[j]: cnt = 0
            if se[j]: cnt += 1
            if se[j] and (how == "A" or (how == "C" and cnt >= 2)) and j + 1 < n: j += 1; end = (O[j], "신호"); r.append(O[j] / prev - 1); break
            j += 1
        last = min(j, n - 1); r[0] -= FEE / 100
        out.append(dict(d=x.index[i], r=((end[0] if end else C[-1]) / px - 1) * 100 - FEE, hd=last - e + 1, why=end[1] if end else "보유중", cv=(x.index[e:e+len(r)], np.array(r)))); i = max(last, i + 1)
    return out
for nm in ("한국 채권·금리 ETF", "한국 ETF", "미국 대형주", "미국 아무 종목(추첨)"):
    m, S = D["G"][nm]; stop = 3 if "채권" in nm else 10; R = {k: [q for x in S.values() for q in sim(x, stop, k)] for k in "ABC"}; F = [x.index[min(252, len(x) - 1)] for x in S.values()]
    print("\n" + "=" * 10, nm, "· 종목 %d개 · 손절선 -%d%%" % (len(S), stop), "=" * 10); hs = halves(R["A"])
    for pn, pf in hs:
        for k, w in (("A", "신호에 매도"), ("B", "손절선까지"), ("C", "섞기")):
            v = [q for q in R[k] if pf(q)]
            if not v: print("  %-18s %s 0건" % (pn, k)); continue
            r = np.array([q["r"] for q in v]); p = port([q["cv"] for q in v], F); why = lambda s: sum(q["why"] == s for q in v) / len(v) * 100
            print("  %-18s %s %-6s %6d번 | 평균 %+6.2f%% 중앙 %+6.2f%% | 승률 %2.0f%% | 보유 %4.0f일 | -10%%↓ %4.1f%% | 최악 %+.0f%% | 손절 %2.0f%% 보유중 %2.0f%% | 계좌 연 %+.1f%% 최대낙폭 %.0f%% 투자비중 %.0f%%%s" % (pn, k, w, len(r), r.mean(), np.median(r), (r > 0).mean() * 100, np.mean([q["hd"] for q in v]), (r <= -10).mean() * 100, r.min(), why("손절"), why("보유중"), *p, warn(len(r))))
