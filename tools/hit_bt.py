# 신호별 '성공률': 신호 뒤 13주(약 3개월) 가격이 기대 방향으로 갔는지 (저점·매수 신호=올랐나, 고점·매도 신호=내렸나)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = ["TQQQ","SOXL","QQQ","SMH","SPY","AAPL","MSFT","NVDA","AMZN","GOOGL","META","TSLA","AMD","AVGO","NFLX","COST","JPM","XOM","UNH","LLY"]
def wrsi(c, n=14):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)
ev = {k: [] for k in ["초저점 (주봉RSI≤30+볼린저하단)","약한 저점 (RSI30~40+볼린저하단)","초고점 (주봉RSI≥80+볼린저상단)","약한 고점 (RSI70~80+볼린저상단)","월봉 HA 음봉 마감","200일선 +5% 위로 돌파","200일선 -5% 아래로 이탈"]}
base = []
for t in T:
    d = yf.download(t, start="2005-01-01", auto_adjust=True, progress=False)
    if len(d) < 800: continue
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    w = d.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
    c = w.Close; r = wrsi(c); m = c.rolling(20).mean(); sd = c.rolling(20).std(); lo = m - 2*sd; up = m + 2*sd
    f13 = c.shift(-13) / c - 1; base += list(f13.dropna())
    for i in range(30, len(w) - 13):
        x = f13.iloc[i]
        if np.isnan(x): continue
        if r.iloc[i] <= 30 and w.Low.iloc[i] <= lo.iloc[i]: ev["초저점 (주봉RSI≤30+볼린저하단)"].append((t, w.index[i], x))
        elif r.iloc[i] <= 40 and w.Low.iloc[i] <= lo.iloc[i]: ev["약한 저점 (RSI30~40+볼린저하단)"].append((t, w.index[i], x))
        if r.iloc[i] >= 80 and w.High.iloc[i] >= up.iloc[i]: ev["초고점 (주봉RSI≥80+볼린저상단)"].append((t, w.index[i], x))
        elif r.iloc[i] >= 70 and w.High.iloc[i] >= up.iloc[i]: ev["약한 고점 (RSI70~80+볼린저상단)"].append((t, w.index[i], x))
    mo = d.resample("ME").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna()
    hc = (mo.Open+mo.High+mo.Low+mo.Close)/4; ho = np.zeros(len(mo)); ho[0] = (mo.Open.iloc[0]+mo.Close.iloc[0])/2
    for i in range(1, len(mo)): ho[i] = (ho[i-1]+hc.iloc[i-1])/2
    mf = mo.Close.shift(-3)/mo.Close - 1
    for i in range(12, len(mo)-3):
        if hc.iloc[i] < ho[i] and hc.iloc[i-1] >= ho[i-1]: ev["월봉 HA 음봉 마감"].append((t, mo.index[i], mf.iloc[i]))   # 양봉→음봉으로 바뀐 첫 마감
    cl = d.Close; s = cl.rolling(200).mean(); g = cl/s - 1; f63 = cl.shift(-63)/cl - 1; last = -99
    for i in range(201, len(d)-63):
        if g.iloc[i] >= .05 and g.iloc[i-1] < .05 and i - last > 20: ev["200일선 +5% 위로 돌파"].append((t, d.index[i], f63.iloc[i])); last = i
        if g.iloc[i] <= -.05 and g.iloc[i-1] > -.05 and i - last > 20: ev["200일선 -5% 아래로 이탈"].append((t, d.index[i], f63.iloc[i])); last = i
b = np.array(base); print(f"기준(아무 주나): 13주 뒤 오른 비율 {np.mean(b>0)*100:.0f}% 평균 {b.mean()*100:+.1f}% (n={len(b)})")
for k, L in ev.items():
    if not L: print(k, "표본 없음"); continue
    x = np.array([e[2] for e in L]); sell = ("고점" in k or "음봉" in k or "이탈" in k)
    hit = np.mean(x < 0) if sell else np.mean(x > 0)
    # 같은 종목·같은 달 중복 제거한 독립 표본 수
    ind = len({(e[0], str(e[1])[:7]) for e in L})
    print(f"{k:34s} 성공률 {hit*100:3.0f}% ({'내림' if sell else '오름'}) | 평균 {x.mean()*100:+6.1f}% 중앙 {np.median(x)*100:+6.1f}% | 표본 {len(x)} (독립 약 {ind}) | 종목 {len({e[0] for e in L})}개")
