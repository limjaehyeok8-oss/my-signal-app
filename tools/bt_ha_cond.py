# 하이킨아시 음봉(일·주·월)을 점수에 붙이면 -10%↓(30일)가 더 갈리는지. 주·월은 끝난 봉만 사용(앞을 미리 보지 않음). 구글 호출 없음
from bt_c_lib import *
def hab(o, h, l, c):
    hc = (o + h + l + c) / 4; ho = np.empty(len(c)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return hc < ho
def per(s0, rule):
    r = s0.resample(rule).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    b = pd.Series(hab(r.Open.values, r.High.values, r.Low.values, r.Close.values), index=r.index).shift(1)
    return b.reindex(s0.index, method="ffill")
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 하이킨아시 음봉 조건별: 기본 4점 / 3점 이하 묶음 안에서 30일 뒤 -10%↓ (음봉 아님=양봉 vs 음봉)"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다"); D = load()
    names = ["일봉 음봉", "주봉 음봉", "월봉 음봉", "셋 중 하나라도 음봉"]
    R = {g: {k: [] for k in range(4)} for g in ("합계", "미국 대형주", "미국 아무 종목(추첨)", "한국 ETF")}
    for nm in MAIN:
        m, S = D["G"][nm]
        for t, s0 in S.items():
            a = s0["Adj Close"].values.astype(float); n = len(a); ix = s0.index; mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float)
            s = pd.Series(a); m200 = s.rolling(200).mean().values; hi = s.rolling(250, min_periods=60).max().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]
            bd = pd.Series(hab(s0.Open.values, s0.High.values, s0.Low.values, s0.Close.values), index=ix).shift(1).fillna(False).values.astype(bool)
            bw = per(s0, "W-FRI").fillna(False).values.astype(bool); bm = per(s0, "ME" if hasattr(pd.offsets, "MonthEnd") else "M").fillna(False).values.astype(bool)
            with np.errstate(invalid="ignore"):
                C = np.array([a > m200, m200 > p20, a / hi - 1 >= -0.10, mk == 1]); ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk)
            X = np.array([bd, bw, bm, bd | bw | bm])
            for i in range(252, n - 30, 5):
                if not ok[i]: continue
                base = 1 if C[:, i].sum() == 4 else 0; r = a[i + 30] / a[i] - 1
                for k in range(4):
                    R["합계"][k].append((base, bool(X[k, i]), r)); R[nm][k].append((base, bool(X[k, i]), r))
    for g, d in R.items():
        print("\n===== %s =====" % g)
        for k in range(4):
            v = d[k]; out = []
            for base, bn in ((1, "4점"), (0, "3점이하")):
                T = [x[2] for x in v if x[0] == base and x[1]]; F = [x[2] for x in v if x[0] == base and not x[1]]
                if len(T) < 30 or len(F) < 30: out.append("%s 표본부족" % bn); continue
                out.append("%s: 음봉 %5d건 -10%%↓ %4.1f%% 중앙 %+4.1f%% 오름 %2.0f%% | 아님 %5d건 -10%%↓ %4.1f%% 중앙 %+4.1f%% 오름 %2.0f%%" % (bn, len(T), (np.array(T) <= -.1).mean() * 100, np.median(T) * 100, (np.array(T) > 0).mean() * 100, len(F), (np.array(F) <= -.1).mean() * 100, np.median(F) * 100, (np.array(F) > 0).mean() * 100))
            print("  %s\n     %s\n     %s" % (names[k], out[0], out[1]))
main()
