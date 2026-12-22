# 시가총액 크기별로 20선 기울기 매수 성적 비교 (SAIL·NTSK 같은 중형 성장주 성격이 정말 더 잘 먹는지) (정보 제공용)
# 시총 = 그날 종가 x 현재 발행주식수(근사, 주식수 변화는 무시). 상장폐지 종목은 목록에 없어서 성적이 실제보다 좋게 나올 수 있음
# 상승추세(종가>200선, 200선 우상향)에서만, 다음날 시가 체결, 수수료 0.25%씩, 매도 = 20선 5일 기울기<0
# 이번 판은 오래 보유: X6 = 6개월(126거래일) 고정 보유, X200 = 종가가 200선 아래로 내려가면 매도(기간 제한 없음), X20 = 20선 기울기<0 (지금 봇)
# A = 지금 봇(기울기가 처음 +1% 넘는 날만 매수), B = 이미 달리는 종목도 매수(기울기>=1% 이고 1달 +20% 이상이면 아무 날이나, 보유 중 아님)
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random
warnings.filterwarnings("ignore")
FEE = 0.0025
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not p[0].isalpha() or len(p[0]) > 5: continue
                out.append(p[0])
        except Exception as ex: print("목록 실패", repr(ex))
    return out
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "Close"]].dropna()
BK = [("시총 <20억$", 0, 2e9), ("20~100억$", 2e9, 1e10), ("100~300억$", 1e10, 3e10), ("300억$ 이상", 3e10, 1e18), ("20~300억$ (중형)", 2e9, 3e10)]
def stat(name, rows):
    a = np.array(rows)
    if len(a) < 20: print("  %-16s n=%d (표본 부족)" % (name, len(a))); return
    r = a[:, 0]; cl = np.clip(r, *np.percentile(r, [1, 99]))
    print("  %-16s n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 보유 %4.1f일" % (name, len(a), (r > 0).mean()*100, cl.mean()*100, np.median(r)*100, a[:, 1].mean()))
def run(tick, label):
    res = {(m, e): [] for m in 'AB' for e in ('X20', 'X6', 'X200')}; done = 0
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
            sh = yf.Ticker(t).fast_info.get("shares")
            if not sh: continue
        except Exception: continue
        done += 1
        o = d["Open"].values; c = d["Close"].values; n = len(c); sc = pd.Series(c)
        m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values
        for mode in ("A", "B"):
            for ex in ("X20", "X6", "X200"):
                pos = False; cool = -1
                for i in range(225, n - 1):
                    sl = (m20[i] / m20[i-5] - 1) * 100; upt = c[i] > m200[i] and m200[i] > m200[i-20]
                    if not pos:
                        if i < cool: continue
                        ok = sl >= 1 and (m20[i-1] / m20[i-6] - 1) * 100 < 1 if mode == "A" else (sl >= 1 and (c[i] / c[i-21] - 1) * 100 >= 20)
                        if ok and upt: pos = True; ent = o[i+1] * (1 + FEE); i0 = i; cap = c[i] * sh
                    else:
                        hit = (sl < 0) if ex == "X20" else ((i - i0 >= 126) if ex == "X6" else (c[i] < m200[i]))
                        if hit or i == n - 2:
                            if ex == "X6" and not hit: pos = False; continue
                            res[(mode, ex)].append((o[i+1] * (1 - FEE) / ent - 1, i + 1 - i0, cap)); pos = False
    print("\n[%s] 종목 %d개" % (label, done))
    for (m, e), rows in res.items():
        print(" ▶ 진입 %s · 매도 %s" % (m, {"X20": "20선 기울기<0(지금 봇)", "X6": "6개월 고정", "X200": "200선 이탈"}[e]))
        for name, lo, hi in [BK[0], BK[1], BK[2], BK[3], BK[4]]: stat(name, [(r, h) for r, h, cp in rows if lo <= cp < hi])
        stat("전체", [(r, h) for r, h, cp in rows])
U = univ(); random.seed(11)
run(random.sample(U, min(500, len(U))), "무작위 상장 종목")
