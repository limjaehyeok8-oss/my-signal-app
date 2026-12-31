# [신저가 필터] 주봉봇(주봉 하이킨아시 양봉이면 보유, 음봉이면 매도) 과거 매수 중 '물린 거래'의 공통점 (정보 제공용)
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
        try: m = w.resample("ME").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        except Exception: m = w.resample("M").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    except Exception: continue
    if len(w) < 120: continue
    o, h, l, c = [w[x].values for x in ("Open", "High", "Low", "Close")]; n = len(c)
    g = hag(o, h, l, c)
    mg = hag(*[m[x].values for x in ("Open", "High", "Low", "Close")]); mend = m.index.values   # 월봉 하이킨아시 양봉 여부 (월말 기준)
    pos = None
    for i in range(60, n-1):
        if pos is None:
            if g[i] and not g[i-1]:
                ent = o[i+1]*(1+FEE)
                lo52 = l[max(0, i-51):i+1].min(); prev_lo = l[max(0, i-51):max(1, i-12)].min()
                newlow13 = l[i-12:i+1].min() <= prev_lo            # 최근 13주 안에 52주 신저가를 새로 썼는가
                near10 = c[i] <= lo52*1.10                         # 지금 가격이 52주 저점에서 10% 안
                near20 = c[i] <= lo52*1.20
                m40 = c[i-39:i+1].mean(); m40p = c[i-65:i-25].mean() if i >= 66 else m40
                downT = c[i] < m40 and (m40/m40p-1) < 0.03 and (c[i]/c[max(0, i-51)]-1) < 0.15      # 봇의 장기 하락·횡보(200일선 아래) 기준을 주봉 값으로 근사
                done = m.index[m.index <= w.index[i]]; k = len(done)-1
                if w.index[i] < done[-1] if len(done) else False: k -= 1
                mbear = (not mg[k]) if 3 <= k < len(mg) else False   # 마지막 마감 월봉이 HA 음봉
                pos = dict(t=t, k=i+1, ent=ent, newlow13=bool(newlow13), near10=bool(near10), near20=bool(near20), downT=bool(downT), mbear=bool(mbear), date=w.index[i+1])
        else:
            if not g[i]:
                px = o[i+1]*(1-FEE); pos["ret"] = px/pos["ent"]-1; pos["mdd"] = l[pos["k"]:i+1].min()/pos["ent"]-1; pos["wk"] = i+1-pos["k"]
                rows.append(pos); pos = None
df = pd.DataFrame(rows); df["trap"] = df.ret <= -0.10
print(f"거래 {len(df)}건 · 종목 {df.t.nunique()} · {df.date.min().date()} ~ {df.date.max().date()} (주봉봇 모든 진입, 동시 보유 제한 없음)")
def line(x, nm):
    if len(x) < 15: print(f"  {nm:34s} n={len(x)} (적음)"); return
    print(f"  {nm:34s} n={len(x):5d} | 승률 {(x.ret>0).mean()*100:4.1f}% 평균 {x.ret.mean()*100:5.1f}% 중앙 {x.ret.median()*100:5.1f}% | -10%%↓ {x.trap.mean()*100:4.1f}%% | 보유중 최저 중앙 {x.mdd.median()*100:5.1f}%%" % () if False else
          f"  {nm:34s} n={len(x):5d} | 승률 {(x.ret>0).mean()*100:4.1f}% 평균 {x.ret.mean()*100:5.1f}% 중앙 {x.ret.median()*100:5.1f}% | -10%↓ {x.trap.mean()*100:4.1f}% | 보유중 최저 중앙 {x.mdd.median()*100:5.1f}%")
line(df, "전체(필터 없음)")
for col, nm in (("newlow13", "최근 13주 안 52주 신저가"), ("near10", "52주 저점에서 10% 안"), ("near20", "52주 저점에서 20% 안"), ("downT", "장기 하락·횡보(200일선 아래·근사)"), ("mbear", "월봉 하이킨아시 음봉")):
    print(f"\n[{nm}]"); line(df[df[col]], "  걸러질 거래(조건 O)"); line(df[~df[col]], "  남는 거래(조건 X)")
print("\n[조합: 봇 현재 규칙 = 장기하락·횡보 + 월봉음봉 제외]"); base = df[~df.downT & ~df.mbear]; line(base, "현재 규칙 적용 후")
line(base[~base.newlow13], "  + 13주 신저가 제외"); line(base[~base.near10], "  + 52주저점 10%안 제외"); line(base[~base.near20], "  + 52주저점 20%안 제외")
line(df[~df.newlow13 & ~df.near10], "(참고) 신저가·10%안만 제외")
print("\n[연도별: 현재 규칙 vs +13주 신저가 제외 (평균 수익)]")
df["y"] = df.date.dt.year; b2 = base[~base.newlow13].copy(); b2["y"] = b2.date.dt.year; base = base.copy(); base["y"] = base.date.dt.year
for y in sorted(df.y.unique()):
    a = base[base.y == y]; b = b2[b2.y == y]
    if len(a) >= 10: print(f"  {y} 현재 n={len(a):3d} 평균 {a.ret.mean()*100:5.1f}% | +신저가제외 n={len(b):3d} 평균 {(b.ret.mean()*100 if len(b) else float('nan')):5.1f}%")
