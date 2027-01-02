# [A] meta_each 주봉봇 시험의 미래 정보 누수 수정 재시험 (진입 주 금요일 종가까지 보던 것 → 신호 주 금요일까지만)
# [B] 주봉봇을 실제처럼(동시 5종목·신규 매수 제외 규칙·3개월 상승률 순) 계좌 단위로 재현하고, 미리 정한 개선안 비교
#     규칙 고르기 = 2007~2016 만 보고 / 확인 = 2017~2026. 체결 = 신호 다음 주 시가, 수수료 한쪽 0.25%
import warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
# ---------- A ----------
src = open("tools/meta_each.py", encoding="utf-8").read()
head, tail = src.split("ALL = D.copy()")
head = head.split("parts = []")[0] + "parts = []\n" + [l for l in head.splitlines() if l.startswith("r2 = ")][0] + "\n" + "T = pd.concat" + head.split("T = pd.concat")[1]
def partA(shift):
    s = head.replace("def feats(t, dt):", f"def feats(t, dt):\n    dt = dt - pd.Timedelta(days={shift})")
    ns = {}; exec(s, ns)
    ns["D"] = ns["D"][ns["D"].m == "주봉봇"].reset_index(drop=True)
    ns["rep"]("주봉봇 개발 2016~2024", "ens", range(2016, 2025), 60); ns["rep"]("주봉봇 마지막 2025~2026", "ens", range(2025, 2027), 60)
