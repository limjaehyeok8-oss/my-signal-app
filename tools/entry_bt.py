# 매수 신호(하이킨아시 양전환 + 20일선 위, 앱과 동일)로 샀을 때 어떤 조건에서 잘 갔나 — 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, warnings, sys
warnings.filterwarnings("ignore")
U = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO AMD NFLX CRM ORCL ADBE INTC QCOM TXN MU AMAT LRCX PANW CRWD NOW SNOW PLTR APP UBER SHOP ANET DDOG NET ZS
JPM BAC GS MS V MA PYPL COIN HOOD SCHW BRK-B UNH JNJ LLY MRK PFE ABBV TMO ISRG MRNA XOM CVX COP OXY SLB CAT DE BA GE HON LMT RTX UPS FDX
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG CL DIS CMCSA T VZ TMUS F GM RIVN ROKU RBLX SQ SOFI AFRM U ABNB DASH LYFT CHWY ALAB CBOE CHD
XLV XLF XLE XLK XLY XLP XLI XLU XLB XLRE SPY QQQ IWM SMH SOXX ARKK GLD SLV TLT""".split()
def ha(d):
    c = ((d.Open + d.High + d.Low + d.Close) / 4).values; o = np.zeros(len(d)); o[0] = (d.Open.iloc[0] + d.Close.iloc[0]) / 2
    for i in range(1, len(d)): o[i] = (o[i - 1] + c[i - 1]) / 2
    return o, c
spy = yf.download("SPY", start="2012-01-01", auto_adjust=True, progress=False)
spy.columns = [x[0] if isinstance(x, tuple) else x for x in spy.columns]
spy_up = (spy.Close > spy.Close.rolling(200).mean())
rows = []
for t in U:
    try:
        d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
        d = d[["Open", "High", "Low", "Close"]].dropna()
        if len(d) < 400: continue
    except Exception: continue
    c = d.Close.values; n = len(c); ho, hc = ha(d); ma = d.Close.rolling(20).mean().values; ma200 = d.Close.rolling(200).mean().values
    hi252 = d.High.rolling(252, min_periods=120).max().values; lo10 = d.Low.rolling(10).min().values
    atr = (pd.concat([d.High - d.Low, (d.High - d.Close.shift()).abs(), (d.Low - d.Close.shift()).abs()], axis=1).max(axis=1).rolling(14).mean() / d.Close).values
    sp = spy_up.reindex(d.index).ffill().fillna(False).values
    hold = False; ent = None
    for k in range(220, n):
        g = hc[k] > ho[k]; pg = hc[k-1] > ho[k-1]
        be = g and not pg and c[k] > ma[k]; se = (not g) and pg and c[k] < ma[k]
        if not hold and be:
            hold = True; ent = k
            # 직전 연속 음봉 수
            r = 0; j = k - 1
            while j > 0 and hc[j] <= ho[j]: r += 1; j -= 1
            rows.append(dict(t=t, date=d.index[k], k=k, px=c[k],
                slope=ma[k] / ma[k-10] - 1, dd=c[k] / hi252[k] - 1, g200=c[k] / ma200[k] - 1, s200=ma200[k] / ma200[k-60] - 1,
                atr=atr[k], reb=c[k] / lo10[k] - 1, red=r, gap=c[k] / ma[k] - 1, spy=bool(sp[k]),
                f20=(c[k+20] / c[k] - 1) if k + 20 < n else np.nan, trade=np.nan, hold_d=np.nan))
        elif hold and se:
            hold = False; rows[-1]["trade"] = c[k] / c[ent] - 1; rows[-1]["hold_d"] = k - ent
df = pd.DataFrame(rows); df = df.dropna(subset=["f20"]); print("신호", len(df), "건 · 종목", df.t.nunique(), "· ", df.date.min().date(), "~", df.date.max().date())
def show(col, bins, labels):
    df["_b"] = pd.cut(df[col], bins, labels=labels)
    g = df.groupby("_b", observed=True).agg(n=("f20", "size"), win=("f20", lambda x: (x > 0).mean() * 100), mean=("f20", "mean"), med=("f20", "median"), p10=("f20", lambda x: x.quantile(.1)))
    print(f"\n[{col}] 20일 뒤 수익")
    for i, r in g.iterrows(): print(f"  {str(i):22s} n={int(r.n):5d} 승률 {r.win:4.1f}%  평균 {r['mean']*100:5.1f}%  중앙 {r.med*100:5.1f}%  하위10% {r.p10*100:6.1f}%")
print(f"전체: 승률 {(df.f20>0).mean()*100:.1f}% 평균 {df.f20.mean()*100:.2f}% 중앙 {df.f20.median()*100:.2f}%")
show("slope", [-1, -0.02, -0.005, 0.005, 0.02, 1], ["20일선 많이 하락", "하락", "평평", "상승", "많이 상승"])
show("dd", [-1, -0.5, -0.3, -0.15, -0.05, 0.01], ["고점대비 -50%↓", "-50~-30%", "-30~-15%", "-15~-5%", "-5%이내(신고가권)"])
show("g200", [-1, -0.2, -0.05, 0.05, 0.2, 9], ["200일선 -20%↓", "-20~-5%", "±5%", "+5~20%", "+20%↑"])
show("s200", [-1, -0.05, 0.0, 0.05, 0.15, 9], ["200일선 많이 하락", "하락", "소폭상승", "상승", "강한상승"])
show("atr", [0, 0.015, 0.025, 0.04, 1], ["변동 낮음", "보통", "높음", "매우 높음"])
show("reb", [-1, 0.03, 0.06, 0.10, 9], ["10일저점서 3%↓", "3~6%", "6~10%", "10%↑"])
show("red", [-1, 0, 2, 5, 99], ["음봉 0(바로 전날도 양봉)", "1~2", "3~5", "6+"])
show("gap", [-1, 0.01, 0.03, 0.06, 9], ["20일선 위 1%이내", "1~3%", "3~6%", "6%↑"])
df["spyb"] = df.spy.astype(int); show("spyb", [-1, 0, 1], ["SPY 200일선 아래", "SPY 200일선 위"])
df["w"] = ((df.slope > 0.005) & (df.dd > -0.3) & (df.g200 > -0.05)).astype(int); show("w", [-1, 0, 1], ["제외된 신호", "추세상승+낙폭30%이내+200선근처이상"])
df["w2"] = ((df.slope > 0.005) & (df.dd > -0.3) & (df.g200 > -0.05) & (df.atr > 0.025)).astype(int); show("w2", [-1, 0, 1], ["그 외", "위 조건 + 변동 높음"])
tr = df.dropna(subset=["trade"]); print(f"\n실제 매도 신호까지 간 거래 {len(tr)}건: 승률 {(tr.trade>0).mean()*100:.1f}% 평균 {tr.trade.mean()*100:.2f}% 평균보유 {tr.hold_d.mean():.0f}일")
