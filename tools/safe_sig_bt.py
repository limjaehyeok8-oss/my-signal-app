# 매수 신호가 뜬 날을 "지금 사도 되나요" 배지 점수(0~5)로 나눈 성적. 정보 제공용
from bt_c_lib import *
head("매수 신호 × 배지 점수(0~5)"); D = load()
def path(x, i, N=60):                                           # 산 뒤 60거래일 동안 있었던 일 (다음 날 시가에 삼)
    e, hi, lo = x[0][i+1], x[1][i+1:i+N+1] / x[0][i+1] - 1, x[2][i+1:i+N+1] / x[0][i+1] - 1
    u = np.argmax(hi >= .1) if (hi >= .1).any() else 999; d = np.argmax(lo <= -.1) if (lo <= -.1).any() else 999      # 같은 날 둘 다 닿으면 -10%가 먼저였다고 봄
    return (hi.max() * 100, lo.min() * 100, u < d, d <= u and d < 999, u == d == 999, (lo <= -.2).any(), (hi >= .2).any(), e * (1 + lo.min()) < x[2][max(0, i-9):i+1].min())
def detail(S, E, B):
    P = {}
    for t, x in S.items(): f = (x["Adj Close"] / x.Close).values; c = x["Adj Close"].values; s = pd.Series(c); P[t] = (x.Open.values * f, x.High.values * f, x.Low.values * f, c, s.rolling(200).mean().values, c / s.rolling(250, min_periods=60).max().values - 1, {d: k for k, d in enumerate(x.index)})
    for q in E + B: p = P[q["t"]]; i = p[6][q["d"]]; q["scr"] = q["badge"] <= 2 and p[3][i] < p[4][i] and p[5][i] <= -.30; q["p"] = path(p, i) if i + 60 < len(p[3]) else None
    print("\n[위험 구간에서 매수 신호가 뜬 뒤 60거래일 동안 있었던 일]  '화면 같은 상황' = 배지 2점 이하 + 200일선 아래 + 1년 최고 종가에서 30% 이상 하락")
    for pn, pf in halves(E):
        for nm, f, src in (("위험 구간 신호", lambda q: q["badge"] <= 2, E), ("화면 같은 상황", lambda q: q["scr"], E), ("  위험·아무 날", lambda q: q["badge"] <= 2, B), ("  화면·아무 날", lambda q: q["scr"], B), ("5점 신호", lambda q: q["badge"] == 5, E)):
            v = [q["p"] for q in src if pf(q) and f(q) and q["p"]]
            if not v: print("  %-18s %-12s 0건" % (pn, nm)); continue
            m = np.array(v, float).mean(0); print("  %-18s %-12s %6d건 | 도중 최고 평균 %+5.1f%% 최저 평균 %+5.1f%% | +10%% 먼저 %3.0f%% · -10%% 먼저 %3.0f%% · 둘 다 안 닿음 %3.0f%% | -20%%까지 %4.1f%% | +20%%까지 %4.1f%% | 최근 10일 저점 다시 깸 %3.0f%%%s" % (pn, nm, len(v), m[0], m[1], *(m[2:7] * 100), m[7] * 100, warn(len(v))))
    groups([q for q in E if q["scr"]], [("화면 같은 상황", lambda q: True)], [q for q in B if q["scr"]])
for nm in MAIN:
    m, S = D["G"][nm]; E, B, F = events(m, S, D["REG"], base=True); E = [q for q in E if q["badge"] >= 0]; B = [q for q in B if q["badge"] >= 0]; title(nm, S, E)
    groups(E, [("%d점" % s, lambda q, s=s: q["badge"] == s) for s in range(6)] + [("2점 이하", lambda q: q["badge"] <= 2), ("3~4점", lambda q: 3 <= q["badge"] <= 4)], B)
    detail(S, E, B)
    diff(E, lambda q: q["badge"] <= 2, lambda q: q["badge"] == 5, "2점 이하 - 5점")
    block(E, [("막기 전", lambda q: True), ("2점 이하 막음", lambda q: q["badge"] >= 3), ("(막힌 신호만)", lambda q: q["badge"] <= 2), ("5점만 남김", lambda q: q["badge"] == 5)], F)
