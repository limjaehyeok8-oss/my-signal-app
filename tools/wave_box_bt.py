# 큰 파동(20%) 정식 5파 + 박스권 돌파 — 전체 기간(야후 max) 표본 늘려 검증 (정보 제공용)
# 로컬 검증: LOCAL=1 python3 tools/wave_box_bt.py  (저장된 5년치 /tmp/sd/full 사용, 거래량 조건 없음)
import os, glob, gzip, json, warnings
import numpy as np
warnings.filterwarnings("ignore")

BASE = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM DELL WDC STX""".split()


def universe():
    T = list(BASE)
    try:
        import pandas as pd
        t = pd.read_html("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies")[0]["Symbol"].astype(str).str.replace(".", "-", regex=False).tolist()
        T += t
    except Exception as e:
        print("S&P500 목록 못 받음, 기본 목록만:", e)
    return sorted(set(T))


def load_all():
    """(ticker, 연도배열, 시가, 종가, 거래량 or None) 제너레이터"""
    if os.environ.get("LOCAL"):
        for f in glob.glob("/tmp/sd/full/*.json.gz"):
            try:
                c = json.load(gzip.open(f))["bt"]["series"]["closes"]
            except Exception:
                continue
            if not c or len(c) < 400 or any(x is None or x <= 0 for x in c):
                continue
            c = np.array(c, float); n = len(c)
            yr = 2021 + (np.arange(n) * 5 // n)
            yield f.split("/")[-1].split(".json")[0], yr, c.copy(), c, None
        return
    import yfinance as yf
    T = universe(); print("종목 수", len(T))
    for i in range(0, len(T), 30):
        part = T[i:i + 30]
        try:
            df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception:
            continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "Close"])
                if len(x) < 600:
                    continue
                o = x["Open"].values.astype(float); c = x["Close"].values.astype(float)
                if (c <= 0).any() or (o <= 0).any():
                    continue
                v = x["Volume"].values.astype(float) if "Volume" in x else None
                yield t, x.index.year.values, o, c, v
            except Exception:
                continue


def zigzag_states(c, TH):
    """각 날짜까지 확정된 꼭짓점으로 본 상태 (미래 안 봄): out[i] = (방향, 마지막 5개 꼭짓점)"""
    n = len(c); d = 0; ext = c[0]; ei = 0; P = []; out = [None] * n
    for i in range(1, n):
        x = c[i]
        if d >= 0:
            if x > ext: ext = x; ei = i
            elif x <= ext * (1 - TH): P.append(("H", ei, ext)); d = -1; ext = x; ei = i
            if d == 0 and x >= c[0] * (1 + TH): d = 1
        else:
            if x < ext: ext = x; ei = i
            elif x >= ext * (1 + TH): P.append(("L", ei, ext)); d = 1; ext = x; ei = i
        out[i] = (d, P[-5:])
    return out


def is5(d, P, x):
    if d != 1 or len(P) < 5 or P[-1][0] != "L" or P[-5][0] != "L": return None
    L0, H1, L2, H3, L4 = [q[2] for q in P]
    if L2 > L0 and H3 > H1 and L4 > H1 and L4 > L2 and (H3 - L2) >= (H1 - L0) and x > H3: return P[0][1]
    return None


def line(a):
    a = np.array(a)
    if len(a) < 30: return f"n={len(a):5d} (표본 적음)"
    dd, e = a[:, 0], a[:, 1]
    return f"n={len(a):5d} | -10%↓ {np.mean(dd <= -.1)*100:4.0f}% -20%↓ {np.mean(dd <= -.2)*100:4.0f}% 낙폭중앙 {np.median(dd)*100:6.1f}% | 60일뒤 오른 {np.mean(e > 0)*100:4.0f}% 중앙 {np.median(e)*100:+5.1f}%"


def line20(a):
    a = np.array(a)
    if len(a) < 30: return f"n={len(a):5d} (표본 적음)"
    r, dn = a[:, 0], a[:, 1]
    return f"n={len(a):5d} | 20일뒤 오른 {np.mean(r > 0)*100:4.0f}% 평균 {np.mean(r)*100:+5.1f}% 중앙 {np.median(r)*100:+5.1f}% | +10%↑ {np.mean(r >= .1)*100:3.0f}% -10%↓ {np.mean(r <= -.1)*100:3.0f}% | 20일 안 -10%찍음 {np.mean(dn)*100:3.0f}%"


ERAS = [("~2009", 0, 2010), ("2010~2019", 2010, 2020), ("2020~", 2020, 3000)]
W = {}      # 파동 결과: (TH, 바닥여부) -> [(낙폭, 60일뒤, 연도)]
WB = []     # 파동 기준선
BX = {}     # 박스 변형 -> [(20일수익, 20일안-10%찍음, 60일수익, 연도)]
BB = []     # 박스 기준선(아무 날 / 200일선 위)
BB2 = []
nsym = 0
for t, yr, o, c, v in load_all():
    nsym += 1; n = len(c)
    # ── 파동 ──
    for TH in (0.15, 0.20, 0.25):
        st = zigzag_states(c, TH); last = -99
        for i in range(260, n - 61):
            if st[i] is None: continue
            s = is5(st[i][0], st[i][1], c[i])
            if s is None or i - last < 20: continue
            last = i
            ok = c[s] <= c[max(0, i - 500):i + 1].min() * 1.02
            W.setdefault((TH, ok), []).append((c[i + 1:i + 62].min() / c[i] - 1, c[i + 61] / c[i] - 1, yr[i]))
    for i in range(260, n - 61, 5):
        WB.append((c[i + 1:i + 62].min() / c[i] - 1, c[i + 61] / c[i] - 1, yr[i]))
    # ── 박스 돌파 ──
    cs = np.concatenate([[0], np.cumsum(c)]); ma200 = np.full(n, np.nan)
    ma200[199:] = (cs[200:] - cs[:-200]) / 200
    for i in range(260, n - 62, 5):
        r = (c[i + 21] / o[i + 1] - 1, float(c[i + 1:i + 21].min() / o[i + 1] - 1 <= -.1), c[i + 61] / o[i + 1] - 1, yr[i])
        BB.append(r)
        if c[i] > ma200[i]: BB2.append(r)
    for K in (40, 60, 120):
        for R in (0.15, 0.25, 0.35):
            last = -99
            for j in range(max(260, K + 5), n - 62):
                B = c[j - 3 - K:j - 3]; lo, hi = B.min(), B.max()
                if (hi - lo) / lo > R: continue
                if c[j - 2:j + 1].max() <= hi or c[j - 3] > hi: continue      # 최근 3일 안에 처음 박스 위로 종가 마감
                if j - last < 20: continue
                last = j
                up200 = c[j] > ma200[j]
                vol = False
                if v is not None and v[j - 22:j - 2].mean() > 0: vol = v[j - 2:j + 1].max() >= 1.5 * v[j - 22:j - 2].mean()
                e = o[j + 1]
                r = (c[j + 21] / e - 1, float(c[j + 1:j + 21].min() / e - 1 <= -.1), c[j + 61] / e - 1, yr[j])
                BX.setdefault((K, R, "전체"), []).append(r)
                if up200: BX.setdefault((K, R, "200일선 위"), []).append(r)
                if up200 and vol: BX.setdefault((K, R, "200일선 위+거래량 1.5배↑"), []).append(r)
                if not up200: BX.setdefault((K, R, "200일선 아래"), []).append(r)

print(f"종목 {nsym}개 · 정보 제공용 (전체 기간, 수정주가)\n")
print("■ 큰 파동 정식 5파 → 이후 60거래일 (진입=그 날 종가)")
print("  기준(아무 날):", line([(a, b) for a, b, _ in WB]))
for TH in (0.15, 0.20, 0.25):
    for ok in (True, False):
        L = W.get((TH, ok), [])
        print(f"  {int(TH*100)}% {'바닥 시작' if ok else '바닥 아님'}:", line([(a, b) for a, b, _ in L]))
        if ok and TH == 0.20:
            for nm, lo, hi in ERAS:
                print(f"       └ {nm:10s}", line([(a, b) for a, b, y in L if lo <= y < hi]))
print("\n■ 박스권 돌파 → 다음 날 시가 진입 (박스 = 직전 K일 종가 범위 R 이하, 최근 3일 안에 처음 박스 위로 마감)")
print("  기준(아무 날)        ", line20([(a, b) for a, b, _, _ in BB]))
print("  기준(200일선 위 날)  ", line20([(a, b) for a, b, _, _ in BB2]))
for K in (40, 60, 120):
    for R in (0.15, 0.25, 0.35):
        for g in ("전체", "200일선 위", "200일선 위+거래량 1.5배↑", "200일선 아래"):
            L = BX.get((K, R, g), [])
            if len(L) < 30: continue
            print(f"  K={K:3d} R={int(R*100):2d}% {g:18s}", line20([(a, b) for a, b, _, _ in L]))
print("\n■ 대표 조건(K=60, R=25%, 200일선 위) 시대별 / 60일 뒤")
L = BX.get((60, 0.25, "200일선 위"), [])
for nm, lo, hi in ERAS:
    s = [x for x in L if lo <= x[3] < hi]
    print(f"  {nm:10s}", line20([(a, b) for a, b, _, _ in s]), "| 60일뒤 중앙", f"{np.median([x[2] for x in s])*100:+.1f}%" if len(s) >= 30 else "")
print("  기준(200일선 위) 60일뒤 중앙", f"{np.median([x[2] for x in BB2])*100:+.1f}%")
