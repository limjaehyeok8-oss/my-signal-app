# 과열 진행 중(주봉 RSI(14) 73 이상)에 40주선 +X%를 처음 넘은 주: 다음 주 시가에 바로 팔기 vs 기다리기. 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}; R = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); r = rs(w["ac"], 14); G = (w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1) * 100; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
        for z in humps(r, h):
            for X in (60, 100, 150):
                q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= X]
                if not q or q[0] + 53 > n or z["e"] + 1 >= n: continue
                s = q[0] + 1; e = o[s]; v = dict(X=X, t=t, d=w["d"][q[0]], wk=z["e"] + 1 - s, brk=(o[z["e"]+1] / e - 1) * 100 if z["e"] + 1 > s else 0.)
                for p in (20, 30):                                 # 그 뒤 최고 종가에서 p% 내려온 주말을 보고 다음 주 시가 매도, 1년 안에 안 걸리면 1년 뒤 종가
                    m = c[q[0]]; u = c[s+51]
                    for i in range(s, s + 51):
                        m = max(m, c[i])
                        if c[i] <= m * (1 - p / 100): u = o[i+1]; break
                    v["tr%d" % p] = (u / e - 1) * 100
                v.update(r13=(c[s+12] / e - 1) * 100, r26=(c[s+25] / e - 1) * 100, r52=(c[s+51] / e - 1) * 100, up=(h[s:s+52].max() / e - 1) * 100, m13=(l[s:s+13].min() / e - 1) * 100, m52=(l[s:s+52].min() / e - 1) * 100); R.append(v)
    R = pd.DataFrame(R); print("종목 %d개. 0%% = 위험 자리에 처음 들어온 다음 주 시가에 바로 판 값. 각 방법이 그보다 얼마나 나았나. 배당 포함, 비용 뺌 안 함. ⚠ 상장폐지 종목 없음(기다린 쪽이 실제보다 좋게 나옴)" % len(S))
    for X in (60, 100, 150):
        A = R[R.X == X]; mid = A.d.median()
        for nm, q in (("모두", A), ("앞 절반", A[A.d < mid]), ("뒤 절반", A[A.d >= mid])):
            if len(q) < 10: print("\n■ +%d%% %s 표본 부족 %d" % (X, nm, len(q))); continue
            print("\n■ 40주선 +%d%% 처음 넘음 · %s %d건 종목 %d | 그 뒤 1년 최고 중앙 %+.0f%% (20%% 넘게 더 오른 적 %.0f%%) | 13주 안 -20%%↓ %.0f%% -30%%↓ %.0f%% | 1년 안 -30%%↓ %.0f%% | 꺾임 확인까지 중앙 %.0f주" % (X, nm, len(q), q.t.nunique(), q.up.median(), (q.up >= 20).mean() * 100, (q.m13 <= -20).mean() * 100, (q.m13 <= -30).mean() * 100, (q.m52 <= -30).mean() * 100, q.wk.median()))
            for k, y in (("brk", "꺾이면 팔기"), ("tr20", "최고 종가 -20%면 팔기"), ("tr30", "최고 종가 -30%면 팔기"), ("r13", "13주 버티기"), ("r26", "26주 버티기"), ("r52", "1년 버티기")):
                g = np.random.default_rng(1); U = [a.values for _, a in q.groupby("t")[k]]; B = [np.concatenate([U[j] for j in g.integers(0, len(U), len(U))]).mean() for _ in range(1000)]
                print("   %-14s 지금 판 것보다 나았던 비율 %2.0f%% | 중앙 %+.0f%% 평균 %+.0f%% (범위 %+.0f~%+.0f) | 나쁜 10%% %+.0f%% 좋은 10%% %+.0f%%" % (y, (q[k] > 0).mean() * 100, q[k].median(), q[k].mean(), *np.percentile(B, [2.5, 97.5]), q[k].quantile(.1), q[k].quantile(.9)))
if __name__ == "__main__": main()
