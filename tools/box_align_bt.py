# 박스권 돌파 + 정배열(종가>20>60>120일선) 검증. 같은 정배열인 '아무 날'과 비교. 정보 제공용
# 로컬 검증: LOCAL=1 python3 tools/box_align_bt.py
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


H = (20, 60, 120)
G, BS = {}, {}
nsym = 0
for o, c, yr in load_all():
    nsym += 1; n = len(c)
    if n < 700: continue
    cs = np.concatenate([[0], np.cumsum(c)])
    def MA(k):
        m = np.full(n, np.nan); m[k - 1:] = (cs[k:] - cs[:-k]) / k; return m
    m20, m60, m120, m200 = MA(20), MA(60), MA(120), MA(200)
    al = (c > m20) & (m20 > m60) & (m60 > m120)
    def fwd(j):
        e = o[j + 1]; return [c[j + h] / e - 1 for h in H] + [c[j + 1:j + 21].min() / e - 1]
    for j in range(260, n - 125, 5):
        BS.setdefault("아무 날", []).append(fwd(j))
        if al[j]: BS.setdefault("아무 날 · 정배열", []).append(fwd(j))
    K, R = 60, 0.35
    last = -99
    for j in range(260, n - 125):
        B = c[j - 3 - K:j - 3]; lo, hi = B.min(), B.max()
        if (hi - lo) / lo > R or c[j - 2:j + 1].max() <= hi or c[j - 3] > hi or j - last < 20: continue
        last = j; r = (fwd(j), yr[j])
        G.setdefault("돌파 전체", []).append(r)
        if al[j]:
            G.setdefault("돌파 + 정배열", []).append(r)
            if c[j] > m200[j] and m60[j] > m60[j - 20]: G.setdefault("돌파 + 정배열 + 200일선 위 + 60일선 상승", []).append(r)
            if (~al[j - 15:j - 5]).any(): G.setdefault("돌파 + 정배열 (최근 15일 안에 새로 된 것)", []).append(r)
            else: G.setdefault("돌파 + 정배열 (이미 오래된 것)", []).append(r)
        else: G.setdefault("돌파 + 정배열 아님", []).append(r)


def ln(a):
    a = np.array(a)
    if len(a) < 30: return f"n={len(a):5d} (표본 적음)"
    s = f"n={len(a):5d} |"
    for k, h in enumerate(H):
        s += f" {h}일 오른 {np.mean(a[:,k] > 0)*100:3.0f}% 중앙 {np.median(a[:,k])*100:+5.1f}% 평균 {np.mean(a[:,k])*100:+5.1f}% |"
    return s + f" 20일안 -10%찍음 {np.mean(a[:,3] <= -.1)*100:3.0f}% -20%↓(120일) {np.mean(a[:,2] <= -.2)*100:3.0f}%"

print(f"종목 {nsym}개 · 박스 = 직전 60일 종가 범위 35% 이하, 최근 3일 안에 처음 박스 위 마감 · 정배열 = 종가>20일선>60일선>120일선 · 다음 날 시가 진입\n")
for k in ("아무 날", "아무 날 · 정배열"):
    print(f"  {k:42s}", ln(BS.get(k, [])))
print()
for k, v in G.items():
    print(f"  {k:42s}", ln([x[0] for x in v]))
for key in ("돌파 + 정배열", "돌파 + 정배열 (최근 15일 안에 새로 된 것)"):
    print(f"\n[{key} 시대별]")
    for nm, lo, hi in (("~2009", 0, 2010), ("2010~2019", 2010, 2020), ("2020~", 2020, 3000)):
        print(f"   {nm:10s}", ln([x[0] for x in G.get(key, []) if lo <= x[1] < hi]))
