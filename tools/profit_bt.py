# [수익 기준] 일봉 진입 조건 x 트레일링 매도(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
def rsi(c, L):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; up = max(d, 0); dn = max(-d, 0)
        if i <= L:
            g += up; l += dn
            if i < L: continue
            g /= L; l /= L
        else: g = (g*(L-1)+up)/L; l = (l*(L-1)+dn)/L
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r
ENT = ["아무 날(기준)", "상승추세(200일선 위·우상향)", "상승추세+RSI14<35 눌림", "상승추세+20일 신고가 돌파", "상승추세+60일 신고가 돌파", "1234 신호+상승추세", "하이킨아시 전환+20일선 위+상승추세"]
EXI = [("트레일링 -8%", .08), ("트레일링 -12%", .12), ("트레일링 -15%", .15)]
def run(tick, label):
    R = {(a, b[0]): [] for a in ENT for b in EXI}; HD = {k: [] for k in R}
    for t in tick:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
        cs = pd.Series(c); m200 = cs.rolling(200).mean().values; m20 = cs.rolling(20).mean().values
        h20 = pd.Series(h).rolling(20).max().shift(1).values; h60 = pd.Series(h).rolling(60).max().shift(1).values
        r14 = rsi(c, 14); g = ha_green(o, h, l, c); last = {e: -99 for e in ENT}
        for i in range(210, n - 130):
            up = c[i] > m200[i] and m200[i] > m200[i-20]
            fl = {"아무 날(기준)": i % 10 == 0, "상승추세(200일선 위·우상향)": up and i % 10 == 0, "상승추세+RSI14<35 눌림": up and r14[i] < 35,
                  "상승추세+20일 신고가 돌파": up and c[i] > h20[i], "상승추세+60일 신고가 돌파": up and c[i] > h60[i],
                  "1234 신호+상승추세": up and w1234(g, l, i) is not None, "하이킨아시 전환+20일선 위+상승추세": up and g[i] and not g[i-1] and c[i] > m20[i]}
            for e in ENT:
                if not fl[e] or i - last[e] < 10: continue
                last[e] = i; ent = o[i+1] * (1 + FEE)
                for x, tr in EXI:
                    pk = c[i]; px = None
                    for j in range(i + 1, min(i + 126, n - 1)):
                        pk = max(pk, h[j]); lvl = pk * (1 - tr)
                        if o[j] <= lvl: px = o[j]; break
                        if l[j] <= lvl: px = lvl; break
                    if px is None: j = min(i + 125, n - 2); px = c[j]
                    R[(e, x)].append(px * (1 - FEE) / ent - 1); HD[(e, x)].append(j - i)
    print("\n[%s] 종목 %d개 (신호 다음날 시가 매수, 트레일링 이탈 또는 최대 125일, 수수료 0.25%%x2)" % (label, len(tick)))
    for x, _ in EXI:
        print(" ", x)
        for e in ENT:
            a = np.array(R[(e, x)]); hh = np.array(HD[(e, x)])
            if len(a): print("    %-34s n=%6d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 평균이익 %5.1f%% 평균손실 %5.1f%% 최악 %6.1f%% 보유 %5.1f일 일평균 %5.3f%%" % (e, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100, a[a <= 0].mean()*100, a.min()*100, hh.mean(), a.mean()*100/hh.mean()))
run(open("tools/bot_d_list.txt").read().split(), "우량주")
random.seed(23); run(random.sample(U, min(250, len(U))), "무작위 상장 종목")
