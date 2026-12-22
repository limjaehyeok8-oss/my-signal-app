# 주봉봇(주봉 하이킨아시 양봉이면 보유, 음봉이면 매도) 과거 매수 중 '물린 거래'의 공통점 (정보 제공용)
# 주봉 마감 기준: 양봉 전환 → 다음 주 시가 매수, 음봉 전환 → 다음 주 시가 매도. 수수료 0.25%. 동시 보유 제한은 두지 않음(모든 진입 평가)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
L = """QQQ SMH IWM XLF XLE XLV XLK GLD NVDA MSFT GOOGL AMZN META AVGO LLY JPM AAPL TSLA TSM AMD NFLX COST V UNH XOM BRK-B ORCL CRM ADBE NOW UBER PLTR MU QCOM ASML AMAT ANET PANW CRWD COIN HD WMT KO PG MCD MA BAC GS ABBV JNJ MRK ISRG CAT GE LMT DIS CVX NKE BA IBM CSCO MPWR SHOP RBRK""".split()
FEE = 0.0025
def wilder(c, n=14):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; u = max(d, 0); dn = max(-d, 0)
        if i <= n:
            g += u; l += dn
            if i < n: continue
            g /= n; l /= n
        else: g = (g*(n-1)+u)/n; l = (l*(n-1)+dn)/n
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r
def hag(o, h, l, c):
    g = []; ho = hc = 0
    for i in range(len(c)):
        nc = (o[i]+h[i]+l[i]+c[i])/4; ho = (o[i]+c[i])/2 if i == 0 else (ho+hc)/2; hc = nc; g.append(hc > ho)
    return g
rows = []
for t in L:
    try:
        d = yf.download(t, start="2005-01-01", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
        w = d.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    except Exception: continue
    if len(w) < 120: continue
    o, h, l, c = [w[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
    g = hag(o, h, l, c); rsi = wilder(c)
    bbhit = np.zeros(n, bool)
    for k in range(20, n):
        x = c[k-19:k+1]; bbhit[k] = h[k] >= x.mean()+2*x.std(ddof=1)
    top = (rsi >= 80) & bbhit
    wr = pd.Series(c).pct_change().values
    pos = None
    for i in range(60, n-1):
        if pos is None:
            if g[i] and not g[i-1]:
                ent = o[i+1]*(1+FEE)
                hi52 = h[max(0, i-51):i+1].max(); m40 = c[i-39:i+1].mean()
                pos = dict(t=t, k=i+1, ent=ent, dd=c[i]/hi52-1, s8=c[i]/c[i-8]-1, top8=bool(top[i-7:i+1].any()),
                           vol=np.nanstd(wr[i-25:i+1])*np.sqrt(52), g40=c[i]/m40-1,
                           slope=m40/c[i-49:i-9].mean()-1, date=w.index[i+1])
        else:
            if not g[i]:
                px = o[i+1]*(1-FEE); pos["ret"] = px/pos["ent"]-1; pos["mdd"] = l[pos["k"]:i+1].min()/pos["ent"]-1; pos["wk"] = i+1-pos["k"]
                rows.append(pos); pos = None
df = pd.DataFrame(rows)
df["trap"] = df.ret <= -0.10
print(f"거래 {len(df)}건 · 종목 {df.t.nunique()} · {df.date.min().date()} ~ {df.date.max().date()}")
def line(x, nm):
    if len(x) < 15: print(f"  {nm:30s} n={len(x)} (적음)"); return
    print(f"  {nm:30s} n={len(x):5d} | 승률 {(x.ret>0).mean()*100:4.1f}% 평균 {x.ret.mean()*100:5.1f}% 중앙 {x.ret.median()*100:5.1f}% | -10%↓ {x.trap.mean()*100:4.1f}% | 보유중 최저 중앙 {x.mdd.median()*100:5.1f}%")
line(df, "전체")
def show(col, bins, labels):
    x = df.copy(); x["_b"] = pd.cut(x[col], bins, labels=labels); print(f"\n[{col}]")
    for k, y in x.groupby("_b", observed=True): line(y, str(k))
show("dd", [-1, -0.3, -0.15, -0.05, 0.01], ["고점대비 -30%↓", "-30~-15%", "-15~-5%", "-5%이내(고점 근처)"])
show("s8", [-1, 0, 0.1, 0.25, 9], ["8주 하락", "0~10%", "10~25%", "25%↑ 급등"])
show("vol", [0, 0.25, 0.4, 0.6, 9], ["연변동 25%↓", "25~40%", "40~60%", "60%↑"])
show("g40", [-1, 0, 0.1, 0.25, 9], ["40주선 아래", "0~10%", "10~25%", "25%↑"])
show("slope", [-1, -0.02, 0.02, 0.08, 9], ["40주선 내림", "횡보(±2%)", "완만 상승", "가파른 상승"])
print("\n[초고점 최근 8주 안]")
for k, y in df.groupby("top8"): line(y, "있음" if k else "없음")
print("\n[조합]")
line(df[(df.dd > -0.05) & (df.s8 > 0.25)], "고점근처+8주 25%↑")
line(df[(df.dd > -0.05) & (df.s8 <= 0.25)], "고점근처+급등아님")
line(df[(df.vol > 0.4) & (df.slope.abs() <= 0.02)], "고변동+횡보")
line(df[df.top8 & (df.s8 > 0.25)], "초고점 8주내+급등")
line(df[~df.top8 & (df.s8 <= 0.25) & (df.vol <= 0.4)], "다 아님(조용)")
print("\n[연도별]")
df["yr"] = df.date.dt.year
for y, x in df.groupby("yr"): line(x, str(y))
