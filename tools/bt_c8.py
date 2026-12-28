# 추천 기준(점수·손익비) 숫자 비교. 정보 제공용
from bt_c_lib import *
head("#8 추천 기준 점수 × 손익비 (앱 서버의 추천 코드를 과거 날짜에 그대로 돌림)"); D = load()
print("'실제 추천' = 앱 매수 추천의 다른 조건(잡주·횡보·주봉 음봉·월봉 음봉 아님, 중기·장기 상승, 200일선 위, 저점 상승, 박스폭 50%↑, 낙폭 40% 미만)도 다 맞는 것")
def ok(q):
    t = (q.get("trs") or "").split("|")
    if q["jk"] or q["side"] or not q["wk"] or q["mb"] == 1 or q["a200"] == 0 or q["hl"] == 0 or (q["bw"] is not None and q["bw"] < 50) or q["d52"] >= 40: return False
    return t == [""] or (len(t) > 1 and t[1] == "상승" and (len(t) < 3 or t[2] in ("상승", "")) and t[0] != "하락")
def line(v):
    r = np.array([q["f"][30][0] for q in v]) if v else np.array([]); return (len(r), r.mean(), (r > 0).mean() * 100, (r <= -10).mean() * 100) if len(r) else (0, 0, 0, 0)
for nm in MAIN:
    m, S = D["G"][nm]; E, _, F = events(m, S, D["REG"], feat=True); n0 = len(E); E = [q for q in E if "sc" in q and q.get("today") and 30 in q["f"]]; title(nm, S, E); print("앱 추천 코드가 처음부터 뺀 신호(장기 횡보·3달러 미만 등): %d건" % (n0 - len(E)))
    for lab, V in (("모든 매수 신호", E), ("실제 추천", [q for q in E if ok(q)])):
        hs = halves(V); print("\n-- %s %d건 · 30거래일 뒤 · 기간 나눔: %s" % (lab, len(V), " / ".join(h[0] for h in hs[1:]))); T = {}
        for s in (2, 3, 4, 5):
            for rr in (1, 1.5, 2, 3):
                g = [q for q in V if q["sc"] >= s and q["rr"] >= rr]; w = [line([q for q in g if h[1](q)]) for h in hs]
                if len(w) < 3: continue
                T[(s, rr)] = w; a, x, y = w; base = [line([q for q in V if h[1](q)])[1] for h in hs]; flag = "⚠ 표본 부족 " if min(x[0], y[0]) < 30 else ""
                if min(x[0], y[0]) >= 30 and ((x[1] - base[1]) * (y[1] - base[2]) < 0 or abs(x[1] - y[1]) > 3): flag += "⚠ 앞뒤 결과 다름"
                print("  점수 %d↑ 손익비 %-3s↑%s %5d건 | 평균 %+5.2f%% | 오름 %3.0f%% | -10%%↓ %4.1f%% | 앞 %5d건 %+5.2f%% -10%%↓ %4.1f%% | 뒤 %5d건 %+5.2f%% -10%%↓ %4.1f%% %s" % (s, rr, " ★지금" if (s, rr) == (3, 2) else "      ", *a, x[0], x[1], x[3], y[0], y[1], y[3], flag))
        z = [k for k in T if T[k][1][0] >= 30]
        if z:
            top = max(z, key=lambda k: T[k][1][1]); rank = sorted(z, key=lambda k: -T[k][2][1]); al = [line([q for q in V if h[1](q)]) for h in hs]
            print("  과적합 확인: 앞 절반 1등 = 점수 %d↑·손익비 %s↑ (앞 %+.2f%%) → 뒤 절반 %+.2f%% (%d건), 뒤 절반 순위 %d/%d%s" % (*top, T[top][1][1], T[top][2][1], T[top][2][0], rank.index(top) + 1, len(z), warn(T[top][2][0])))
            print("  기준 없이 전부: 앞 %+.2f%% / 뒤 %+.2f%%   지금 기준: 앞 %+.2f%% / 뒤 %+.2f%%" % (al[1][1], al[2][1], T[(3, 2)][1][1], T[(3, 2)][2][1]))
