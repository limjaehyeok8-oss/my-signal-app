# PPI 발표 뒤 S&P500 반응: 발표일(대략 다음 달 14일, 이후 첫 거래일) 종가 기준 1일·5일·20일 뒤 수익률
import io, requests, pandas as pd, numpy as np, yfinance as yf, warnings
warnings.filterwarnings("ignore")
def fred(i):
    t = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + i, timeout=60).text
    d = pd.read_csv(io.StringIO(t)); d.columns = ["d", "v"]; d["d"] = pd.to_datetime(d["d"]); d["v"] = pd.to_numeric(d["v"], errors="coerce"); return d.dropna().set_index("d")["v"]
ppi = fred("PPIFIS"); yoy = (ppi / ppi.shift(12) - 1) * 100; mom = (ppi / ppi.shift(1) - 1) * 100
px = yf.download("^GSPC", start="2009-01-01", interval="1d", auto_adjust=True, progress=False)
if isinstance(px.columns, pd.MultiIndex): px.columns = px.columns.get_level_values(0)
c = px["Close"].dropna()
rows = []
for m in yoy.dropna().index[1:]:
    rel = (m + pd.offsets.MonthBegin(1) + pd.Timedelta(days=13))
    i = c.index.searchsorted(rel)
    if i + 20 >= len(c): continue
    avg5 = yoy[:m].tail(60).mean(); chg = yoy[m] - yoy.shift(1)[m]
    rows.append(dict(m=m, yoy=yoy[m], chg=chg, above=yoy[m] > avg5, r1=(c.iloc[i+1]/c.iloc[i]-1)*100, r5=(c.iloc[i+5]/c.iloc[i]-1)*100, r20=(c.iloc[i+20]/c.iloc[i]-1)*100))
d = pd.DataFrame(rows)
def show(name, x):
    print(f"{name:28s} n={len(x):3d} | 1일 평균 {x.r1.mean():+.2f}% 하락 {100*(x.r1<0).mean():4.1f}% | 5일 평균 {x.r5.mean():+.2f}% 하락 {100*(x.r5<0).mean():4.1f}% | 20일 평균 {x.r20.mean():+.2f}% 하락 {100*(x.r20<0).mean():4.1f}% 최악 {x.r20.min():+.1f}%")
print("PPI(최종수요) 월 데이터", d.m.min().date(), "~", d.m.max().date(), "· 발표일은 다음 달 14일 근처로 가정")
show("전체", d)
show("전년비 0.3%p 이상 올라감(뜨거움)", d[d.chg >= 0.3]); show("전년비 0.3%p 이상 내려감(식음)", d[d.chg <= -0.3]); show("비슷함(±0.3%p)", d[d.chg.abs() < 0.3])
show("5년 평균보다 높음", d[d.above]); show("5년 평균보다 낮음", d[~d.above])
print("평균 대비 구간 기준: 전년비 평균", round(yoy.tail(60).mean(), 2), "표준편차", round(yoy.tail(60).std(), 2), "최근", round(yoy.iloc[-1], 2))
