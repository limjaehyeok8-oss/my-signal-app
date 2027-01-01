# 박스권 돌파를 '박스 위치'로 나눠 검증: 1년 고점 대비 어디서 돌파했나 (바닥권 박스 vs 고점권 박스). 같은 위치의 '아무 날'과 비교. 정보 제공용
# 로컬 검증: LOCAL=1 python3 tools/box_low_bt.py
import os, glob, gzip, json, warnings
import numpy as np
warnings.filterwarnings("ignore")
exec(open(os.path.join(os.path.dirname(__file__), "wave3_bt.py")).read().split("def legs(")[0].split("def load_all")[0])  # EXTRA 목록만 재사용


def load_all():
    if os.environ.get("LOCAL"):
        for f in glob.glob("/tmp/sd/full/*.json.gz"):
            try: c = json.load(gzip.open(f))["bt"]["series"]["closes"]
            except Exception: continue
            if not c or len(c) < 400 or any(x is None or x <= 0 for x in c): continue
            c = np.array(c, float); yield c.copy(), c, 2021 + (np.arange(len(c)) * 5 // len(c))
        return
    import yfinance as yf
    T = sorted(set(EXTRA)); print("종목 수", len(T))
    for i in range(0, len(T), 30):
        part = T[i:i + 30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "Close"])
                if len(x) < 1500: continue
                o = x["Open"].values.astype(float); c = x["Close"].values.astype(float)
                if (c <= 0).any() or (o <= 0).any(): continue
                yield o, c, x.index.year.values
            except Exception: continue


BK = [("고점 -10%이내", -.10, 1), ("고점 -10~-30%", -.30, -.10), ("고점 -30~-50%", -.50, -.30), ("고점 -50%↓", -9, -.50)]
def bucket(fh):
    for nm, lo, hi in BK:
        if lo <= fh < hi or (hi == 1 and fh >= lo): return nm
    return BK[-1][0]
H = (20, 60, 120)
BX, BS = {}, {}
nsym = 0
for o, c, yr in load_all():
    nsym += 1; n = len(c)
    if n < 700: continue
    cs = np.concatenate([[0], np.cumsum(c)]); ma = np.full(n, np.nan); ma[199:] = (cs[200:] - cs[:-200]) / 200
    def fwd(j):
        e = o[j + 1]; return [c[j + h] / e - 1 for h in H] + [c[j + 1:j + 21].min() / e - 1]
    for j in range(260, n - 125, 5):
        fh = c[j] / c[j - 250:j + 1].max() - 1
        BS.setdefault(bucket(fh), []).append(fwd(j))
    for K, R in ((60, 0.25), (60, 0.35)):
        last = -99
        for j in range(260, n - 125):
            B = c[j - 3 - K:j - 3]; lo, hi = B.min(), B.max()
            if (hi - lo) / lo > R or c[j - 2:j + 1].max() <= hi or c[j - 3] > hi or j - last < 20: continue
            last = j
            fh = c[j] / c[j - 250:j + 1].max() - 1
            BX.setdefault((K, R, bucket(fh)), []).append((fwd(j), yr[j]))
            if c[j] < ma[j]: BX.setdefault((K, R, "200일선 아래"), []).append((fwd(j), yr[j]))
            else: BX.setdefault((K, R, "200일선 위"), []).append((fwd(j), yr[j]))


def ln(a):
    a = np.array(a)
    if len(a) < 30: return f"n={len(a):5d} (표본 적음)"
    s = f"n={len(a):5d} |"
    for k, h in enumerate(H):
        s += f" {h}일 오른 {np.mean(a[:,k] > 0)*100:3.0f}% 중앙 {np.median(a[:,k])*100:+5.1f}% 평균 {np.mean(a[:,k])*100:+5.1f}% +30%↑ {np.mean(a[:,k] >= .3)*100:3.0f}% |"
    return s + f" 20일안 -10%찍음 {np.mean(a[:,3] <= -.1)*100:3.0f}%"

print(f"종목 {nsym}개 · 박스 = 직전 60일 종가 범위 R 이하, 최근 3일 안에 처음 박스 위 마감 · 다음 날 시가 진입\n")
for K, R in ((60, 0.25), (60, 0.35)):
    print(f"■ 박스 K={K} R={int(R*100)}%")
    for nm, _, _ in BK:
        print(f"  {nm:10s} 돌파:", ln([x[0] for x in BX.get((K, R, nm), [])]))
        print(f"  {nm:10s} 아무 날:", ln(BS.get(nm, [])))
    for g in ("200일선 위", "200일선 아래"):
        print(f"  {g:10s} 돌파:", ln([x[0] for x in BX.get((K, R, g), [])]))
    L = BX.get((K, R, BK[-2][0]), []) + BX.get((K, R, BK[-1][0]), [])
    print("  [고점 -30%↓ 돌파 시대별]")
    for nm, lo, hi in (("~2009", 0, 2010), ("2010~2019", 2010, 2020), ("2020~", 2020, 3000)):
        print(f"     {nm:10s}", ln([x[0] for x in L if lo <= x[1] < hi]))
    print()
