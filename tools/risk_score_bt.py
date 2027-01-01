# 하락 위험 점수 검증: 어떤 조건이 "21거래일(≈30일) 안에 종가 -10%↓"를 실제로 가려내나. 변동성(vol20)을 같이 통제. 정보 제공용
# 로컬: LOCAL=1 python3 tools/risk_score_bt.py
import os, glob, gzip, json, warnings
import numpy as np
warnings.filterwarnings("ignore")
rows = []
for f in glob.glob("/tmp/sd/full/*.json.gz"):
    try: c = json.load(gzip.open(f))["bt"]["series"]["closes"]
    except Exception: continue
    if not c or len(c) < 500 or any(x is None or x <= 0 for x in c): continue
    c = np.array(c, float); n = len(c)
    cs = np.cumsum(np.insert(c, 0, 0)); ma = lambda k, t: (cs[t + 1] - cs[t + 1 - k]) / k
    lr = np.diff(np.log(c))
    for t in range(260, n - 22, 3):
        m200 = ma(200, t); m200b = ma(200, t - 126)
        v20 = lr[t - 20:t].std() * np.sqrt(252)
        hi = c[t - 252:t + 1].max()
        fut = c[t + 1:t + 22].min() / c[t] - 1
        rows.append((c[t] / m200 - 1, c[t] / ma(50, t) - 1, c[t] / c[t - 60] - 1, c[t] / hi - 1, m200 / m200b - 1, v20, fut <= -0.10))
A = np.array(rows, float); y = A[:, 6] > 0
names = ["200일선 이격", "50일선 이격", "60일 수익", "1년 고점 대비", "200일선 6개월 기울기", "변동성(20일)"]
print("표본", len(A), "기본 확률 %.1f%%" % (y.mean() * 100))
def buckets(col, edges, mask=None):
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (A[:, col] >= lo) & (A[:, col] < hi)
        if mask is not None: m &= mask
        out.append("%s~%s n=%d %.0f%%" % (lo, hi, m.sum(), y[m].mean() * 100 if m.sum() > 200 else float("nan")))
    return " | ".join(out)
E = [[-9, -.1, 0, .1, .2, .3, .5, 9], [-9, -.05, 0, .05, .1, .2, .3, 9], [-9, -.2, 0, .2, .5, 1, 9], [-9, -.4, -.25, -.1, -.03, .01], [-9, -.03, 0, .03, .1, .2, 9], [0, .2, .3, .4, .6, 9]]
for i, nm in enumerate(names):
    print("\n[%s]" % nm); print(buckets(i, E[i]))
q = np.quantile(A[:, 5], [1 / 3, 2 / 3]); terc = [A[:, 5] < q[0], (A[:, 5] >= q[0]) & (A[:, 5] < q[1]), A[:, 5] >= q[1]]
for k, tn in enumerate(["변동성 낮은 1/3", "변동성 중간 1/3", "변동성 높은 1/3"]):
    print("\n== %s (기본 %.1f%%)" % (tn, y[terc[k]].mean() * 100))
    for i in (0, 1, 2, 3): print(" ", names[i], buckets(i, E[i], terc[k]))
# 점수 후보: 과열 2개(200일선 +50%↑, 60일 +50%↑) + 50일선 +25%↑ + 변동성 상위
sc = (A[:, 0] >= .5).astype(int) + (A[:, 2] >= .5) + (A[:, 1] >= .25)
print("\n과열 점수(0~3) 별 -10%↓ 비율")
for s in range(4):
    m = sc == s; print(" ", s, "n=%d %.0f%%" % (m.sum(), y[m].mean() * 100 if m.sum() > 100 else float("nan")))

# ===== 2차원 표: 변동성 × 200일선 이격, 앞·뒤 절반 기간으로 안정성 확인 =====
VE = [0, .2, .3, .4, .6, 9]; GE = [-9, -.1, 0, .2, .4, 9]
half = np.arange(len(A)) < len(A) // 2
print("\n변동성(행) × 200일선 이격(열: <-10% | -10~0 | 0~20 | 20~40 | 40%↑) — 전체 / 앞절반 / 뒤절반")
for a, b in zip(VE[:-1], VE[1:]):
    cells = []
    for lo, hi in zip(GE[:-1], GE[1:]):
        m = (A[:, 5] >= a) & (A[:, 5] < b) & (A[:, 0] >= lo) & (A[:, 0] < hi)
        f = lambda mm: "%2.0f" % (y[mm].mean() * 100) if mm.sum() > 150 else " -"
        cells.append("%s(%s/%s,n%d)" % (f(m), f(m & half), f(m & ~half), m.sum()))
    print("vol %.1f~%.1f: " % (a, b) + "  ".join(cells))
