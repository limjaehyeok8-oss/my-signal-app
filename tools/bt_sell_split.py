# 🔥 주봉 초고점이 뜬 주에 들고 있다면 어떻게 파는 게 나았나 (분할매도 비교). 구글 호출 없음. 정보 제공용
import bt_hot as B
from bt_hot import *
B.features = lambda S, days, **k: {t: [dict(lg=1)] * len(v) for t, v in days.items()}      # 추천 제외 기준은 여기서 안 씀
BK = (("40주선 +60~100%", .6, 1), ("+100~150%", 1, 1.5), ("+150% 이상", 1.5, 99), ("+60% 이상 전체", .6, 99))
NM = ("계속 보유", "다음 주 시가에 전량 매도", "절반 매도(다음 주 시가) · 절반 보유", "90% 매도(다음 주 시가) · 10% 보유", "3분할 매도(1·3·5주 뒤 시가)", "가격 매도(-10%에 절반 · -20%에 나머지)")
def sims(w, i):                                                 # 신호 주 종가 c0 에 들고 있다고 보고, 13주 뒤까지의 최종 값 (c0 = 1). 안 판 몫은 13주 뒤 종가
    ac, ao, al = w["ac"], w["ao"], w["al"]; n = len(ac)
    if i + 13 >= n: return None
    c0 = ac[i]; end = ac[i + 13] / c0; s1 = ao[i + 1] / c0
    p = []
    for lv in (.9, .8):                                         # 처음 그 값 아래로 닿은 주 (갭으로 시가가 더 낮으면 시가에 팔림)
        j = next((j for j in range(i + 1, i + 14) if al[j] <= lv * c0), None); p.append(None if j is None else min(ao[j] / c0, lv))
    pr = .5 * (end if p[0] is None else p[0]) + .5 * (end if p[1] is None else p[1])
    return [end - 1, s1 - 1, .5 * s1 + .5 * end - 1, .9 * s1 + .1 * end - 1, (ao[i + 1] + ao[i + 3] + ao[i + 5]) / 3 / c0 - 1, pr - 1]
def stat(v):
    v = np.array(v) * 100; return "평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% 하위10%% %+4.0f%% 최악 %+4.0f%%" % (v.mean(), np.median(v), (v > 0).mean() * 100, np.percentile(v, 10), v.min())
def show(ev, W):
    for nm, lo, hi in BK:
        R = [sims(W[t], i) for t, i, g in zip(ev.t, ev.i, ev.g) if lo <= g < hi]; R = np.array([r for r in R if r is not None])
        print("\n  ■ %s · %d건%s" % (nm, len(R), warn(len(R))))
        if len(R) < 5: continue
        for k, m in enumerate(NM): print("    %-34s %s | 계속 보유와 차이 %+5.1f%%p" % (m, stat(R[:, k]), (R[:, k] - R[:, 0]).mean() * 100))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🔥 주봉 초고점이 뜬 주에 들고 있었다면, 13주 동안 어떻게 파는 게 나았나"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("신호 = bt_hot.py 와 같음(앱 판정 그대로, 처음 켜진 주). 신호 주 종가에 들고 있다고 보고, 13주 뒤 종가까지의 값 (배당 포함, 매도 비용 안 뺌). 가격 매도는 주간 저가가 -10%·-20%에 닿으면 그 가격(갭이면 시가)에 팖. 못 판 몫은 13주 뒤 종가")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; T = B.table(S); ev = T[T.st]; mid = ev.d.sort_values().iloc[len(ev) // 2]
    print("\n" + "=" * 12, "미국 주식 · 초고점 %d건" % len(ev), "=" * 12); print("\n[전체 기간]"); show(ev, W)
    print("\n[앞 절반(~%s)]" % str(mid)[:7]); show(ev[ev.d < mid], W); print("\n[뒤 절반(%s~)]" % str(mid)[:7]); show(ev[ev.d >= mid], W)
if __name__ == "__main__": main()
