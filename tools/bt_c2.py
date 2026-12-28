# 매수 신호 × 52주 고점 대비 낙폭. 정보 제공용
from bt_c_lib import *
head("#2 매수 신호 × 52주 고점 대비 낙폭 (앱과 같이 최근 250일 장중 최고가 기준)"); D = load()
L = [(0, 10), (10, 20), (20, 30), (30, 40), (40, 50), (50, 101)]
for nm in MAIN:
    m, S = D["G"][nm]; E, _, F = events(m, S, D["REG"], feat=True); title(nm, S, E)
    groups(E, [("-50% 이하" if a == 50 else "%s~-%d%%" % ("0" if a == 0 else "-%d" % a, b), lambda q, a=a, b=b: a <= max(q["d52"], 0) < b) for a, b in L])
    for k in (30, 40, 50): diff(E, lambda q: q["d52"] >= k, lambda q: q["d52"] < k, "-%d%% 이상 빠진 것 - 덜 빠진 것" % k)
    block(E, [("막기 전", lambda q: True)] + [x for k in (30, 40, 50) for x in ((("-%d%%부터 막음" % k), lambda q, k=k: q["d52"] < k), ("(막힌 신호만)", lambda q, k=k: q["d52"] >= k))], F)
