# 매수 신호 × 횡보장 판정. 정보 제공용
from bt_c_lib import *
head("#3 매수 신호 × 횡보장 (앱 판정 그대로: ADX 20 미만 · 20일선 평평 · 20일선 3번 이상 교차 중 2개 이상)"); D = load()
print("추세 상승/하락 = 횡보장이 아니면서 20일선이 5일 전보다 오름/내림 (앱 횡보 판정에 쓰는 기울기와 같은 값)")
print("'다른 추천 조건은 다 맞음' = 잡주·주봉 음봉·월봉 음봉 아님, 중기·장기 상승, 200일선 위, 저점 상승, 박스폭 50%↑, 낙폭 40% 미만. 점수·손익비 기준은 안 봄(횡보장은 점수도 깎여서 섞이지 않게)")
def rest(q):
    t = (q.get("trs") or "").split("|")
    if "sc" not in q or q["jk"] or not q["wk"] or q["mb"] == 1 or q["a200"] == 0 or q["hl"] == 0 or (q["bw"] is not None and q["bw"] < 50) or q["d52"] >= 40: return False
    return t == [""] or (len(t) > 1 and t[1] == "상승" and (len(t) < 3 or t[2] in ("상승", "")) and t[0] != "하락")
for nm in MAIN:
    m, S = D["G"][nm]; E, _, F = events(m, S, D["REG"], feat=True, x=1); E = [q for q in E if "side2" in q]; title(nm, S, E)
    groups(E, [("횡보장", lambda q: q["side2"]), ("추세 상승", lambda q: not q["side2"] and q["sl"] > 0), ("추세 하락", lambda q: not q["side2"] and q["sl"] <= 0)])
    diff(E, lambda q: q["side2"], lambda q: not q["side2"], "횡보장 - 횡보장 아님")
    block(E, [("막기 전", lambda q: True), ("횡보장 막음", lambda q: not q["side2"]), ("(막힌 신호만)", lambda q: q["side2"])], F)
    R = [q for q in E if rest(q)]; print("\n-- 다른 추천 조건은 다 맞는 신호 %d건" % len(R)); diff(R, lambda q: q["side2"], lambda q: not q["side2"], "횡보장 - 횡보장 아님 (다른 추천 조건은 다 맞음)")
    block(R, [("막기 전", lambda q: True), ("횡보장 막음(지금)", lambda q: not q["side2"]), ("(막힌 신호만)", lambda q: q["side2"])], F)
