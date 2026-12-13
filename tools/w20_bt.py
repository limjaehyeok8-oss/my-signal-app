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

EN = ["1234(지금)", "1234+20선돌파"]
RULES = ["고정손절: 돌파/진입일 저가 종가이탈", "고정손절: 2번째 바닥(l2) 종가이탈", "고정손절: 20선 종가이탈", "HA음봉 저점갱신(시작=진입일 저가)", "HA음봉 저점갱신(시작=l1, 지금방식)"]
V = [(e, r) for e in EN for r in RULES]
def run(tick, label):
    R = {v: [] for v in V}; HD = {v: [] for v in V}
    for t in tick:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); g = ha_green(o, h, l, c)
        m20 = pd.Series(c).rolling(20).mean().values
        sig = {e: [] for e in EN}; i = 60
        while i < n - 12:
            w = w1234(g, l, i)
            if w:
                sig["1234(지금)"].append((i, w, l[i]))
                for j in range(i, i + 11):
                    if c[j] > m20[j] and c[j-1] <= m20[j-1] or (j == i and c[j] > m20[j]):
                        sig["1234+20선돌파"].append((j, w, l[j])); break
                i += 8
            else: i += 1
        for v in V:
            e, rule = v
            for (i, w, lo0) in sig[e]:
                ent = o[i+1] * (1 + FEE); res = None; runmin = None
                if rule.startswith("고정손절: 돌파") : stop = lo0
                elif "l2" in rule: stop = w["l2"]
                elif "20선" in rule: stop = None
                elif "시작=진입일" in rule: stop = lo0
                else: stop = w["l1"]
                for j in range(i + 1, n - 1):
                    if rule.startswith("HA"):
                        if not g[j]: runmin = l[j] if runmin is None else min(runmin, l[j])
                        elif runmin is not None:
                            if runmin > stop: stop = runmin
                            runmin = None
                    brk = c[j] < (m20[j] if stop is None else stop)
                    if brk: res = (o[j+1] * (1 - FEE) / ent - 1, j + 1 - i); break
                if res: R[v].append(res[0]); HD[v].append(res[1])
    print("\n[%s] 종목 %d개 · 다음날 시가 체결, 수수료 0.25%%x2" % (label, len(tick)))
    for v in V:
        a = np.array(R[v]); hh = np.array(HD[v])
        if len(a): print("  %-14s %-34s n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 최악 %6.1f%% 보유 %5.1f일" % (v[0], v[1], len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a.min()*100, hh.mean()))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(53); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
