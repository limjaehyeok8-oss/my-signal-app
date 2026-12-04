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
                   atr=atr[i], spy=bool(sp[i]), ret=np.nan, f20=(c[min(i+21, n-1)] / ent - 1) if i + 21 < n else np.nan)
df = pd.DataFrame(rows).dropna(subset=["ret"])
print(f"거래 {len(df)}건 · 종목 {df.t.nunique()} · {df.date.min().date()} ~ {df.date.max().date()}")
def line(x, name): print(f"  {name:26s} n={len(x):5d} 승률 {(x.ret>0).mean()*100:4.1f}%  평균 {x.ret.mean()*100:5.2f}%  중앙 {x.ret.median()*100:5.2f}%  평균이익 {x.ret[x.ret>0].mean()*100:5.1f}% / 평균손실 {x.ret[x.ret<=0].mean()*100:5.1f}%  보유 {x.hold.mean():4.1f}일")
line(df, "전체")
for w_, x in df.groupby("why"): line(x, "청산:" + w_)
df["yr"] = df.date.dt.year
print("\n[연도별]"); [line(x, str(y)) for y, x in df.groupby("yr")]
def show(col, bins, labels):
    x = df.dropna(subset=[col]).copy(); x["_b"] = pd.cut(x[col], bins, labels=labels); print(f"\n[{col}]")
    for k, y in x.groupby("_b", observed=True): line(y, str(k))
show("risk", [0, 0.03, 0.06, 0.10, 0.2, 9], ["손절선까지 3%↓", "3~6%", "6~10%", "10~20%", "20%↑"])
show("fall", [-1, -0.25, -0.15, -0.08, 0.01], ["첫 하락 -25%↓", "-25~-15%", "-15~-8%", "-8%이내"])
show("sec", [-0.01, 0.01, 0.03, 0.06, 9], ["두번째 바닥 첫바닥+1%↓", "1~3%", "3~6%", "6%↑"])
show("width", [0, 12, 18, 25, 46], ["W 12봉↓", "12~18", "18~25", "25~45"])
show("dd", [-1, -0.4, -0.2, -0.1, 0.01], ["고점대비 -40%↓", "-40~-20%", "-20~-10%", "-10%이내"])
show("g200", [-1, -0.1, 0, 0.1, 9], ["200일선 -10%↓", "-10~0%", "0~10%", "10%↑"])
show("atr", [0, 0.015, 0.025, 0.04, 1], ["변동 낮음", "보통", "높음", "매우 높음"])
df["spyb"] = df.spy.astype(int); show("spyb", [-1, 0, 1], ["SPY 200일선 아래", "SPY 200일선 위"])
print("\n[종목별 상위/하위 (거래 10건 이상)]")
st = df.groupby("t").agg(n=("ret", "size"), win=("ret", lambda x: (x > 0).mean() * 100), avg=("ret", lambda x: x.mean() * 100)); st = st[st.n >= 10].sort_values("avg")
print(st.head(6).round(1).to_string()); print(st.tail(6).round(1).to_string())
print("\n[비교] 같은 종목·기간 아무 날이나 사서 21일 보유: 승률 {:.1f}% 평균 {:.2f}% / W자 신호 매수 후 21일: 승률 {:.1f}% 평균 {:.2f}%".format((np.array(base) > 0).mean() * 100, np.mean(base) * 100, (df.f20.dropna() > 0).mean() * 100, df.f20.mean() * 100))
