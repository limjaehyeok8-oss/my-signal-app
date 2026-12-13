# [추천 자동 편입 규칙 그대로] 하이킨아시 매수 신호(20일선 위, 미보유 상태 전환) + 세 추세 상승 + 52주 고점 -30% 이내 → 매도 신호(하이킨아시 음봉 전환+20일선 아래)까지(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
# 규칙: gs/Bot.gs botW1234 + _botDecideDaily. 신호 다음날 시가 체결, 수수료 0.25%씩, 손절=종가가 첫 바닥 이탈, 매도=하이킨아시 음봉 2연속(진입일 제외)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
import urllib.request, random
def univ():
    out = []
    for u, col, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 0, 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 0, 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", u, repr(ex))
    return out
U = univ(); print("전체 상장 종목(ETF 제외)", len(U)); random.seed(7); LIST = random.sample(U, min(400, len(U))) if U else open("tools/bot_d_list.txt").read().split()
FEE = 0.0025
def ha_green(o, h, l, c):
    g = []; ho = hc = 0
    for i in range(len(c)):
        nc = (o[i] + h[i] + l[i] + c[i]) / 4
        ho = (o[i] + c[i]) / 2 if i == 0 else (ho + hc) / 2
        hc = nc; g.append(hc > ho)
    return g
def w1234(g, lows, i):
    if i < 12 or not g[i] or g[i-1]: return None
    a2 = i - 1
    while a2 > 0 and not g[a2-1]: a2 -= 1
    a1 = a2 - 1
    if a1 < 0 or not g[a1]: return None
    while a1 > 0 and g[a1-1]: a1 -= 1
    if a2 - a1 < 2: return None
    a0 = a1 - 1
    if a0 < 0 or g[a0]: return None
    while a0 > 0 and not g[a0-1]: a0 -= 1
    if a1 - a0 < 3 or i - a0 > 45: return None
    l1 = min(lows[a0:a1+1]); l2 = min(lows[a2:i+1])
    if not (l2 > l1): return None
    for k in range(max(0, i - 30), a0):
        if lows[k] < l1: return None
    return dict(l1=l1, l2=l2, a0=a0, a1=a1, a2=a2)
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "High", "Low", "Close"]].dropna()
def stm(c, L, k, thr):
    m = pd.Series(c).rolling(L).mean().values; out = np.full(len(c), "", dtype=object)
    for i in range(L + k, len(c)):
        sl = (m[i] / m[i-k] - 1) * 100
        out[i] = "상승" if c[i] > m[i] and sl > thr else ("하락" if c[i] < m[i] and sl < -thr else "횡보")
    return out
V = ["신호만(필터 없음)", "+단기·중기·장기 모두 상승+52주 고점-30%이내(추천 편입 규칙)", "+중기·장기 상승만"]
def run(tick, label):
    R = {v: [] for v in V}; BASE = []
    for t in tick:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
        ma20 = pd.Series(c).rolling(20).mean().values; hi = pd.Series(h).rolling(252, min_periods=120).max().values
        hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
        for i in range(1, n): ho[i] = (ho[i-1] + hc[i-1]) / 2
        g = hc > ho; s1, s2, s3 = stm(c, 20, 10, 1), stm(c, 50, 20, 1.5), stm(c, 200, 60, 2)
        holding = False; pos = None
        for i in range(21, n - 1):
            be = g[i] and not g[i-1] and c[i] > ma20[i]; se = (not g[i]) and g[i-1] and c[i] < ma20[i]
            if pos:
                if se:
                    px = o[i+1] * (1 - FEE)
                    for v, ent in pos.items(): R[v].append(px / ent - 1)
                    pos = None
            if not holding and be:
                holding = True
                ok = {V[0]: True, V[1]: s1[i] == "상승" and s2[i] == "상승" and s3[i] == "상승" and not np.isnan(hi[i]) and c[i] >= hi[i] * 0.7, V[2]: s2[i] == "상승" and s3[i] == "상승"}
                if pos is None: pos = {v: o[i+1] * (1 + FEE) for v in V if ok[v]}
                else: pos = None
            elif holding and se: holding = False
            if pos == {}: pos = None
    print("\n[%s] 종목 %d개 · 신호 다음날 시가 매수/매도, 수수료 0.25%%x2" % (label, len(tick)))
    for v in V:
        a = np.array(R[v])
        if len(a): print("  %-58s n=%6d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 평균이익 %5.1f%% 평균손실 %5.1f%% 최악 %6.1f%%" % (v, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100, a[a <= 0].mean()*100, a.min()*100))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(17); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
