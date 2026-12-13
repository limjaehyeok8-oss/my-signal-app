# [하이킨아시 양봉 N개째 매수 x 음봉 M개째 매도] 순수 하이킨아시 규칙 9조합 — 추천봇 매수(하이킨아시 전환+20일선 위) 고정, 매도만 비교 —  하이킨아시 매수·매도 신호(앱 기본 규칙)에서 횡보 진입 금지·최소보유·매도 조건 강화 비교(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
V = [(n_, m_, f_) for f_ in (False, True) for n_ in (1, 2, 3) for m_ in (1, 2, 3)]
def name(v): return "양봉%d개째 매수 · 음봉%d개째 매도%s" % (v[0], v[1], " [상승추세만]" if v[2] else "")
def run(tick, label):
    R = {v: [] for v in V}; HD = {v: [] for v in V}; BASE = []
    for t in tick:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
        hc = (o + h + l + c) / 4; ho = np.zeros(n); ho[0] = (o[0] + c[0]) / 2
        for i in range(1, n): ho[i] = (ho[i-1] + hc[i-1]) / 2
        g = hc > ho; gr = np.zeros(n, int); rd = np.zeros(n, int)
        for i in range(n):
            gr[i] = (gr[i-1] + 1 if i else 1) if g[i] else 0
            rd[i] = (rd[i-1] + 1 if i else 1) if not g[i] else 0
        m200 = pd.Series(c).rolling(200).mean().values
        up = np.array([i >= 220 and c[i] > m200[i] and m200[i] > m200[i-20] for i in range(n)])
        BASE += [c[k+10]/o[k+1]-1 for k in range(220, n-11, 7)]
        for v in V:
            N, M, uf = v; pos = None
            for i in range(220, n - 1):
                if pos is not None:
                    if rd[i] >= M:
                        R[v].append(o[i+1] * (1 - FEE) / pos[0] - 1); HD[v].append(i + 1 - pos[1]); pos = None
                    continue
                if gr[i] == N and (not uf or up[i]): pos = (o[i+1] * (1 + FEE), i + 1)
    print("\n[%s] 종목 %d개 · 신호 다음날 시가, 수수료 0.25%%x2 · 기준(아무 날 10일 보유) 승률 %.1f%% 평균 %.2f%%" % (label, len(tick), (np.array(BASE) > 0).mean()*100, np.mean(BASE)*100))
    for v in V:
        a = np.array(R[v]); hh = np.array(HD[v])
        if len(a): print("  %-38s n=%6d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 이익 %5.1f%% 손실 %5.1f%% 보유 %5.1f일 5일내청산 %4.1f%%" % (name(v), len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100, a[a <= 0].mean()*100, hh.mean(), (hh <= 5).mean()*100))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(41); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
