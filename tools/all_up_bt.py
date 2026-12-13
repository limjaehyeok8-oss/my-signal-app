# [하이킨아시 저점 갱신 매도: 음봉 구간이 끝날 때마다 그 구간 저점을 손절선으로 올리고 이탈하면 매도] 매수 3종 — 매수 2종 x 스윙 폭 k — 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
def rsi14(c):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; up = max(d, 0); dn = max(-d, 0)
        if i <= 14:
            g += up; l += dn
            if i < 14: continue
            g /= 14; l /= 14
        else: g = (g*13+up)/14; l = (l*13+dn)/14
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r

V = ["옛 추천봇(HA양봉전환 매수·HA음봉전환 매도)", "1234 + 음봉2연속 매도(옛 일봉봇)", "1234 + 스윙저점(앞뒤8봉) 이탈", "1234 + HA저점갱신(지금 봇)", "눌림목(RSI<35) + 스윙저점 이탈", "20선 돌파 + 종가<20선", "20선 돌파 + 종가<20선x0.97", "7SMMA골든/데드(SMA20)", "20선기울기 3일/2%", "20선기울기 5일/1%", "20선기울기 10일/0.5%"]
def run(tick, label):
    R = {v: [] for v in V}; HD = {v: [] for v in V}
    def add(v, i, j, o, ent): R[v].append(o[j+1] * (1 - FEE) / ent - 1); HD[v].append(j + 1 - i)
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); sc = pd.Series(c); g = ha_green(o, h, l, c)
        m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values; sm7 = sc.ewm(alpha=1/7, adjust=False).mean().values; r14 = rsi14(c)
        up = lambda i: c[i] > m200[i] and m200[i] > m200[i-20]
        rd = np.zeros(n, int)
        for i in range(n): rd[i] = (rd[i-1] + 1 if i else 1) if not g[i] else 0
        # 옛 추천봇
        i = 220
        while i < n - 2:
            if g[i] and not g[i-1] and up(i) and c[i] > m20[i]:
                ent = o[i+1] * (1 + FEE)
                for j in range(i + 1, n - 1):
                    if not g[j] and g[j-1]: add(V[0], i, j, o, ent); break
                i += 5
            else: i += 1
        # 1234 3종
        i = 220
        while i < n - 2:
            w = w1234(g, l, i)
            if w and up(i):
                ent = o[i+1] * (1 + FEE); st = w["l1"]; rm = None; done = [False] * 3
                for j in range(i + 1, n - 1):
                    if not done[0] and ((rd[j] >= 2) or c[j] < w["l1"]): add(V[1], i, j, o, ent); done[0] = True
                    if not done[1]:
                        if j == i + 1: sst = min(l[i-9:i+1])
                        p = j - 8
                        if p > i and p - 8 >= 0 and l[p] == l[p-8:p+9].min() and l[p] > sst: sst = l[p]
                        if c[j] < sst: add(V[2], i, j, o, ent); done[1] = True
                    if not done[2]:
                        if not g[j]: rm = l[j] if rm is None else min(rm, l[j])
                        elif rm is not None:
                            if rm > st: st = rm
                            rm = None
                        if c[j] < st: add(V[3], i, j, o, ent); done[2] = True
                    if all(done): break
                i += 8
            else: i += 1
        # 눌림목 + 스윙
        last = -99
        for i in range(220, n - 2):
            if c[i] > m200[i] and m200[i] > m200[i-20] and r14[i] < 35 and i - last > 5:
                ent = o[i+1] * (1 + FEE); sst = min(l[i-9:i+1])
                for j in range(i + 1, n - 1):
                    p = j - 8
                    if p > i and p - 8 >= 0 and l[p] == l[p-8:p+9].min() and l[p] > sst: sst = l[p]
                    if c[j] < sst: add(V[4], i, j, o, ent); break
            if c[i] > m200[i] and m200[i] > m200[i-20] and r14[i] < 35: last = i
        # 20선 돌파
        for vi, mult in ((5, 1.0), (6, 0.97)):
            pos = False
            for i in range(220, n - 1):
                if not pos:
                    if c[i] > m20[i] and c[i-1] <= m20[i-1] and up(i): pos = True; ent = o[i+1] * (1 + FEE); i0 = i
                elif c[i] < m20[i] * mult: add(V[vi], i0, i, o, ent); pos = False
        pos = False
        for i in range(220, n - 1):
            if not pos:
                if sm7[i] > m20[i] and sm7[i-1] <= m20[i-1] and up(i): pos = True; ent = o[i+1] * (1 + FEE); i0 = i
            elif sm7[i] < m20[i] and sm7[i-1] >= m20[i-1]: add(V[7], i0, i, o, ent); pos = False
        for vi, k, th in ((8, 3, 2.0), (9, 5, 1.0), (10, 10, 0.5)):
            pos = False
            for i in range(220, n - 1):
                sl = (m20[i] / m20[i-k] - 1) * 100
                if not pos:
                    if sl > th and (m20[i-1] / m20[i-1-k] - 1) * 100 <= th and up(i): pos = True; ent = o[i+1] * (1 + FEE); i0 = i
                elif sl < 0: add(V[vi], i0, i, o, ent); pos = False
    print("\n[%s] 종목 %d개 · 전부 200일선 위+200선 우상향 종목에서만 매수 · 다음날 시가, 수수료 0.25%%x2" % (label, len(tick)))
    for v in V:
        a = np.array(R[v]); hh = np.array(HD[v])
        if len(a): print("  %-34s n=%6d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 보유 %5.1f일 최악 %6.1f%% 일평균 %5.3f%%" % (v, len(a), (a > 0).mean()*100, np.clip(a, *np.percentile(a, [1, 99])).mean()*100, np.median(a)*100, hh.mean(), a.min()*100, np.clip(a, *np.percentile(a, [1, 99])).mean()*100 / hh.mean()))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(53); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
