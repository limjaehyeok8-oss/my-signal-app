# 고점 대비 -40%↓로 내려간 종목 중 '로블록스처럼' 올라탄 경우를 가르는 조건 찾기 (전체 기간). 같은 깊이의 '아무 날'과 비교. 정보 제공용
# 로컬 검증: LOCAL=1 python3 tools/deep_base_bt.py  (거래량 조건 없음)
import os, glob, gzip, json, warnings
import numpy as np
warnings.filterwarnings("ignore")
EXTRA = open(os.path.join(os.path.dirname(__file__), "wave3_bt.py"), encoding="utf-8").read().split('EXTRA = """')[1].split('"""')[0].split()


def load_all():
    if os.environ.get("LOCAL"):
        for f in glob.glob("/tmp/sd/full/*.json.gz"):
            try: c = json.load(gzip.open(f))["bt"]["series"]["closes"]
            except Exception: continue
            if not c or len(c) < 400 or any(x is None or x <= 0 for x in c): continue
            c = np.array(c, float); yield c.copy(), c, None, 2021 + (np.arange(len(c)) * 5 // len(c))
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
                yield o, c, (x["Volume"].values.astype(float) if "Volume" in x else None), x.index.year.values
            except Exception: continue


H = (20, 60, 120)
G = {}
nsym = 0
for o, c, v, yr in load_all():
    nsym += 1; n = len(c)
    if n < 700: continue
    cs = np.concatenate([[0], np.cumsum(c)])
    def MA(k):
        m = np.full(n, np.nan); m[k - 1:] = (cs[k:] - cs[:-k]) / k; return m
    m20, m60, m200 = MA(20), MA(60), MA(200)
    for j in range(260, n - 125, 5):
        hi = c[j - 250:j + 1].max(); lo = c[j - 250:j + 1].min()
        if c[j] / hi - 1 > -0.40: continue
        e = o[j + 1]; r = ([c[j + h] / e - 1 for h in H], c[j + 1:j + 21].min() / e - 1, yr[j])
        up = c[j] / lo - 1
        B = c[j - 60:j]; box = (B.max() / B.min() - 1) <= 0.35
        brk = box and c[j] > B.max()
        vol = None
        if v is not None and v[j - 60:j].mean() > 0: vol = v[j - 2:j + 1].max() >= 2 * v[j - 60:j].mean()
        tags = ["전체(고점 -40%↓ 아무 날)",
                "200일선 위" if c[j] > m200[j] else "200일선 아래",
                "20일선>60일선" if m20[j] > m60[j] else "20일선<60일선",
                f"저점 대비 {'~20%' if up < .2 else '20~50%' if up < .5 else '50%↑'}",
                "60일 박스 안" if box else "박스 아님"]
        if brk: tags.append("박스 돌파")
        if vol is not None: tags.append("거래량 2배↑(3일 안)" if vol else "거래량 평범")
        if c[j] > m200[j] and m20[j] > m60[j] and up >= .2: tags.append("★200일선 위 + 20>60 + 저점 +20%↑")
        if c[j] > m200[j] and m20[j] > m60[j] and up >= .2 and vol: tags.append("★위 조건 + 거래량 2배↑")
        for t in tags: G.setdefault(t, []).append(r)


def ln(L):
    if len(L) < 40: return f"n={len(L):5d} (표본 적음)"
    a = np.array([x[0] for x in L]); d20 = np.array([x[1] for x in L])
    return (f"n={len(L):5d} | 60일 중앙 {np.median(a[:,1])*100:+5.1f}% | 120일 오른 {np.mean(a[:,2] > 0)*100:3.0f}% 중앙 {np.median(a[:,2])*100:+5.1f}% 평균 {np.mean(a[:,2])*100:+5.1f}% "
            f"+30%↑ {np.mean(a[:,2] >= .3)*100:3.0f}% -20%↓ {np.mean(a[:,2] <= -.2)*100:3.0f}% | 20일안 -10%찍음 {np.mean(d20 <= -.1)*100:3.0f}%")

print(f"종목 {nsym}개 · 진입 조건: 1년 고점 대비 -40% 이하인 날 · 다음 날 시가 진입 · 정보 제공용\n")
for k, L in G.items(): print(f"  {k:32s}", ln(L))
for key in ("전체(고점 -40%↓ 아무 날)", "★200일선 위 + 20>60 + 저점 +20%↑"):
    print(f"\n[{key} 시대별]")
    for nm, lo, hi in (("~2009", 0, 2010), ("2010~2019", 2010, 2020), ("2020~", 2020, 3000)):
        print(f"   {nm:10s}", ln([x for x in G.get(key, []) if lo <= x[2] < hi]))
