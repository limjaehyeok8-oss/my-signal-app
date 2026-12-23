# 비슷한 모양 예측이 실제로 맞는지 검증 (시간 순서 지킴: 테스트 시점 이전에 결과가 끝난 사례만 이웃으로 사용)
import json, numpy as np
lib = json.load(open("data/analog_lib.py.txt"))
R = np.array(lib["rows"], float); T = R[:, 0].astype(int); YM = R[:, 1].astype(int); X = R[:, 2:14]; F = R[:, 14:] / 1000
mu = np.array(lib["mu"]); sd = np.array(lib["sd"]); W = np.array([.6]*8 + [1.5]*4)
mo = (YM // 100) * 12 + YM % 100
Z = (X - 0) / sd
test = np.where(YM >= 201501)[0]; rng = np.random.default_rng(1)
test = rng.choice(test, min(4000, len(test)), replace=False)
K = 40; res = []
for q in test:
    ok = np.where(mo <= mo[q] - 7)[0]                       # 26주(≈6개월) 뒤 결과가 테스트 시점 전에 끝난 사례만
    if len(ok) < 500: continue
    d = (W * ((X[ok] - X[q]) / sd) ** 2).sum(1); ordr = ok[np.argsort(d)]
    pick = []; 
    for j in ordr[:600]:
        if any(T[j] == T[p] and abs(mo[j] - mo[p]) < 4 for p in pick): continue
        pick.append(j)
        if len(pick) >= K: break
    Fp = F[pick]
    res.append(dict(q=q, up4=(Fp[:, 1] > 0).mean(), up12=(Fp[:, 5] > 0).mean(), up26=(Fp[:, 12] > 0).mean(),
                    m4=np.median(Fp[:, 1]), m12=np.median(Fp[:, 5]), m26=np.median(Fp[:, 12]),
                    p10=np.percentile(Fp[:, 12], 10), p90=np.percentile(Fp[:, 12], 90),
                    dip=(Fp.min(1) <= -0.1).mean(),
                    a4=F[q, 1], a12=F[q, 5], a26=F[q, 12], adip=float(F[q].min() <= -0.1)))
import pandas as pd
D = pd.DataFrame(res); print(f"검증 {len(D)}건 · 2015년 이후 시점 · 이웃 {K}개\n")
for h, nm in [(4, "4주"), (12, "12주"), (26, "26주")]:
    a, u, m = D[f"a{h}"], D[f"up{h}"], D[f"m{h}"]
    print(f"■ {nm} 뒤 | 전체 평균 오른 비율 {(a>0).mean()*100:.1f}% 중앙 {a.median()*100:.1f}% | 예측 중앙값과 실제의 순위상관 {m.corr(a, method='spearman'):.3f}")
    D["_b"] = pd.cut(u, [-.01, .4, .5, .6, .7, 1.01], labels=["예측 40%↓", "40~50", "50~60", "60~70", "70%↑"])
    for k, g in D.groupby("_b", observed=True): print(f"    {k:10s} n={len(g):4d} | 실제 오른 비율 {(g[f'a{h}']>0).mean()*100:4.1f}% 실제 중앙 {g[f'a{h}'].median()*100:5.1f}%")
print(f"\n■ 26주 범위 적중: 실제가 예측 하위10%보다 낮았던 비율 {(D.a26 < D.p10).mean()*100:.1f}% (이상적 10%) · 상위10%보다 높았던 비율 {(D.a26 > D.p90).mean()*100:.1f}% (이상적 10%)")
D["_d"] = pd.cut(D.dip, [-.01, .2, .4, .6, 1.01], labels=["예측 20%↓", "20~40", "40~60", "60%↑"])
print(f"\n■ 중간에 -10% 이하 찍을 확률 | 전체 실제 {D.adip.mean()*100:.1f}%")
for k, g in D.groupby("_d", observed=True): print(f"    {k:10s} n={len(g):4d} | 실제 {g.adip.mean()*100:4.1f}%")
D["yr"] = YM[D.q.values] // 100
print("\n■ 연도별 26주 순위상관")
for y, g in D.groupby("yr"): print(f"    {y} n={len(g):4d} | {g.m26.corr(g.a26, method='spearman'):.3f}")
