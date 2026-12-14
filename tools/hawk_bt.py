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

def weekly_red(d):
    # 일봉 → 주봉 하이킨아시, 각 일자별로 직전 2개 완성 주가 모두 음봉이면 True
    wk = d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    o, h, l, c = [wk[x].values for x in ("Open", "High", "Low", "Close")]
    g = ha_green(o, h, l, c)
    wk_end = wk.index
    red = np.zeros(len(d), bool)
    pos = wk_end.searchsorted(d.index, side="left")   # 일자가 속한 주 인덱스
    for i, w in enumerate(pos):
        if w >= 2 and w - 2 < len(g) and not g[w-1] and not g[w-2]: red[i] = True
    return red
V = ["기존: 첫 양봉에 매수", "변경: 주봉 음봉2주↑면 양봉2개째 매수"]
def run(tick, label, uponly):
    R = {v: [] for v in V}; HD = {v: [] for v in V}; REG = {v: [] for v in V}
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); g = ha_green(o, h, l, c)
        m20 = pd.Series(c).rolling(20).mean().values; m200 = pd.Series(c).rolling(200).mean().values
        red = weekly_red(d)
        for vi, v in enumerate(V):
            pos = False
            for i in range(220, n - 1):
                if not pos:
                    first = g[i] and not g[i-1]; second = g[i] and g[i-1] and not g[i-2]
                    sig = (second if (vi == 1 and red[i]) else first) and c[i] > m20[i]
                    if uponly and not (c[i] > m200[i] and m200[i] > m200[i-20]): sig = False
                    if sig: pos = True; ent = o[i+1] * (1 + FEE); i0 = i; reg = bool(red[i])
                else:
                    if (not g[i]) and g[i-1] and c[i] < m20[i]:
                        R[v].append(o[i+1] * (1 - FEE) / ent - 1); HD[v].append(i + 1 - i0); REG[v].append(reg); pos = False
    print("\n[%s%s] 종목 %d개 · HA매수(20선 위) → HA음봉전환+종가<20선 매도 · 다음날 시가, 수수료 0.25%%x2" % (label, " · 상승추세만" if uponly else "", len(tick)))
    for v in V:
        a = np.array(R[v]); hh = np.array(HD[v]); rg = np.array(REG[v])
        f = lambda x: (len(x), (x > 0).mean()*100, np.clip(x, *np.percentile(x, [1, 99])).mean()*100, np.median(x)*100) if len(x) > 5 else (len(x), 0, 0, 0)
        print("  %-30s 전체 n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 보유 %4.1f일 | 주봉음봉 구간 신호만 n=%4d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%%" % ((v,) + f(a) + (hh.mean(),) + f(a[rg])))
U1 = open("tools/bot_d_list.txt").read().split()
random.seed(53); U2 = random.sample(U, min(250, len(U)))
for up in (False, True):
    run(U1, "우량주", up); run(U2, "무작위 상장 종목", up)
