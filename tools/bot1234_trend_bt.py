# 일봉봇(1234·W자) 규칙 그대로 재현해서 과거 거래 성적과 '잘 간 조건' 비교 (정보 제공용)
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
def st_(c, i, L, k, thr):
    # 앱의 trendParts와 같은 정의: 종가가 L일선 위 + L일선이 k일 전보다 thr% 이상 올랐으면 상승, 반대면 하락, 그 외 횡보
    if i < L + k: return "?"
    m = c[i-L+1:i+1].mean(); mo = c[i-k-L+1:i-k+1].mean(); sl = (m / mo - 1) * 100
    return "상승" if c[i] > m and sl > thr else ("하락" if c[i] < m and sl < -thr else "횡보")
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "High", "Low", "Close"]].dropna()
spy = load("SPY"); spy_up = spy.Close > spy.Close.rolling(200).mean()
rows = []; base = []
for t in LIST:
    try:
        d = load(t)
        if len(d) < 300: continue
    except Exception: continue
    o, h, l, c = [d[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
    g = ha_green(o, h, l, c); ma200 = d.Close.rolling(200).mean().values; hi252 = d.High.rolling(252, min_periods=120).max().values
    atr = (pd.concat([d.High - d.Low, (d.High - d.Close.shift()).abs(), (d.Low - d.Close.shift()).abs()], axis=1).max(axis=1).rolling(14).mean() / d.Close).values
    sp = spy_up.reindex(d.index).ffill().fillna(False).values
    base += list(c[81:] / c[60:-21] - 1)
    pos = None
    for i in range(60, n - 1):
        if pos:
            why = None
            if c[i] < pos["l1"]: why = "손절"
            elif pos["i"] != i and not g[i] and not g[i-1]: why = "음봉2연속"
            if why:
                px = o[i+1] * (1 - FEE); ent = pos["ent"]
                pos.update(ret=px / ent - 1, hold=i + 1 - pos["k"], why=why, date=d.index[pos["i"]]); rows.append(pos); pos = None
            continue
        w = w1234(g, l, i)
        if not w: continue
        ent = o[i+1] * (1 + FEE)
        rk = c[i] / w["l1"] - 1
        pos = dict(t=t, i=i, k=i + 1, ent=ent, l1=w["l1"], risk=rk, sec=l[w["a2"]:i+1].min() / w["l1"] - 1,
                   fall=c[w["a0"]] / max(h[max(0, w["a0"]-20):w["a0"]+1]) - 1, width=i - w["a0"], rebound=w["a2"] - w["a1"],
                   dd=c[i] / hi252[i] - 1 if not np.isnan(hi252[i]) else np.nan, g200=c[i] / ma200[i] - 1 if not np.isnan(ma200[i]) else np.nan,
                   tS=st_(c, i, 20, 10, 1.0), tM=st_(c, i, 50, 20, 1.5), tL=st_(c, i, 200, 60, 2.0),
                   atr=atr[i], spy=bool(sp[i]), ret=np.nan, f20=(c[min(i+21, n-1)] / ent - 1) if i + 21 < n else np.nan)
df = pd.DataFrame(rows).dropna(subset=["ret"])
df["yr"] = df.date.dt.year
print(f"거래 {len(df)}건 · 종목 {df.t.nunique()} · {df.date.min().date()} ~ {df.date.max().date()}  (신호 다음날 시가 매수, 수수료 포함)")
def line(x, name):
    if len(x) == 0: print(f"  {name:34s} n=0"); return
    print(f"  {name:34s} n={len(x):5d} 승률 {(x.ret>0).mean()*100:4.1f}%  평균 {x.ret.mean()*100:5.2f}%  중앙 {x.ret.median()*100:5.2f}%  평균이익 {x.ret[x.ret>0].mean()*100:5.1f}% / 평균손실 {x.ret[x.ret<=0].mean()*100:5.1f}%  최악 {x.ret.min()*100:6.1f}%  합산(거래당 평균×건수) {x.ret.sum()*100:7.0f}%")
up = lambda c: df[c] == "상승"
G = [("전체 (필터 없음)", df.t.notna()),
     ("중기·장기 상승 (단기 하락 제외)", up("tM") & up("tL") & (df.tS != "하락")),
     ("중기·장기·단기 모두 상승", up("tM") & up("tL") & up("tS")),
     ("중기 상승만", up("tM")),
     ("장기 상승만", up("tL")),
     ("중기·장기 상승 아님 (나머지)", ~(up("tM") & up("tL"))),
     ("장기 하락", df.tL == "하락"),
     ("중기 하락", df.tM == "하락")]
print("\n[추세 필터별 성적 — 전체 기간]")
for nm, m in G: line(df[m], nm)
print("\n[연도별: 전체 vs 중기·장기 상승 필터] (승률 / 평균 / 건수)")
for y, x in df.groupby("yr"):
    a = x; b = x[(x.tM == "상승") & (x.tL == "상승") & (x.tS != "하락")]
    f = lambda z: f"{(z.ret>0).mean()*100:4.1f}% / {z.ret.mean()*100:5.2f}% / {len(z):4d}" if len(z) else "  -"
    print(f"  {y}: 전체 {f(a)}   |  필터 {f(b)}")
print("\n[중기·장기 상승 필터 안에서 단기 상태별]")
F = df[(df.tM == "상승") & (df.tL == "상승")]
for k in ["상승", "횡보", "하락"]: line(F[F.tS == k], "단기 " + k)
print("\n[신호 후 21일 보유 수익률 비교 (청산 규칙 없이)]")
for nm, m in G[:3] + [G[5]]:
    z = df[m].f20.dropna(); print(f"  {nm:34s} n={len(z):5d} 승률 {(z>0).mean()*100:4.1f}%  평균 {z.mean()*100:5.2f}%  중앙 {z.median()*100:5.2f}%")
print("\n[참고] 같은 기간 아무 날 21일 보유 승률 {:.1f}% 평균 {:.2f}%".format((np.array(base) > 0).mean() * 100, np.mean(base) * 100))
