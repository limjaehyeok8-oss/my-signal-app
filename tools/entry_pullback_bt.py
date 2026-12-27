# [매도 규칙 비교] 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
# 규칙: gs/Bot.gs botW1234 + _botDecideDaily. 신호 다음날 시가 체결, 수수료 0.25%씩, 손절=종가가 첫 바닥 이탈, 매도=하이킨아시 음봉 2연속(진입일 제외)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
LIST = open("tools/bot_d_list.txt").read().split()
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

import urllib.request, random
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", repr(ex))
    return out
U = univ(); random.seed(11); RAND = random.sample(U, min(220, len(U))) if U else []
ENT = ["W자 신호(기준)", "W자 + 52주 고점 5% 안쪽", "W자 + 최근 10일 안에 55일 고점 돌파", "W자 + 50일선>200일선·200일선 우상향", "W자 + 60일 수익 +10%↑",
       "7SMMA 눌림(상승추세)", "7SMMA 눌림 + 52주 고점 10% 안쪽", "7SMMA 눌림 + 55일 고점 돌파 이력"]
XT = ["음봉2연속", "분할: 2R 절반, 나머지 20일선", "터틀: 55일 저가 이탈", "20/50일선 데드크로스"]
def atr_arr(h, l, c, n=22):
    tr = np.maximum(h - l, np.maximum(abs(h - np.roll(c, 1)), abs(l - np.roll(c, 1)))); tr[0] = h[0] - l[0]
    return pd.Series(tr).rolling(n).mean().values
def smma(c, n=7):
    out = np.full(len(c), np.nan); out[n-1] = c[:n].mean()
    for k in range(n, len(c)): out[k] = (out[k-1] * (n - 1) + c[k]) / n
    return out
def run(LIST, title):
    R = {(a, b): [] for a in ENT for b in XT}; H = {(a, b): [] for a in ENT for b in XT}
    for t in LIST:
        try:
            d = load(t)
            if len(d) < 400: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
        g = ha_green(o, h, l, c); m20 = d.Close.rolling(20).mean().values; m50 = d.Close.rolling(50).mean().values; m200 = d.Close.rolling(200).mean().values
        lo55 = pd.Series(l).rolling(55).min().shift(1).values; hi250 = pd.Series(h).rolling(250).max().shift(1).values; hi55 = pd.Series(h).rolling(55).max().shift(1).values
        sm = smma(c, 7)
        broke = pd.Series((c > hi55).astype(float)).rolling(10).max().values
        last = {}
        for i in range(260, n - 2):
            sigs = {}
            w = w1234(g, l, i)
            if w:
                sigs["W자 신호(기준)"] = w["l1"]
                if c[i] >= 0.95 * hi250[i]: sigs["W자 + 52주 고점 5% 안쪽"] = w["l1"]
                if broke[i] == 1: sigs["W자 + 최근 10일 안에 55일 고점 돌파"] = w["l1"]
                if m50[i] > m200[i] and m200[i] > m200[i-20]: sigs["W자 + 50일선>200일선·200일선 우상향"] = w["l1"]
                if c[i] / c[i-60] - 1 >= 0.10: sigs["W자 + 60일 수익 +10%↑"] = w["l1"]
            up = c[i] > m200[i] and m50[i] > m200[i] and m200[i] > m200[i-20] and sm[i] > sm[i-5]
            if up and sum(c[k] > sm[k] for k in range(i-15, i)) >= 10 and l[i] <= sm[i] * 1.005 and c[i] > sm[i]:
                sw = min(l[i-9:i+1]); sigs["7SMMA 눌림(상승추세)"] = sw
                if c[i] >= 0.90 * hi250[i]: sigs["7SMMA 눌림 + 52주 고점 10% 안쪽"] = sw
                if broke[i] == 1 or max(c[i-60:i] / np.maximum(hi55[i-60:i], 1e-9)) > 1: sigs["7SMMA 눌림 + 55일 고점 돌파 이력"] = sw
            for a, l1 in sigs.items():
                if i - last.get(a, -99) < 8: continue
                last[a] = i
                k0 = i + 1; ent = o[k0] * (1 + FEE); entry_px = o[k0]; risk = max(entry_px - l1, entry_px * 0.04)
                for b in XT:
                    ex = None; half = None
                    for j in range(i + 1, n - 1):
                        stop = c[j] < l1; why = False
                        if b == "음봉2연속": why = (not g[j]) and (not g[j-1]) and j != i
                        elif b == "터틀: 55일 저가 이탈": why = (not np.isnan(lo55[j])) and c[j] < lo55[j]
                        elif b == "20/50일선 데드크로스": why = m20[j] < m50[j] and m20[j-1] >= m50[j-1]
                        else:
                            if half is None and c[j] >= entry_px + 2 * risk: half = (o[j+1] * (1 - FEE) / ent - 1)
                            if half is not None: stop = False; why = c[j] < m20[j]
                        if stop or why:
                            r = o[j+1] * (1 - FEE) / ent - 1
                            if half is not None: r = 0.5 * half + 0.5 * r
                            ex = (r, j + 1 - k0); break
                    if ex: R[(a, b)].append(ex[0]); H[(a, b)].append(ex[1])
    print("\n[%s] 수수료 0.25%%씩, 신호 다음날 시가 매수 (같은 종목 8일 안 중복 제외)" % title)
    print("진입 방식 | 매도 방식 | 거래수 | 승률 | 평균 | 중앙 | 이익/손실 | 보유일 | 최악")
    for a in ENT:
        for b in XT:
            x = np.array(R[(a, b)]); hh = np.array(H[(a, b)])
            if len(x) < 30: continue
            print("%s | %s | %d | %.1f%% | %+.2f%% | %+.2f%% | %+.1f%% / %.1f%% | %.0f일 | %.0f%%" % (a, b, len(x), (x > 0).mean()*100, x.mean()*100, np.median(x)*100, x[x > 0].mean()*100 if (x > 0).any() else 0, x[x <= 0].mean()*100 if (x <= 0).any() else 0, hh.mean(), x.min()*100))
run(LIST, "우량주 86개")
if RAND: run(RAND, "무작위 상장 종목 %d개" % len(RAND))
