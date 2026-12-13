# [휩소 줄이기] 하이킨아시 매수·매도 신호(앱 기본 규칙)에서 횡보 진입 금지·최소보유·매도 조건 강화 비교(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
V = ["기본(앱 규칙)", "횡보 때 매수 금지", "매수 후 5일은 매도 무시", "매수 후 10일은 매도 무시", "매도=20일선 아래 종가 2일 연속", "매도=50일선 아래 종가", "횡보금지+10일 보유+50일선 매도"]
def run(tick, label):
    R = {v: [] for v in V}; HD = {v: [] for v in V}; SIDE = {v: [] for v in V}
    for t in tick:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
        cs = pd.Series(c); m20 = cs.rolling(20).mean().values; m50 = cs.rolling(50).mean().values
        hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
        for i in range(1, n): ho[i] = (ho[i-1] + hc[i-1]) / 2
        g = hc > ho
        hi20 = pd.Series(h).rolling(20).max().values; lo20 = pd.Series(l).rolling(20).min().values
        for v in V:
            pos = None; hold = 0
            for i in range(60, n - 1):
                be = g[i] and not g[i-1] and c[i] > m20[i]; se = (not g[i]) and g[i-1] and c[i] < m20[i]
                slope = (m20[i] / m20[i-10] - 1) * 100; rng = (hi20[i] / lo20[i] - 1) * 100
                side = abs(slope) < 1.0 and rng < 12
                if pos is not None:
                    hold += 1; sell = False
                    if v == "기본(앱 규칙)" or v == "횡보 때 매수 금지": sell = se
                    elif v == "매수 후 5일은 매도 무시": sell = se and hold >= 5
                    elif v == "매수 후 10일은 매도 무시": sell = se and hold >= 10
                    elif v == "매도=20일선 아래 종가 2일 연속": sell = c[i] < m20[i] and c[i-1] < m20[i-1]
                    elif v == "매도=50일선 아래 종가": sell = c[i] < m50[i]
                    else: sell = hold >= 10 and c[i] < m50[i]
                    if sell:
                        px = o[i+1] * (1 - FEE); R[v].append(px / pos[0] - 1); HD[v].append(hold); SIDE[v].append(pos[1]); pos = None
                    continue
                if be:
                    if v in ("횡보 때 매수 금지", "횡보금지+10일 보유+50일선 매도") and side: continue
                    pos = (o[i+1] * (1 + FEE), side); hold = 0
    print("\n[%s] 종목 %d개 · 신호 다음날 시가 매수/매도, 수수료 0.25%%x2" % (label, len(tick)))
    for v in V:
        a = np.array(R[v]); hh = np.array(HD[v]); sd = np.array(SIDE[v], dtype=bool)
        if len(a): print("  %-30s n=%6d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 보유 %5.1f일 5일내청산 %4.1f%% | 횡보에서 산 것 n=%5d 평균 %5.2f%%" % (v, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, hh.mean(), (hh <= 5).mean()*100, sd.sum(), a[sd].mean()*100 if sd.any() else 0))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(29); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
