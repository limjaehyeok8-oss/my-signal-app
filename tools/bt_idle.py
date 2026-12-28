# 쉬는 돈을 어디에 뒀을 때 어땠는지 비교. 정보 제공용
from bt_c_lib import *
head("쉬는 돈 비교: 신호로 산 돈은 그대로 두고, 남아서 쉬는 돈만 다른 곳에 뒀을 때"); D = load()
print("계좌 = 종목마다 같은 돈을 나눠 두고 신호 때만 투자. 그날 안 쓰는 돈 전부가 '쉬는 돈'. 옮길 때마다 비용 %.3f%% (사고팔면 %.2f%%). 세금·환율은 뺌" % (FEE / 2, FEE))
print("기준 신호: 미국 = 신호 날 배지 3점 이상만 (지금 앱 방식), 한국 ETF = 모든 신호. 지수가 200일선 위인지는 전날 종가로만 판단")
def side():                                                     # 지수(배당 포함)·단기 금리 하루 수익률
    if "IDLE" in D: return D["IDLE"]
    import yfinance as yf
    def g(t, c="Adj Close"): x = yf.Ticker(t).history(start="1994-01-01", auto_adjust=False)[c].dropna(); x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize(); return x[~x.index.duplicated()]
    spy, kx = g("SPY"), g("069500.KS"); irx = g("^IRX", "Close"); assert len(spy) > 5000 and len(kx) > 2000 and len(irx) > 5000
    us = ((irx.shift(1).reindex(spy.index, method="ffill") - 0.14).clip(lower=0) / 100 / 252).fillna(0)      # 3개월 국채 금리 - ETF 보수 0.14%
    kb = {t: x["Adj Close"] for t, x in D["G"]["한국 채권·금리 ETF"][1].items()}; k = kb.get("153130.KS", kb.get("157450.KS")); name = "153130" if "153130.KS" in kb else "157450"
    if k is None: k = g("153130.KS"); name = "153130"
    k.index = pd.DatetimeIndex(k.index).tz_localize(None).normalize(); kr = k.pct_change().reindex(kx.index); print("한국 단기 금리형 = 단기채 ETF %s (%s 부터, 그 전은 이자 0%%). 하루 1%% 넘게 튄 값 %d개는 자료 오류로 보고 0 처리" % (name, k.index[0].date(), int((kr.abs() > .01).sum()))); kr = kr.where(kr.abs() <= .01, 0).fillna(0)
    return {"US": (spy.pct_change(), us), "KR": (kx.pct_change(), kr)}
I = side(); C1 = FEE / 200                                      # 한 번 옮길 때 비용
def stat(r):
    q = np.cumprod(1 + r.values); y = max((r.index[-1] - r.index[0]).days / 365.25, .5); yr = (1 + r).groupby(r.index.year).prod() - 1
    return (q[-1] ** (1 / y) - 1) * 100, (q / np.maximum.accumulate(np.r_[1, q])[1:] - 1).min() * 100, yr.min() * 100, yr.idxmin()
def book(E, firsts, cal):                                       # 날짜별: 종목 수익 합, 들고 있는 종목 수, 그때 있던 종목 수
    S = pd.Series(0.0, index=cal); N = S.copy()
    for q in E:
        if not q["tr"]: continue
        d, r = q["cv"]; k = d.isin(cal); S.loc[d[k]] += np.asarray(r)[k]; N.loc[d[k]] += 1
    f = np.sort(np.array(firsts, dtype="datetime64[ns]")); L = np.maximum(np.searchsorted(f, cal.values.astype("datetime64[ns]"), side="right"), 1); return S, N, L
def plans(E, F, m, cal):
    ix, sh = I[m][0].reindex(cal).fillna(0), I[m][1].reindex(cal).fillna(0); up = D["REG"][m].reindex(cal, method="ffill").shift(1).fillna(0)
    keep = E if m == "KR" else [q for q in E if q["badge"] >= 3]; S, N, L = book(keep, F, cal); R, w = S / L, 1 - N / L; mv = w.diff().abs().fillna(0) * C1
    P = [("① 현금 (이자 0)", R, w * 0), ("② 단기 금리형", R + w * sh - mv, w), ("③ 지수 ETF", R + w * ix - mv, w)]
    a = w * up; b = w * (1 - up); P.append(("④ 지수 200일선 위면 지수, 아래면 금리형", R + a * ix + b * sh - (a.diff().abs().fillna(0) + b.diff().abs().fillna(0)) * C1, w))
    for cap in (.05, .10):                                      # 들고 있는 종목에 더 크게 (한 종목 최대 cap)
        k = np.minimum(1 / N.clip(lower=1), cap); k = np.maximum(k, 1 / L); P.append(("⑤ 신호 종목에 더 크게 (한 종목 최대 %d%%)" % (cap * 100), S * k - k.diff().abs().fillna(0) * np.minimum(N, N.shift(1).fillna(0)) * C1, None))
    S5, N5, _ = book([q for q in keep if q["badge"] == 5], F, cal)     # 쉬는 돈을 지금 들고 있는 5점 신호 종목에만 나눠 더 넣음. 5점이 없으면 그대로 쉼
    for cap in (.05, .10): e = np.minimum(w / N5.clip(lower=1), np.maximum(cap - 1 / L, 0)).where(N5 > 0, 0); P.append(("⑥ 5점 신호에만 더 넣기 (한 종목 최대 %d%%)" % (cap * 100), R + S5 * e - e.diff().abs().fillna(0) * np.minimum(N5, N5.shift(1).fillna(0)) * C1, None))
    print("5점 신호 종목을 하나라도 들고 있던 날 %.0f%%" % ((N5 > 0).mean() * 100))
    if m == "US": S2, N2, L2 = book(E, F, cal); P.append(("(참고) 2점 이하도 다 삼 + 현금", S2 / L2, None)); w2 = 1 - N2 / L2; P.append(("(참고) 2점 이하도 다 삼 + 금리형", S2 / L2 + w2 * sh - w2.diff().abs().fillna(0) * C1, None))
    P.append(("(참고) 지수만 계속 보유", ix, None)); P.append(("(참고) 단기 금리형만", sh, None)); return P, w
for nm in MAIN:
    m, S = D["G"][nm]; E, _, F = events(m, S, D["REG"]); title(nm, S, E); cal = I[m][0].dropna().index; r0 = D["REG"][m].dropna().index[0]; d0 = max(min(q["d"] for q in E), r0); cal = cal[cal > d0]
    P, w = plans(E, F, m, cal); mid = cal[len(cal) // 2]; print("기간 %s ~ %s · 쉬는 돈은 평균 %.0f%%" % (cal[0].date(), cal[-1].date(), w.mean() * 100))
    for lab, k in (("전체", cal >= cal[0]), ("앞 절반(~%s)" % str(mid)[:7], cal < mid), ("뒤 절반(%s~)" % str(mid)[:7], cal >= mid)):
        print("\n[%s]" % lab)
        for n, r, _ in P: y, dd, wy, wi = stat(r[k]); print("  %-34s 연 %+5.1f%% | 최대낙폭 %4.0f%% | 가장 나쁜 해 %+5.1f%% (%d)" % (n, y, dd, wy, wi))
