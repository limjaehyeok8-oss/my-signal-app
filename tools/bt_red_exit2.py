# 40주선 +150% 빨강이 사라진 뒤 몇 주가 지나야 보통 주와 같아지나. 구글 호출 없음. 정보 제공용
import bt_hot as B
from bt_hot import *
SS = (0, 2, 4, 8, 13, 26)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("빨강(40주선 +150%)이 사라진 뒤 N주가 지난 주에 샀다면 (다음 주 시가 매수, 13주 성적). N주 동안 다시 켜지지 않은 것만")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    R = {s: [] for s in SS}; base = []
    for t, x in S.items():
        w = weekly(x); c = w["ac"]; n = len(c)
        if n < 80: continue
        g = c / pd.Series(c).rolling(40).mean().values - 1
        def fw(j): e = w["ao"][j + 1]; return ((c[j + 13] / e - 1) * 100, (w["al"][j + 1:j + 14].min() / e - 1) * 100)
        for i in range(41, n - 40):
            if g[i - 1] >= 1.5 and g[i] < 1.5:
                for s in SS:
                    if i + s < n - 14 and (g[i:i + s + 1] < 1.5).all(): R[s].append(fw(i + s))
        base += [fw(j) for j in range(41, n - 14, 5) if g[j] < 1.5]
    def line(nm, v):
        v = np.array(v); print("  %-20s %5d건 | 13주 뒤 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% | 13주 안 -20%%↓ %3.0f%% -30%%↓ %3.0f%%" % (nm, len(v), v[:, 0].mean(), np.median(v[:, 0]), (v[:, 0] > 0).mean() * 100, (v[:, 1] <= -20).mean() * 100, (v[:, 1] <= -30).mean() * 100))
    print()
    for s in SS:
        if len(R[s]) >= 5: line("사라지고 %d주 뒤" % s, R[s])
    line("(비교) 아무 주", base)
if __name__ == "__main__": main()
