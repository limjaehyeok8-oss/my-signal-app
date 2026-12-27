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
EX = ["(기준) 음봉2연속+손절", "시간손절: 15일 안 오르면 매도, 오르면 20일선", "분할: 2R에 절반익절, 나머지 20일선",
      "20일선 2일 연속 이탈", "50일선 이탈", "50일선 2일 연속 이탈", "200일선 이탈", "터틀: 55일 저가 이탈",
      "샹들리에: 고점-5×ATR", "단계 조임: 4ATR→수익20%↑3ATR→50%↑2ATR", "20/50일선 데드크로스", "주봉 하이킨 음봉 2연속",
      "분할: 2R 절반, 나머지 샹들리에4ATR", "분할: 2R 절반, 나머지 50일선", "시간손절 + 샹들리에 4ATR", "고점-12% + 15일 안 오르면 매도"]
def atr_arr(h, l, c, n=22):
    tr = np.maximum(h - l, np.maximum(abs(h - np.roll(c, 1)), abs(l - np.roll(c, 1)))); tr[0] = h[0] - l[0]
    return pd.Series(tr).rolling(n).mean().values
def run(LIST, title):
    R = {e: [] for e in EX}; H = {e: [] for e in EX}
    for t in LIST:
        try:
            d = load(t)
            if len(d) < 300: continue
        except Exception: continue
        o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
        g = ha_green(o, h, l, c)
        m20 = d.Close.rolling(20).mean().values; at = atr_arr(h, l, c)
        wk = d.Close.resample("W-FRI").last().rolling(10).mean().reindex(d.index, method="ffill").values
        lo10 = pd.Series(l).rolling(10).min().shift(1).values; lo20 = pd.Series(l).rolling(20).min().shift(1).values
        m50 = d.Close.rolling(50).mean().values; m200 = d.Close.rolling(200).mean().values; lo55 = pd.Series(l).rolling(55).min().shift(1).values
        W = d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        wg = pd.Series(ha_green(W.Open.values, W.High.values, W.Low.values, W.Close.values), index=W.index).astype(float).reindex(d.index, method="ffill").shift(0).values
        wg_prev = pd.Series(ha_green(W.Open.values, W.High.values, W.Low.values, W.Close.values), index=W.index).astype(float).shift(1).reindex(d.index, method="ffill").values
        i = 60
        while i < n - 2:
            w = w1234(g, l, i)
            if not w: i += 1; continue
            k0 = i + 1; ent = o[k0] * (1 + FEE); l1 = w["l1"]; entry_px = o[k0]
            risk = max(entry_px - l1, entry_px * 0.04)
            for e in EX:
                ex = None; pk = c[i]; half = None
                for j in range(i + 1, n - 1):
                    pk = max(pk, c[j]); stop = c[j] < l1; why = False
                    if e.startswith("(기준)"): why = (not g[j]) and (not g[j-1]) and j != i
                    elif e.startswith("시간손절: 15일"): why = (j - i >= 15 and c[j] < entry_px) or (j - i >= 15 and c[j] < m20[j])
                    elif e == "분할: 2R에 절반익절, 나머지 20일선":
                        if half is None and c[j] >= entry_px + 2 * risk: half = (o[j+1] * (1 - FEE) / ent - 1)
                        if half is not None: stop = False; why = c[j] < m20[j]
                    elif e == "20일선 2일 연속 이탈": why = c[j] < m20[j] and c[j-1] < m20[j-1]
                    elif e == "50일선 이탈": why = c[j] < m50[j]
                    elif e == "50일선 2일 연속 이탈": why = c[j] < m50[j] and c[j-1] < m50[j-1]
                    elif e == "200일선 이탈": why = (not np.isnan(m200[j])) and c[j] < m200[j]
                    elif e == "터틀: 55일 저가 이탈": why = (not np.isnan(lo55[j])) and c[j] < lo55[j]
                    elif e == "샹들리에: 고점-5×ATR": why = c[j] < pk - 5 * at[j]
                    elif e.startswith("단계 조임"):
                        gain = pk / entry_px - 1; mult = 2 if gain >= 0.5 else 3 if gain >= 0.2 else 4
                        why = c[j] < pk - mult * at[j]
                    elif e == "20/50일선 데드크로스": why = (not np.isnan(m50[j])) and m20[j] < m50[j] and m20[j-1] >= m50[j-1]
                    elif e == "주봉 하이킨 음봉 2연속": why = (wg[j] == 0) and (wg_prev[j] == 0) and (j - i > 10)
                    elif e == "분할: 2R 절반, 나머지 샹들리에4ATR":
                        if half is None and c[j] >= entry_px + 2 * risk: half = (o[j+1] * (1 - FEE) / ent - 1)
                        if half is not None: stop = False; why = c[j] < pk - 4 * at[j]
                    elif e == "분할: 2R 절반, 나머지 50일선":
                        if half is None and c[j] >= entry_px + 2 * risk: half = (o[j+1] * (1 - FEE) / ent - 1)
                        if half is not None: stop = False; why = (not np.isnan(m50[j])) and c[j] < m50[j]
                    elif e == "시간손절 + 샹들리에 4ATR": why = (j - i >= 15 and c[j] < entry_px) or c[j] < pk - 4 * at[j]
                    elif e == "고점-12% + 15일 안 오르면 매도": why = c[j] < pk * 0.88 or (j - i >= 15 and c[j] < entry_px)
                    if stop or why:
                        r = o[j+1] * (1 - FEE) / ent - 1
                        if half is not None: r = 0.5 * half + 0.5 * r
                        ex = (r, j + 1 - k0); break
                if ex: R[e].append(ex[0]); H[e].append(ex[1])
            i += 8
    print("\n[%s] 진입=현재 봇 신호(1234·W자) 다음날 시가, 수수료 0.25%%씩" % title)
    print("매도 방식 | 거래수 | 승률 | 평균 | 중앙 | 평균이익/평균손실 | 보유일 | 최악 | 하위10%")
    for e in EX:
        a = np.array(R[e]); hh = np.array(H[e])
        if len(a) < 30: continue
        print("%s | %d | %.1f%% | %+.2f%% | %+.2f%% | %+.1f%% / %.1f%% | %.0f일 | %.0f%% | %.0f%%" % (e, len(a), (a > 0).mean()*100, a.mean()*100, np.median(a)*100, a[a > 0].mean()*100 if (a > 0).any() else 0, a[a <= 0].mean()*100 if (a <= 0).any() else 0, hh.mean(), a.min()*100, np.percentile(a, 10)*100))
run(LIST, "우량주 86개")
if RAND: run(RAND, "무작위 상장 종목 %d개" % len(RAND))