print("##### A-1. 고치기 전 (누수 있음)"); partA(0)
print("\n##### A-2. 고친 뒤 (신호 주 금요일까지만 봄)"); partA(7)
# ---------- B ----------
FEE = 0.0025
g0 = open("tools/gc_slope.py", encoding="utf-8").read().split("FEE = 0.0025")[0]; ns = {}; exec(g0, ns)
WIDE = sorted(set(ns["T"]) - {"ON CRSP"})
BOT = "QQQ SMH IWM XLF XLE XLV XLK GLD NVDA MSFT GOOGL AMZN META AVGO LLY JPM AAPL TSLA TSM AMD NFLX COST V UNH XOM BRK-B ORCL CRM ADBE NOW UBER PLTR MU QCOM ASML AMAT ANET PANW CRWD COIN HD WMT KO PG MCD MA BAC GS ABBV JNJ MRK ISRG CAT GE LMT DIS CVX NKE BA IBM CSCO".split()
allt = sorted(set(WIDE) | set(BOT) | {"SPY", "QQQ"}); raw = {}
for i in range(0, len(allt), 40):
    p = allt[i:i+40]
    try: d = yf.download(p, start="2004-01-01", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in p:
        try:
            x = d[t][["Open", "High", "Low", "Close"]].dropna()
            if len(x) > 300: raw[t] = x
        except Exception: pass
def ha(W):
    o, h, l, c = [W[k].values for k in ("Open", "High", "Low", "Close")]; g = np.zeros(len(c), bool); ho = hc = 0
    for i in range(len(c)):
        nc = (o[i]+h[i]+l[i]+c[i])/4; ho = (o[i]+c[i])/2 if i == 0 else (ho+hc)/2; hc = nc; g[i] = hc > ho
    return pd.Series(g, W.index)
AG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
IDX = raw["SPY"].resample("W-FRI").last().index; IDX = IDX[:-1] if IDX[-1] > raw["SPY"].index[-1] else IDX
def build(t):
    x = raw[t]; W = x.resample("W-FRI").agg(AG).dropna(); c = x.Close; s2 = c.rolling(200).mean()
    down = (c < s2) & (s2 / s2.shift(120) - 1 < .03) & (c / c.shift(250) - 1 < .15)
    low = x.Low.rolling(65).min() <= x.Low.rolling(185).min().shift(65)
    M = x.resample("ME").agg(AG).dropna(); mg = ha(M)
    d = pd.DataFrame({"down": down, "low": low, "m63": c / c.shift(65) - 1, "m126": c / c.shift(126) - 1, "vol": np.log(c).diff().rolling(63).std()}).resample("W-FRI").last().reindex(W.index)
    mred = (~mg).reindex(W.index, method="ffill").fillna(True)
    g = ha(W); wc = W.Close
    r = pd.DataFrame({"o": W.Open, "c": wc, "g": g, "g1": g.shift(1), "ok": ~(d.down.fillna(False).astype(bool) | d.low.fillna(False).astype(bool) | mred.astype(bool)) & (np.arange(len(W)) >= 52),
        "m63": d.m63, "m126": d.m126, "rv": d.m63 / d.vol, "s20": wc > wc.rolling(20).mean(), "s40": wc > wc.rolling(40).mean()})
    return r.reindex(IDX)
B = {t: build(t) for t in raw}
spw = B["SPY"].c; MK = (spw > spw.rolling(40).mean()).values
def mats(L):
    L = [t for t in L if t in B]; f = lambda k, dt=float: np.column_stack([B[t][k].values.astype(float) for t in L])
    return L, {k: f(k) for k in ("o", "c", "g", "g1", "ok", "m63", "m126", "rv", "s20", "s40")}
def sim(M, exit="ha", slots=5, rank="m63", gate=False, tp=None, flip=False, seed=None, y0=2007, y1=2026):
    o, c, g = M["o"], M["c"], M["g"] == 1; S = M[rank]; ok = M["ok"] == 1; n, m = c.shape
    a = np.searchsorted(IDX, pd.Timestamp(y0, 1, 1)); b = np.searchsorted(IDX, pd.Timestamp(y1, 12, 31)); b = min(b, n)
    rng = np.random.default_rng(seed) if seed is not None else None
    cash = 1.0; pos = {}; eq = []; tr = []; last = {}
    for i in range(a, b):
        # i-1주 마감 신호 → i주 시가 체결
        k = i - 1; sell = []
        for j, p in pos.items():
            if np.isnan(c[k, j]) or np.isnan(o[i, j]): continue
            if exit == "ha": out = not g[k, j]
            elif exit == "ha2": out = not g[k, j] and not g[k-1, j]
            elif exit == "s20": out = M["s20"][k, j] != 1
            else: out = M["s40"][k, j] != 1
            if out: sell.append(j)
            elif tp and not p["h"] and c[k, j] >= p["e"] * (1 + tp):
                q = p["q"] / 2; cash += q * o[i, j] * (1-FEE); p["got"] += q * o[i, j] * (1-FEE); p["q"] -= q; p["h"] = True
        for j in sell:
            p = pos.pop(j); v = p["q"] * o[i, j] * (1-FEE); cash += v; tr.append((IDX[i], (p["got"] + v) / p["cost"] - 1, i - p["i"]))
        val = cash + sum(p["q"] * (o[i, j] if not np.isnan(o[i, j]) else last[j]) for j, p in pos.items())
        free = slots - len(pos)
        if free > 0 and (not gate or MK[k]):
            cand = g[k] & ok[k] & ~np.isnan(S[k]) & ~np.isnan(o[i])
            if flip: cand &= M["g1"][k] == 0
            if exit in ("s20", "s40"): cand &= M[exit][k] == 1
            cj = [j for j in np.where(cand)[0] if j not in pos and j not in sell]
            if rng is not None: rng.shuffle(cj)
            else: cj.sort(key=lambda j: -S[k, j])
            for j in cj[:free]:
                v = min(val / slots, cash)
                if v <= val * .02: break
                cash -= v; pos[j] = dict(q=v * (1-FEE) / o[i, j], e=o[i, j], cost=v, got=0.0, h=False, i=i)
        for j in pos:
            if not np.isnan(c[i, j]): last[j] = c[i, j]
            last.setdefault(j, o[i, j])
        eq.append(cash + sum(p["q"] * last[j] for j, p in pos.items()))
    return pd.Series(eq, IDX[a:b]), pd.DataFrame(tr, columns=["d", "r", "w"])
def st(e):
    e = e / e.iloc[0]; r = e.pct_change().dropna(); y = len(r) / 52.18
    return (e.iloc[-1] ** (1/y) - 1) * 100, (e / e.cummax() - 1).min() * 100, r.mean() / r.std() * np.sqrt(52)
V = {"0 현재 규칙": {}, "1 시장<200일선이면 새로 안 삼": dict(gate=True), "2 음봉 2주 연속에 매도": dict(exit="ha2"), "3 20주선 이탈에 매도": dict(exit="s20"), "4 40주선 이탈에 매도": dict(exit="s40"),
     "5 +10%에 절반 익절": dict(tp=.10), "6 10종목으로 나눔": dict(slots=10), "7 순위=상승률/흔들림": dict(rank="rv"), "8 순위=6개월 상승률": dict(rank="m126"), "9 양봉 전환 첫 주만": dict(flip=True),
     "10 = 1+4": dict(gate=True, exit="s40"), "11 = 1+4+8": dict(gate=True, exit="s40", rank="m126"), "12 = 1+4+6+8": dict(gate=True, exit="s40", rank="m126", slots=10), "13 = 1+3+6+7": dict(gate=True, exit="s20", rank="rv", slots=10),
     "14 = 4+5+6": dict(exit="s40", tp=.10, slots=10)}
P = [("고르기 2007~16", 2007, 2016), ("확인 2017~26", 2017, 2026), ("최근 2025~26", 2025, 2026)]
def ew(M, a, b):
    r = pd.DataFrame(M["c"], IDX).pct_change(fill_method=None).clip(-.9, 3); return (1 + r.mean(axis=1)).cumprod()[str(a):str(b)]
for nm, L in (("봇 목록 62종목", BOT), ("넓은 목록 (S&P급)", WIDE)):
    L, M = mats(L); print(f"\n\n##### B. {nm} · 자료 있는 종목 {len(L)}"); res = {}
    for pn, a, b in P:
        print(f"\n[{pn}]  연수익 | 최대낙폭 | 샤프 | 거래수 승률 거래당평균 보유주")
        for bn, e in (("SPY 그냥 보유", B["SPY"].c[str(a):str(b)]), ("QQQ 그냥 보유", B["QQQ"].c[str(a):str(b)]), ("같은 목록 전부 똑같이 보유", ew(M, a, b))):
            s = st(e); print(f"  {bn:24s} {s[0]:6.1f}% {s[1]:6.1f}% {s[2]:5.2f}")
        for vn, kw in V.items():
            e, t = sim(M, y0=a, y1=b, **kw); s = st(e); res[(pn, vn)] = (s, e)
            print(f"  {vn:24s} {s[0]:6.1f}% {s[1]:6.1f}% {s[2]:5.2f} | {len(t):4d} {(t.r>0).mean()*100:4.1f}% {t.r.mean()*100:5.2f}% {t.w.mean():4.1f}")
    p0, p1 = P[0][0], P[1][0]; best = max((v for v in V), key=lambda v: res[(p0, v)][0][2])
    a = res[(p1, best)][1].pct_change().dropna().values; z = res[(p1, "0 현재 규칙")][1].pct_change().dropna().values; d = a - z; rng = np.random.default_rng(0); bl = 13; k = len(d) // bl
    bs = np.array([np.concatenate([d[s:s+bl] for s in rng.integers(0, len(d)-bl, k)]).mean() for _ in range(4000)])
    print(f"\n  >> 2007~16 샤프 1등 = {best} | 확인 기간 현재 규칙보다 연 {d.mean()*52*100:+.1f}%p, 못 이길 확률 {(bs<=0).mean():.3f}")
    for vn in ("0 현재 규칙", best):
        q = np.array([st(sim(M, y0=2017, y1=2026, seed=s, **V[vn])[0])[0] for s in range(60)])
        print(f"  >> [{vn}] 종목 순위를 무작위로 했을 때 확인 기간 연수익 중앙 {np.median(q):.1f}% (5~95%: {np.percentile(q,5):.1f}~{np.percentile(q,95):.1f}) · 실제 순위 {res[(p1,vn)][0][0]:.1f}%")
    ya = {v: res[(p1, v)][1].resample("YE").last() for v in ("0 현재 규칙", best)}
    print("  >> 연도별 수익(현재 / 1등):", "  ".join(f"{i.year}: {x*100:.0f}/{y*100:.0f}" for i, x, y in zip(ya[best].index, (ya["0 현재 규칙"] / ya["0 현재 규칙"].shift(1).fillna(1) - 1), (ya[best] / ya[best].shift(1).fillna(1) - 1))))
