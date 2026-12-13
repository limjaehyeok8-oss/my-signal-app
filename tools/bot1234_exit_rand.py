# [매도 규칙 비교] 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
EX = ["현재: 음봉2연속+손절", "음봉3연속+손절", "음봉4연속+손절", "종가<10일선+손절", "종가<20일선+손절", "종가<50일선+손절", "고점대비-8%(트레일링)+손절", "고점대비-12%(트레일링)+손절", "주봉 하이킨아시 음봉 전환+손절", "손절 없이 음봉2연속", "10일 보유+손절", "21일 보유+손절", "63일 보유+손절", "매도 없음(손절만)"]
R = {e: [] for e in EX}; H = {e: [] for e in EX}
def wk_green(d):
    w = d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    gg = pd.Series(ha_green(w.Open.values, w.High.values, w.Low.values, w.Close.values), index=w.index)
    return gg.reindex(d.index, method="bfill").ffill().fillna(True).values
for t in LIST:
    try:
        d = load(t)
        if len(d) < 300: continue
    except Exception: continue
    o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
    g = ha_green(o, h, l, c); wg = wk_green(d)
    m10, m20, m50 = [d.Close.rolling(k).mean().values for k in (10, 20, 50)]
    i = 60
    while i < n - 2:
        w = w1234(g, l, i)
        if not w: i += 1; continue
        k0 = i + 1; ent = o[k0] * (1 + FEE); l1 = w["l1"]
        for e in EX:
            ex = None; pk = c[i]
            for j in range(i + 1, n - 1):
                pk = max(pk, c[j]); stop = c[j] < l1; why = False
                if e == "현재: 음봉2연속+손절": why = (not g[j]) and (not g[j-1]) and j != i
                elif e == "음봉3연속+손절": why = j >= i + 3 and not g[j] and not g[j-1] and not g[j-2]
                elif e == "음봉4연속+손절": why = j >= i + 4 and not (g[j] or g[j-1] or g[j-2] or g[j-3])
                elif e == "종가<10일선+손절": why = c[j] < m10[j]
                elif e == "종가<20일선+손절": why = c[j] < m20[j]
                elif e == "종가<50일선+손절": why = c[j] < m50[j]
                elif e == "고점대비-8%(트레일링)+손절": why = c[j] < pk * 0.92
                elif e == "고점대비-12%(트레일링)+손절": why = c[j] < pk * 0.88
                elif e == "주봉 하이킨아시 음봉 전환+손절": why = (not wg[j]) and wg[j-1]
                elif e == "손절 없이 음봉2연속": stop = False; why = (not g[j]) and (not g[j-1]) and j != i
                elif e == "10일 보유+손절": why = j - i >= 10
                elif e == "21일 보유+손절": why = j - i >= 21
                elif e == "63일 보유+손절": why = j - i >= 63
                if stop or why: ex = (o[j+1] * (1 - FEE) / ent - 1, j + 1 - k0); break
            if ex: R[e].append(ex[0]); H[e].append(ex[1])
        i += 8                                              # 겹치는 거래 줄이기 위해 신호 후 8일은 건너뜀
print("무작위 %d개 상장 종목(소형주·적자주 포함, 상장폐지 종목은 야후에 없어 빠짐) · 1234(W자) 신호 다음날 시가, 수수료 0.25%%씩\n" % len(LIST))
for e in EX:
    a = np.array(R[e]); hh = np.array(H[e])
    if len(a) == 0: continue
    print("%-30s n=%5d 승률 %4.1f%% 평균 %5.2f%% 중앙 %5.2f%% 평균이익 %5.1f%% 평균손실 %5.1f%% 최악 %6.1f%% 보유 %4.1f일 합산(복리무시) %7.0f%%" % (e, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100 if (a > 0).any() else 0, a[a <= 0].mean()*100 if (a <= 0).any() else 0, a.min()*100, hh.mean(), a.sum()*100))
