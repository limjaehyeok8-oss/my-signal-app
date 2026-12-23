# 주봉 하이킨아시 음봉→양봉 전환: 직전 저점을 깨고 올라온 경우 vs 저점을 지킨 경우 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
L = """QQQ SMH IWM XLF XLE XLV XLK GLD NVDA MSFT GOOGL AMZN META AVGO LLY JPM AAPL TSLA TSM AMD NFLX COST V UNH XOM BRK-B ORCL CRM ADBE NOW UBER PLTR MU QCOM ASML AMAT ANET PANW CRWD COIN HD WMT KO PG MCD MA BAC GS ABBV JNJ MRK ISRG CAT GE LMT DIS CVX NKE BA IBM CSCO MPWR SHOP RBRK""".split()
FEE = 0.0025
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
    o, h, l, c = [w[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c); g = hag(o, h, l, c)
    for i in range(60, n-14):
        if not (g[i] and not g[i-1]): continue
        r0 = i-1
        while r0 > 0 and not g[r0-1]: r0 -= 1
        run_low = l[r0:i+1].min(); prior_low = l[max(0, r0-26):r0].min()
        e = o[i+1]*(1+FEE); ret13 = c[i+13]/e-1; dip = l[i+1:i+14].min()/e-1
        j = i+1
        while j < n-1 and g[j]: j += 1
        bret = o[min(j+1, n-1)]*(1-FEE)/e-1 if j < n-1 else np.nan
        rows.append(dict(t=t, date=w.index[i], broken=run_low < prior_low, depth=run_low/prior_low-1, rn=i-r0, ret13=ret13, dip=dip, bret=bret,
                         brk52=run_low < l[max(0, r0-52):r0].min()))
df = pd.DataFrame(rows); print(f"전환 {len(df)}건 · 종목 {df.t.nunique()} · {df.date.min().date()} ~ {df.date.max().date()}")
def line(x, nm):
    if len(x) < 30: print(f"  {nm:34s} n={len(x)} (적음)"); return
    print(f"  {nm:34s} n={len(x):5d} | 13주 뒤 오른 {(x.ret13>0).mean()*100:4.1f}% 평균 {x.ret13.mean()*100:5.1f}% 중앙 {x.ret13.median()*100:5.1f}% | 13주 안 -12%↓ {(x.dip<=-0.12).mean()*100:4.1f}% | 봇식(양봉 유지) 평균 {x.bret.mean()*100:5.2f}% 승률 {(x.bret>0).mean()*100:4.1f}%")
line(df, "전체")
for k, nm in ((False, "직전 26주 저점 안 깸"), (True, "직전 26주 저점을 깸(신저점)")): line(df[df.broken == k], nm)
for k, nm in ((False, "직전 52주 저점 안 깸"), (True, "직전 52주 저점을 깸")): line(df[df.brk52 == k], nm)
df["_d"] = pd.cut(df.depth, [-1, -0.2, -0.1, -0.03, 0, 9], labels=["저점보다 -20%↓", "-20~-10%", "-10~-3%", "-3~0%(살짝 깸)", "저점 위(지킴)"])
print("\n[이전 저점 대비 이번 저점 깊이]")
for k, x in df.groupby("_d", observed=True): line(x, str(k))
print("\n[연도 나눠서 재확인: 저점 지킴 vs 깸]")
df["era"] = np.where(df.date.dt.year < 2015, "2015 이전", "2015 이후")
for e, x in df.groupby("era"):
    for k, nm in ((False, "지킴"), (True, "깸")): line(x[x.broken == k], f"{e} {nm}")
