# [다우 이론식 매도: 새로 생긴 저점(스윙 저점)을 이탈하면 매도] 매수 2종 x 스윙 폭 k — 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
KS = (3, 5, 8)
V = [(e, k, how) for e in ("1234", "추천봇(HA전환+20일선)") for k in KS for how in ("종가", "장중")]
def name(v): return "%s 매수 · 스윙저점(%d봉) %s 이탈 매도" % (v[0], v[1], v[2])
def run(tick, label):
    R = {v: [] for v in V}; HD = {v: [] for v in V}
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); g = ha_green(o, h, l, c)
        m20 = pd.Series(c).rolling(20).mean().values
        sig = {"1234": [], "추천봇(HA전환+20일선)": []}
        i = 60
        while i < n - 2:
            w = w1234(g, l, i)
            if w: sig["1234"].append((i, w["l1"])); i += 8
            else: i += 1
        last = -99
        for i in range(60, n - 2):
            if g[i] and not g[i-1] and c[i] > m20[i] and i - last > 5: sig["추천봇(HA전환+20일선)"].append((i, l[i-9:i+1].min())); last = i
        for v in V:
            e, k, how = v
            for (i, st0) in sig[e]:
                ent = o[i+1] * (1 + FEE); stop = st0; res = None
                for j in range(i + 1, n - 1):
                    p = j - k                                  # j 시점에 확정되는 스윙 저점 (p 앞뒤 k봉보다 낮음)
                    if p > i and l[p] == l[p-k:p+k+1].min() and l[p] > stop: stop = l[p]
                    brk = (c[j] < stop) if how == "종가" else (l[j] < stop)
                    if brk:
                        px = o[j+1] if how == "종가" else min(o[j+1], stop) if False else (stop if o[j] > stop else o[j])
                        res = (px * (1 - FEE) / ent - 1, j + 1 - i); break
                if res: R[v].append(res[0]); HD[v].append(res[1])
    print("\n[%s] 종목 %d개 · 신호 다음날 시가 매수, 수수료 0.25%%x2 · 스윙저점은 앞뒤 k봉보다 낮은 저점(k봉 뒤에 확정), 손절선은 올라가기만 함" % (label, len(tick)))
    for v in V:
        a = np.array(R[v]); hh = np.array(HD[v])
        if len(a): print("  %-48s n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 이익 %5.1f%% 손실 %5.1f%% 최악 %6.1f%% 보유 %5.1f일 5일내청산 %4.1f%%" % (name(v), len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100, a[a <= 0].mean()*100, a.min()*100, hh.mean(), (hh <= 5).mean()*100))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(47); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
