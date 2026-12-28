# 매수 신호 × 월봉·주봉 하이킨아시 상태. 정보 제공용
from bt_c_lib import *
head("#1 매수 신호 × 월봉·주봉 상태 (앱 추천과 같은 계산: 그날까지의 이번 달·이번 주 봉 포함)"); D = load()
for nm in MAIN:
    m, S = D["G"][nm]; E, _, F = events(m, S, D["REG"], feat=True); E = [q for q in E if q.get("mb") is not None and "wk" in q]; title(nm, S, E)
    groups(E, [("월 양봉·주 양봉", lambda q: not q["mb"] and q["wk"]), ("월 양봉·주 음봉", lambda q: not q["mb"] and not q["wk"]), ("월 음봉·주 양봉", lambda q: q["mb"] and q["wk"]), ("월 음봉·주 음봉", lambda q: q["mb"] and not q["wk"])])
    diff(E, lambda q: q["mb"], lambda q: not q["mb"], "월봉 음봉 - 월봉 양봉")
    block(E, [("막기 전", lambda q: True), ("월 음봉 막음", lambda q: not q["mb"]), ("(막힌 신호만)", lambda q: q["mb"]), ("월·주 다 양봉만", lambda q: not q["mb"] and q["wk"])], F)
