# [주봉 1234] 영상 방식을 주봉 차트에서 (주봉 하이킨아시 W자) —  하이킨아시 매수·매도 신호(앱 기본 규칙)에서 횡보 진입 금지·최소보유·매도 조건 강화 비교(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
V = ["손절=1번 저점·주봉 종가", "손절=3번 저점·주봉 종가"]
X = ["주봉 음봉 전환 때 매도", "주봉 음봉 2연속 때 매도", "13주 보유", "26주 보유"]
CR = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "ADA-USD", "DOGE-USD", "LTC-USD", "LINK-USD", "BNB-USD", "AVAX-USD", "DOT-USD", "TRX-USD"]
def run(tick, label):
    R = {(v, x): [] for v in V for x in X}; HD = {k: [] for k in R}; BASE = []
    for t in tick:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        w = d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna().iloc[:-1]
        if len(w) < 120: continue
        o, h, l, c = [w[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); g = ha_green(o, h, l, c)
        BASE += [c[k+13]/o[k+1]-1 for k in range(60, n-14, 6)]
        i = 30
        while i < n - 2:
            wv = w1234(g, l, i)
            if not wv: i += 1; continue
            ent = o[i+1] * (1 + FEE)
            for v in V:
                lv = wv["l1"] if v.startswith("손절=1번") else wv["l2"]
                for x in X:
                    res = None
                    for j in range(i + 1, n - 1):
                        if c[j] < lv: res = (o[j+1] * (1 - FEE) / ent - 1, j + 1 - i); break
                        if x == "주봉 음봉 전환 때 매도" and (not g[j]): res = (o[j+1] * (1 - FEE) / ent - 1, j + 1 - i); break
                        if x == "주봉 음봉 2연속 때 매도" and (not g[j]) and (not g[j-1]) and j > i: res = (o[j+1] * (1 - FEE) / ent - 1, j + 1 - i); break
                        if x == "13주 보유" and j - i >= 13: res = (o[j+1] * (1 - FEE) / ent - 1, 13); break
                        if x == "26주 보유" and j - i >= 26: res = (o[j+1] * (1 - FEE) / ent - 1, 26); break
                    if res: R[(v, x)].append(res[0]); HD[(v, x)].append(res[1])
            i += 4
    print("\n[%s] 종목 %d개 · 주봉 1234 신호 다음 주 시가 매수 · 기준(아무 주 13주 보유) 승률 %.1f%% 평균 %.2f%%" % (label, len(tick), (np.array(BASE) > 0).mean()*100 if BASE else 0, np.mean(BASE)*100 if BASE else 0))
    for x in X:
        print(" ", x)
        for v in V:
            a = np.array(R[(v, x)]); hh = np.array(HD[(v, x)])
            if len(a): print("    %-24s n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 평균이익 %5.1f%% 평균손실 %5.1f%% 최악 %6.1f%% 보유 %4.1f주" % (v, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100 if (a > 0).any() else 0, a[a <= 0].mean()*100 if (a <= 0).any() else 0, a.min()*100, hh.mean()))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(31); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
run(CR, "코인 12종")
