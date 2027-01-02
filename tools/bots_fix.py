# 일봉봇(1234)·모멘텀봇·레버리지봇을 지금 규칙 그대로 계좌 단위로 재현하고, 미리 정한 매수·매도 개선안 비교
# 고르기 = 앞 기간만 / 확인 = 뒤 기간. 신호 = 그날 종가까지, 체결 = 다음 날 시가, 수수료 한쪽 0.25%, 동시 5종목(레버리지 2종목)
import warnings, re, json, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore"); FEE = .0025
js = open("gs/Bot.gs", encoding="utf-8").read(); LST = lambda n: re.findall(r'"([A-Z\-]+)"', re.search(r"var " + n + r" = \[(.*?)\]", js, re.S).group(1))
W_, D_ = LST("BOT_W_LIST"), LST("BOT_D_LIST"); M_ = list(dict.fromkeys(W_ + D_))
ns = {}; exec(open("tools/gc_slope.py", encoding="utf-8").read().split("FEE = 0.0025")[0], ns); WIDE = sorted(set(ns["T"]))
src = open("tools/bot1234_bt.py", encoding="utf-8").read(); f12 = {}; exec("def ha_green" + src.split("def ha_green")[1].split("def load")[0], f12)
AG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}; raw = {}
allt = sorted(set(M_) | set(WIDE) | {"SPY", "QQQ", "TQQQ", "SOXL", "SOXX"})
for i in range(0, len(allt), 40):
    try: d = yf.download(allt[i:i+40], start="2001-08-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in allt[i:i+40]:
        try: x = d[t][list(AG)].dropna()
        except Exception: continue
        if len(x) > 300: raw[t] = x
IDX = raw["SPY"].index
def mred(x):
    M = x.resample("ME").agg(AG).dropna(); return (~pd.Series(f12["ha_green"](*[M[k].values for k in AG]), M.index)).reindex(x.index, method="ffill").fillna(True).astype(bool)
def build(t):
    x = raw[t]; o, h, l, c = [x[k] for k in AG]; s2 = c.rolling(200).mean(); n = len(c)
    down = (c < s2) & (s2 / s2.shift(120) - 1 < .03) & (c / c.shift(250) - 1 < .15); low = l.rolling(65).min() <= l.rolling(185).min().shift(65)
    g = f12["ha_green"](o.values, h.values, l.values, c.values); L = l.values; l1 = np.full(n, np.nan)
    for i in range(60, n):
        if g[i] and not g[i-1]:
            w = f12["w1234"](g, L, i)
            if w: l1[i] = w["l1"]
    rare = (c > h.rolling(55).max().shift(1)).rolling(10).max().fillna(0); good = (c >= .95 * h.rolling(250, min_periods=119).max().shift(1)) | (c / c.shift(60) - 1 >= .1)
    gr = np.where(rare > 0, 2, np.where(good, 1, 0)); R = {"o": o, "c": c, "ok": ~(down | low | mred(x)), "l1": l1, "gr": gr, "m126": c / c.shift(126) - 1, "m12": c.shift(21) / c.shift(252) - 1, "vol": np.log(c).diff().rolling(63).std()}
    for k in (20, 50, 100, 200): R[f"s{k}"] = c.rolling(k).mean()
    return pd.DataFrame(R, index=x.index).astype(float).reindex(IDX)
B = {}
for t in raw: B[t] = build(t)
sp = raw["SPY"].Close; MK = (sp > sp.rolling(200).mean()).values; FRI = np.r_[IDX.to_period("W-FRI")[1:] != IDX.to_period("W-FRI")[:-1], True]
KEYS = ["o", "c", "ok", "l1", "gr", "m126", "m12", "vol", "s20", "s50", "s100", "s200"]
def mats(L): L = [t for t in L if t in B]; return L, {k: np.column_stack([B[t][k].values for t in L]) for k in KEYS}
def sub(M, cols): return {k: v[:, cols] for k, v in M.items()}
def loop(M, y0, y1, slots, exits, cands):
    o, c = M["o"], M["c"]; a, b = IDX.searchsorted(pd.Timestamp(y0, 1, 1)), IDX.searchsorted(pd.Timestamp(y1, 12, 31), side="right"); cash = 1.0; pos = {}; eq = []; tr = []
    for i in range(a, b):
        k = i - 1; sold = set()
        for j in list(pos):
            p = pos[j]
            if np.isnan(c[k, j]) or np.isnan(o[i, j]): continue
            e = exits(M, k, j, p)
            if e == "half": v = p["q"] / 2 * o[i, j] * (1-FEE); cash += v; p["got"] += v; p["q"] /= 2; p["h"] = 1
            elif e: v = p["q"] * o[i, j] * (1-FEE); cash += v; tr.append(((p["got"] + v) / p["cost"] - 1, i - p["i"])); del pos[j]; sold.add(j)
        free = slots - len(pos)
        if free > 0:
            val = cash + sum(p["q"] * (o[i, j] if o[i, j] == o[i, j] else p["x"]) for j, p in pos.items())
            for j in cands(M, k):
                if free <= 0: break
                if j in pos or j in sold or np.isnan(o[i, j]): continue
                v = min(val / slots, cash)
                if v < val * .02: break
                cash -= v; l1 = M["l1"][k, j]; e = o[i, j]; pos[j] = dict(q=v * (1-FEE) / e, e=e, cost=v, got=0., h=0, i=i, x=e, l1=l1, t2=e + 2 * max(e - l1, e * .04) if l1 == l1 else np.inf, r=0); free -= 1
        for j, p in pos.items():
            if c[i, j] == c[i, j]: p["x"] = c[i, j]
        eq.append(cash + sum(p["q"] * p["x"] for p in pos.values()))
    return pd.Series(eq, IDX[a:b]), np.array(tr).reshape(-1, 2)
# ---- 일봉봇
def dbot(exit="cur", up=False, gate=False, rank="gr", ming=0):
    def ex(M, k, j, p):
        c = M["c"][k, j]
        if exit == "trend":                                       # 첫 바닥 손절 + 200일선을 깨면(금요일 종가) 매도, 익절 없음
            return c < p["l1"] or (FRI[k] and c < M["s200"][k, j])
        if exit in ("cur", "h50", "h100"):
            if not p["h"]: return True if c < p["l1"] else "half" if c >= p["t2"] else False
            return c < M[{"cur": "s20", "h50": "s50", "h100": "s100"}[exit]][k, j]
        if c >= p["t2"]: p["r"] = 1                               # n50/n100: 절반 익절 없이, 2R 도달 뒤부터 이동평균 이탈 매도
        return c < M[{"n50": "s50", "n100": "s100"}[exit]][k, j] if p["r"] else c < p["l1"]
    def ca(M, k):
        if gate and not MK[k]: return []
        z = (M["l1"][k] == M["l1"][k]) & (M["ok"][k] == 1) & (M["gr"][k] >= ming)
        if up or exit == "trend": z &= M["c"][k] > M["s200"][k]
        J = np.where(z)[0]; rk = M["c"][k] / M["l1"][k] - 1
        return sorted(J, key=(lambda j: (-M["gr"][k, j], rk[j])) if rank == "gr" else (lambda j: -np.nan_to_num(M["m126"][k, j], nan=-9)))
    return ex, ca
# ---- 모멘텀봇
def mbot(ma="s50", lim=15, rank="m126", wk=False, gate=False, ok=False):
    memo = {}
    def rk(M, k):
        if memo.get("id") != (id(M), k):
            c = M["c"][k]; z = (c > M[ma][k]) & (c > M["s200"][k]) & (M["m126"][k] > 0); s = M["m126"][k] / M["vol"][k] if rank == "rv" else M[rank][k]; z &= s == s; J = np.where(z)[0]; J = J[np.argsort(-s[J])]; memo.update(id=(id(M), k), J=J, R={j: q + 1 for q, j in enumerate(J)})
        return memo["J"], memo["R"]
    def ex(M, k, j, p): 
        if wk and not FRI[k]: return False
        return rk(M, k)[1].get(j, 999) > lim
    def ca(M, k):
        if (gate and not MK[k]) or (wk and not FRI[k]): return []
        return [j for j in rk(M, k)[0] if not ok or M["ok"][k, j] == 1]
    return ex, ca
def st(e): r = e.pct_change().dropna(); return ((e.iloc[-1] / e.iloc[0]) ** (252 / len(r)) - 1) * 100, (e / e.cummax() - 1).min() * 100, r.mean() / r.std() * 252 ** .5
DV = {"0 현재": {}, "1 절반익절 뒤 50일선": dict(exit="h50"), "2 절반익절 뒤 100일선": dict(exit="h100"), "3 익절 없이 2R뒤 50일선": dict(exit="n50"), "4 익절 없이 2R뒤 100일선": dict(exit="n100"), "5 200일선 깨면 매도": dict(exit="trend"),
      "6 200일선 위만 매수": dict(up=True), "7 시장 약하면 안 삼": dict(gate=True), "8 순위=6개월상승률": dict(rank="m"), "9 좋음·레어만": dict(ming=1), "10 = 5+8": dict(exit="trend", rank="m"), "11 = 4+6+8": dict(exit="n100", up=True, rank="m"), "12 = 2+7+9": dict(exit="h100", gate=True, ming=1), "13 = 5+7+8": dict(exit="trend", gate=True, rank="m")}
MV = {"0 현재": {}, "1 50일선 대신 100일선": dict(ma="s100"), "2 50일선 대신 200일선": dict(ma="s200"), "3 금요일에만 판단": dict(wk=True), "4 30위 밖이면 매도": dict(lim=30), "5 시장 약하면 안 삼": dict(gate=True), "6 순위=12개월(최근1달 뺌)": dict(rank="m12"), "7 순위=상승률/흔들림": dict(rank="rv"),
      "8 월봉음봉·신저가 제외": dict(ok=True), "9 = 2+3": dict(ma="s200", wk=True), "10 = 2+3+4": dict(ma="s200", wk=True, lim=30), "11 = 1+3+4": dict(ma="s100", wk=True, lim=30), "12 = 2+3+4+5": dict(ma="s200", wk=True, lim=30, gate=True), "13 = 2+3+4+7": dict(ma="s200", wk=True, lim=30, rank="rv")}
P = [("고르기 07~16", 2007, 2016), ("확인 17~26", 2017, 2026), ("최근 25~26", 2025, 2026)]
def study(title, L, mk, V):
    L, M = mats(L); print(f"\n\n##### {title} · {len(L)}종목"); S = {}
    for pn, a, b in P:
        e = (1 + pd.DataFrame(M["c"], IDX).pct_change(fill_method=None).clip(-.9, 3).mean(axis=1)).cumprod()[str(a):str(b)]; s = st(e)
        print(f"\n[{pn}] 연수익 | 최대낙폭 | 샤프 | 거래수 승률 거래당 보유일\n  {'같은 목록 전부 보유':22s} {s[0]:6.1f}% {s[1]:6.1f}% {s[2]:5.2f}")
        for vn, kw in V.items():
            e, t = loop(M, a, b, 5, *mk(**kw)); s = st(e); S[pn, vn] = s
            print(f"  {vn:22s} {s[0]:6.1f}% {s[1]:6.1f}% {s[2]:5.2f} | {len(t):4d} {(t[:,0]>0).mean()*100:4.1f}% {t[:,0].mean()*100:5.2f}% {t[:,1].mean():4.0f}")
    top = sorted(V, key=lambda v: -S[P[0][0], v][2])[:2]; rng = np.random.default_rng(3); C = [rng.choice(len(L), len(L) // 2, replace=False) for _ in range(30)]; R = {}
    for v in ["0 현재"] + [v for v in top if v != "0 현재"]:
        q = []
        for cc in C: m = sub(M, cc); e, t = loop(m, 2017, 2026, 5, *mk(**V[v])); q.append((*st(e), (t[:, 0] > 0).mean() * 100))
        R[v] = np.array(q); d = R[v] - R["0 현재"]
        print(f"  >> {'[앞기간 1·2등] ' if v in top else ''}{v}: 목록 절반 무작위 30번(17~26) 중앙 연 {np.median(R[v][:,0]):.1f}% 낙폭 {np.median(R[v][:,1]):.0f}% 샤프 {np.median(R[v][:,2]):.2f} 승률 {np.median(R[v][:,3]):.0f}% | 현재보다 수익 나은 횟수 {(d[:,0]>0).sum()}/30 · 차이 중앙 {np.median(d[:,0]):+.1f}%p")
study("일봉봇 · 봇 목록", D_, dbot, DV); study("모멘텀봇 · 봇 목록", M_, mbot, MV); study("일봉봇 · 넓은 목록", WIDE, dbot, DV); study("모멘텀봇 · 넓은 목록", WIDE, mbot, MV)
# ---- 레버리지봇: 앞 기간은 QQQ·SOXX 하루 수익 ×3 (비용 연 4% 가정)으로 만든 가짜 TQQQ·SOXL, 2011년부터 실제
def lev(u, r):
    x = raw[u].reindex(IDX).ffill(); pc = x.Close.shift(1); k = .04 / 252; C = (1 + 3 * (x.Close / pc - 1) - k).fillna(1).cumprod(); O = C.shift(1) * (1 + 3 * (x.Open / pc - 1)); H = C.shift(1) * (1 + 3 * (x.High / pc - 1)); Lo = C.shift(1) * (1 + 3 * (x.Low / pc - 1))
    s = pd.DataFrame({"Open": O, "High": H, "Low": Lo, "Close": C}); y = raw[r].reindex(IDX); d0 = raw[r].index[5]; s *= y.Close[d0] / s.Close[d0]; return pd.concat([s[:d0].iloc[:-1], y[d0:]]).dropna()
def rsi(c, n=14):
    d = c.diff(); g = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); l = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean(); return 100 - 100 / (1 + g / l)
V3 = {}
for r, u in (("TQQQ", "QQQ"), ("SOXL", "SOXX")):
    x = lev(u, r); c = x.Close; w = x.resample("W-FRI").agg(AG).dropna(); wr = rsi(w.Close); lo = w.Close.rolling(20).mean() - 2 * w.Close.rolling(20).std(); uc = raw[u].Close.reindex(x.index).ffill(); mr = mred(x); ym = pd.Series(x.index.to_period("M"), x.index)
    V3[r] = pd.DataFrame({"o": x.Open, "c": c, "gap": c / c.rolling(200).mean() - 1, "ug": uc / uc.rolling(200).mean() - 1, "mom": c / c.shift(63) - 1, "uv": np.log(uc).diff().rolling(20).std() * 252 ** .5,
        "low": ((w.Low <= lo) & (wr <= 30)).astype(float).reindex(x.index, method=None).fillna(0), "rsi": wr.reindex(x.index, method="ffill"), "msell": (mr & (mr.index.to_series().dt.month != pd.Series(mr.index, mr.index).shift(1).dt.month)).astype(float), "ur": uc.pct_change()}).reindex(IDX)
def vsim(y0, y1, band=.05, src="gap", lo=True, month=True, slots=2, vmax=None, vt=None):
    a, b = IDX.searchsorted(pd.Timestamp(y0, 1, 1)), IDX.searchsorted(pd.Timestamp(y1, 12, 31), side="right"); cash = 1.; pos = {}; blk = set(); eq = []; tr = []; X = {s: V3[s].to_dict("list") for s in V3}
    for i in range(a, b):
        k = i - 1; f = {s: {q: X[s][q][k] for q in X[s]} for s in X}; sold = set()
        for s in f:
            if f[s][src] <= -band: blk.discard(s)
            if month and f[s]["msell"] == 1: blk.add(s)
        for s in list(pos):
            p = pos[s]; z = f[s]; out = (month and z["msell"] == 1)
            if not out and p["low"]:
                if z["rsi"] > 60: p["low"] = False; out = z[src] < 0
            elif not out: out = z[src] <= -band or (vmax and z["uv"] > vmax * 1.25)
            if out: v = p["q"] * X[s]["o"][i] * (1-FEE); cash += v; tr.append(v / p["cost"] - 1); del pos[s]; sold.add(s)
        val = cash + sum(p["q"] * X[s]["o"][i] for s, p in pos.items())
        up = sorted([s for s in f if f[s][src] >= band and s not in blk and not (vmax and f[s]["uv"] > vmax)], key=lambda s: -f[s]["mom"]); lw = [s for s in f if lo and f[s]["low"] == 1 and s not in up]
        for s in up + lw:
            if s in pos or len(pos) >= slots or s in sold: continue
            v = min(val / slots * (min(1, vt / f[s]["uv"]) if vt else 1), cash)
            if v < val * .02: continue
            cash -= v; pos[s] = dict(q=v * (1-FEE) / X[s]["o"][i], cost=v, low=s in lw)
        eq.append(cash + sum(p["q"] * X[s]["c"][i] for s, p in pos.items()))
    return pd.Series(eq, IDX[a:b]), np.array(tr)
VV = {"0 현재": {}, "1 ±3% 밴드": dict(band=.03), "2 ±8% 밴드": dict(band=.08), "3 원지수(QQQ·SOXX) 200일선 ±0%": dict(src="ug", band=0), "4 원지수 ±2%": dict(src="ug", band=.02), "5 원지수 ±3%": dict(src="ug", band=.03), "6 월봉 매도 없앰": dict(month=False), "7 초저점 매수 없앰": dict(lo=False), "8 6+7": dict(month=False, lo=False), "9 원지수 ±2% + 6": dict(src="ug", band=.02, month=False), "10 원지수 ±3% + 6": dict(src="ug", band=.03, month=False), "11 흔들림 크면 쉼(연30%)": dict(vmax=.3), "12 흔들림 크면 적게 삼(20%)": dict(vt=.2), "13 10+12": dict(src="ug", band=.03, month=False, vt=.2)}
print("\n\n##### 레버리지봇 (앞 기간은 대부분 만든 자료)")
for pn, a, b in (("고르기 03~14", 2003, 2014), ("확인 15~26", 2015, 2026), ("최근 25~26", 2025, 2026)):
    print(f"\n[{pn}] 연수익 | 최대낙폭 | 샤프 | 거래수 승률")
    for s in V3: z = st(V3[s].c[str(a):str(b)].dropna()); print(f"  {s+' 그냥 보유':26s} {z[0]:6.1f}% {z[1]:6.1f}% {z[2]:5.2f}")
    for vn, kw in VV.items(): e, t = vsim(a, b, **kw); z = st(e); print(f"  {vn:26s} {z[0]:6.1f}% {z[1]:6.1f}% {z[2]:5.2f} | {len(t):3d} {(t>0).mean()*100:3.0f}%")
