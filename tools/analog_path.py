# 예측 미래 선(이웃 중앙값 경로)이 실제 경로와 얼마나 맞는지 (시간순서 지킴)
import json, numpy as np
lib = json.load(open("data/analog_lib.py.txt"))
R = np.array(lib["rows"], float); T = R[:, 0].astype(int); YM = R[:, 1].astype(int); X = R[:, 2:14]; F = R[:, 14:] / 1000
sd = np.array(lib["sd"]); W = np.array([.6]*8 + [1.5]*4); mo = (YM // 100) * 12 + YM % 100
fk = lib["fk"]; test = np.where(YM >= 201501)[0]; rng = np.random.default_rng(2)
test = rng.choice(test, min(4000, len(test)), replace=False)
P = []; A = []; Q25 = []; Q75 = []; G = []
for q in test:
    ok = np.where(mo <= mo[q] - 7)[0]
    if len(ok) < 500: continue
    d = (W * ((X[ok] - X[q]) / sd) ** 2).sum(1); ordr = ok[np.argsort(d)]; pick = []
    for j in ordr[:600]:
        if any(T[j] == T[p] and abs(mo[j] - mo[p]) < 4 for p in pick): continue
        pick.append(j)
        if len(pick) >= 40: break
    Fp = F[pick]; P.append(np.median(Fp, 0)); Q25.append(np.percentile(Fp, 25, 0)); Q75.append(np.percentile(Fp, 75, 0)); A.append(F[q])
    ok2 = np.where(mo <= mo[q] - 7)[0]; G.append(np.median(F[ok2], 0))      # 기준선: 그때까지 전체 중앙값 경로(=그냥 평균적으로 오른다)
P, A, Q25, Q75, G = map(np.array, (P, A, Q25, Q75, G))
print(f"검증 {len(A)}건 · 2015년 이후 · 이웃 40개 · 예측선 = 이웃 40개의 중앙값 경로\n")
print("주  | 예측선 평균오차 | '그냥 평균 상승' 기준 오차 | '그대로(0%)' 기준 오차 | 방향 적중 | 25~75% 안에 든 비율(이상 50)")
for k in [1, 3, 5, 8, 12]:
    a, p, g = A[:, k], P[:, k], G[:, k]
    print(f"{fk[k]:2d}주 | {np.abs(a-p).mean()*100:5.1f}%p | {np.abs(a-g).mean()*100:5.1f}%p | {np.abs(a).mean()*100:5.1f}%p | {((a>0)==(p>0)).mean()*100:4.1f}% (그냥 '오른다' 찍으면 {(a>0).mean()*100:4.1f}%) | {((a>=Q25[:,k])&(a<=Q75[:,k])).mean()*100:4.1f}%")
print("\n경로 전체(13개 시점) 평균오차: 예측선 %.1f%%p / 평균상승 기준 %.1f%%p / 0%% 기준 %.1f%%p" % (np.abs(A-P).mean()*100, np.abs(A-G).mean()*100, np.abs(A).mean()*100))
b = np.abs(A-P).mean(1) < np.abs(A-G).mean(1); print("사례별로 예측선이 '평균상승 기준'보다 실제에 더 가까웠던 비율: %.1f%%" % (b.mean()*100))
for k in [5, 12]:
    pk = P[:, k]; qs = np.quantile(pk, [0, .2, .4, .6, .8, 1])
    print(f"\n{fk[k]}주 뒤: 예측선 높이 5등분별 실제 중앙")
    for i in range(5):
        m = (pk >= qs[i]) & (pk <= qs[i+1]); print(f"   예측 {pk[m].mean()*100:+5.1f}% → 실제 중앙 {np.median(A[m,k])*100:+5.1f}% · 오른 비율 {(A[m,k]>0).mean()*100:4.1f}%")
