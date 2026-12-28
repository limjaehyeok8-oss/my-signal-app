# 매수 신호 × 과매수 하락 다이버전스. 정보 제공용
from bt_c_lib import *
head("#4 매수 신호 × 과매수 하락 다이버전스 (앱 AI 점수에서 -1 하는 조건 그대로: 하락 다이버전스 + 일봉 RSI(9) 또는 주봉 RSI(14) 75 초과)"); D = load()
print("점수 = 앱 'AI 지표 점수'. 앱 'AI 추천' 목록은 +3 이상만 넣고, 요약 문구는 +6 이상을 '대부분 상승'이라고 함. 깎기 전 = -1 이 없다고 치고 다시 계산한 점수")
for nm in MAIN:
    m, S = D["G"][nm]; E, _, F = events(m, S, D["REG"], feat=True, x=1); E = [q for q in E if "ai" in q]; title(nm, S, E)
    print("하락 다이버전스 %d건, 그중 과매수까지 겹쳐 -1 된 것 %d건" % (sum(q["dv"] for q in E), sum(q["bd"] for q in E)))
    groups(E, [("있음(-1 조건)", lambda q: q["bd"]), ("없음", lambda q: not q["bd"]), ("다이버만(과매수X)", lambda q: q["dv"] and not q["bd"])])
    diff(E, lambda q: q["bd"], lambda q: not q["bd"], "있음 - 없음")
    diff(E, lambda q: q["bd"], lambda q: not q["dv"] and q["ai"] >= 3, "있음 - 다이버전스 없는 +3점 이상 신호")
    for k in (3, 6):
        print("\n-- 점수 +%d 이상만 살 때" % k); print("  -1 때문에 기준 아래로 떨어진 신호: %d건" % sum(q["ai0"] >= k > q["ai"] for q in E))
        block(E, [("안 깎음", lambda q: q["ai0"] >= k), ("-1 깎음(지금)", lambda q: q["ai"] >= k), ("아예 뺌", lambda q: q["ai"] >= k and not q["bd"]), ("(빠진 신호만)", lambda q: q["ai"] >= k and q["bd"])], F)
