# 월봉 하이킨아시 음봉 마감 → 무조건 매도 (200일선 ±5% 규칙 위에 얹었을 때)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
exec(open("tools/mix_bt.py").read().split("data = {t: load(t)")[0])
def load_ohlc(t):
    d = yf.download(t, start="2009-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "High", "Low", "Close"]].dropna()
def ha_month_bear(d):                                   # 일봉 index 마다 '직전에 마감된 월봉'의 HA 음봉 여부 (월말 마감 직후부터 적용)
    m = d.resample("ME").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    hc = (m.Open + m.High + m.Low + m.Close) / 4; ho = np.zeros(len(m)); ho[0] = (m.Open.iloc[0] + m.Close.iloc[0]) / 2
    for i in range(1, len(m)): ho[i] = (ho[i-1] + hc.iloc[i-1]) / 2
    bear = pd.Series((hc.values < ho), index=m.index)
    last_day = d.groupby([d.index.year, d.index.month]).apply(lambda x: x.index[-1]).values
    out = pd.Series(False, index=d.index); cur = False; k = 0; ld = set(pd.to_datetime(last_day))
    for ts in d.index:
        if ts in ld: cur = bool(bear.loc[bear.index.to_period("M") == ts.to_period("M")].iloc[0])   # 이 날이 월말이면 이번 달 봉 마감 → 상태 갱신
        out[ts] = cur
    return out
D = {t: load_ohlc(t) for t in ("TQQQ", "SOXL")}
res = {}
for t, d in D.items():
    cl = d.Close; cv = cl.values.astype(float); s = cl.rolling(200).mean().values; ok = ~np.isnan(s)
    V = lambda x: np.where(ok, x.astype(float), np.nan)
    base = state(V(cv > s * 1.05), V(cv < s * 0.95)); bear = ha_month_bear(d).values
    A = np.where(np.isnan(base), np.nan, np.where(bear, 0.0, base))                  # 음봉 달엔 계속 현금 (양봉 마감되면 규칙 복귀)
    forced = False; Dd = base.copy()
    for i in range(len(base)):                                                         # 음봉 마감 때 한 번 팔고, 200일선 새 매수 신호가 다시 날 때까지 대기
        if np.isnan(base[i]): continue
        if i > 0 and bear[i] and not bear[i-1] and base[i] == 1: forced = True
        if base[i] == 0: forced = False
        if forced: Dd[i] = 0
    C = {"기준: 200일선 ±5%": base, "A 월봉HA 음봉이면 현금 (양봉 되면 복귀)": A, "D 월봉HA 음봉 마감 때 한 번 매도 (다음 200일선 매수 신호까지 대기)": Dd}
    print("==", t, "연수익 / 최대낙폭 / 칼마 / 전반 후반 / 매매횟수")
    for k, h in C.items():
        sr, tr = sim(d, h); st = stat(sr); res.setdefault(k, {})[t] = (sr, st, tr)
        print(f"  {k:60s} {st[0]:5.1f}% / {st[1]:6.1f}% / {st[2]:.2f} / {st[3]:5.1f} {st[4]:5.1f} / {tr}회")
print("== 반반(매일 균등 재조정)")
for k, v in res.items():
    j = pd.concat([v["TQQQ"][0], v["SOXL"][0]], axis=1).dropna(); mix = (j.pct_change().mean(axis=1).fillna(0) + 1).cumprod(); st = stat(mix)
    print(f"  {k:60s} {st[0]:5.1f}% / {st[1]:6.1f}% / {st[2]:.2f} / {st[3]:5.1f} {st[4]:5.1f} / {v['TQQQ'][2] + v['SOXL'][2]}회")
