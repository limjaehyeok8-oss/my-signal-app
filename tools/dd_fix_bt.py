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

import datetime
MAXPOS = 20
def atr_arr(h, l, c, n=14):
    pc = np.roll(c, 1); tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); tr[0] = h[0] - l[0]
    return pd.Series(tr).rolling(n).mean().values
spy = yf.download("SPY", start="2011-01-01", auto_adjust=True, progress=False)
spy.columns = [x[0] if isinstance(x, tuple) else x for x in spy.columns]
spy = spy[["Open", "Close"]].dropna(); spy["ma200"] = spy.Close.rolling(200).mean()
CAL = [d for d in spy.index if d >= pd.Timestamp("2013-01-01")]
D = {}; TR = {"분할": [], "6개월": []}
for t in LIST:
    try:
        d = load(t)
        if len(d) < 300: continue
    except Exception: continue
    D[t] = d
    o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); idx = d.index
    g = ha_green(o, h, l, c); m20 = d.Close.rolling(20).mean().values; at = atr_arr(h, l, c)
    wk = d.Close.resample("W-FRI").last().rolling(10).mean().reindex(idx, method="ffill").values
    for i in range(60, n - 2):
        w = w1234(g, l, i)
        if not w: continue
        k0 = i + 1; ep = o[k0]; l1 = w["l1"]; risk = max(ep - l1, ep * 0.04); atrp = at[i] / c[i] if at[i] == at[i] else 0.03
        for kind in ("분할", "6개월"):
            half = None; ex = None
            for j in range(i + 1, n - 1):
                stop = False; why = False
                if kind == "분할":
                    if half is None:
                        stop = c[j] < l1
                        if c[j] >= ep + 2 * risk: half = o[j+1]
                    else: why = c[j] < wk[j]
                else:
                    stop = c[j] < ep * 0.8; why = j - i >= 126
                if stop or why: ex = (idx[j+1], o[j+1]); break
            if ex: TR[kind].append(dict(t=t, ed=idx[k0], ep=ep, xd=ex[0], xp=ex[1], half=half, atrp=atrp))
print("거래 후보", {k: len(v) for k, v in TR.items()})
def sim(trs, mkt_filter=False, mkt_exit=False, atr_size=False, eq_cut=False, w0=0.05):
    ev_in = {}; 
    for x in trs: ev_in.setdefault(x["ed"], []).append(x)
    cash = 1.0; pos = {}; eq = []; peak = 1.0; n_tr = 0; avgpos = []
    sp = spy.reindex(CAL)
    prev_ok = True; prev_eq = 1.0
    for di, d in enumerate(CAL):
        prev = spy.index[spy.index.get_loc(d) - 1]; ok = spy.at[prev, "Close"] > spy.at[prev, "ma200"] if spy.at[prev, "ma200"] == spy.at[prev, "ma200"] else True
        # exits
        for t, p in list(pos.items()):
            tr = p["tr"]; sell = None
            if d >= tr["xd"]: sell = tr["xp"] if d == tr["xd"] else (D[t].Open.get(d, tr["xp"]))
            elif mkt_exit and not ok: sell = D[t].Open.get(d, None)
            if sell is not None and sell == sell:
                cash += p["sh"] * sell * (1 - FEE); del pos[t]
        if mkt_exit and not ok: pass
        for x in ev_in.get(d, []):
            if x["t"] in pos or len(pos) >= MAXPOS: continue
            if (mkt_filter or mkt_exit) and not ok: continue
            w = w0
            if atr_size: w = min(0.10, 0.01 / max(0.02, 2 * x["atrp"]))
            if eq_cut and prev_eq < peak * 0.95: w *= 0.5
            amt = min(cash, prev_eq * w)
            if amt < 0.002: continue
            sh = amt / (x["ep"] * (1 + FEE)); cash -= amt; pos[x["t"]] = dict(sh=sh, tr=x); n_tr += 1
        val = cash + sum(p["sh"] * (D[t].Close.asof(d) if d in D[t].index or True else 0) for t, p in pos.items())
        prev_eq = val; peak = max(peak, val); eq.append(val); avgpos.append(len(pos))
    eq = np.array(eq); dd = (eq / np.maximum.accumulate(eq) - 1).min()
    yrs = len(eq) / 252; cagr = eq[-1] ** (1 / yrs) - 1
    ye = pd.Series(eq, index=CAL[:len(eq)]).resample("YE").last().pct_change().dropna()
    return cagr, dd, ye.min(), n_tr, np.mean(avgpos), eq[-1]
VARS = [("기본(종목당 5%, 최대 20종목)", {}), ("① 시장필터: SPY가 200일선 위일 때만 매수", dict(mkt_filter=True)),
        ("② ①+SPY가 200일선 밑이면 전량 매도", dict(mkt_exit=True)), ("③ 변동성 비중(손절 2ATR에 1% 리스크)", dict(atr_size=True)),
        ("④ 계좌가 고점 대비 -5% 넘게 빠지면 비중 절반", dict(eq_cut=True)), ("⑤ ①+③", dict(mkt_filter=True, atr_size=True)),
        ("⑥ ②+③+④", dict(mkt_exit=True, atr_size=True, eq_cut=True))]
s = spy.reindex(CAL).Close.values; sd = (s / np.maximum.accumulate(s) - 1).min()
print("\n기준: SPY 그냥 보유 연 %.1f%% 최대낙폭 %.0f%%" % (((s[-1] / s[0]) ** (252 / len(s)) - 1) * 100, sd * 100))
for kind in ("분할", "6개월"):
    print("\n[매도=%s] 우량주 86개 포트폴리오, 2013~현재" % ("분할익절(+2R 절반, 나머지 10주선)" if kind == "분할" else "6개월 보유+손절-20%"))
    print("방식 | 연수익 | 최대낙폭 | 최악 연도 | 거래수 | 평균 보유종목 | 연수익÷낙폭")
    for nm, kw in VARS:
        c_, dd, wy, nt, ap, fe = sim(TR[kind], **kw)
        print("%s | %+.1f%% | %.0f%% | %+.0f%% | %d | %.1f | %.2f" % (nm, c_ * 100, dd * 100, wy * 100, nt, ap, c_ / abs(dd) if dd else 0))
