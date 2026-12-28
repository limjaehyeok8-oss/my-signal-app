# 4점 조건판에 조건 하나를 더 붙이면 -10%↓(30일)가 더 갈리는지. 기본점수 4점 / 3점 이하 두 묶음 안에서 후보 조건이 참/거짓일 때 비교. 구글 호출 없음
from bt_c_lib import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 후보 조건별: 기본 4점 묶음 / 3점 이하 묶음 안에서 30일 뒤 -10%↓ 비율 (참 vs 거짓)"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다"); D = load()
    names = ["200일선 +60% 미만(너무 안 오름)", "60일 수익 플러스", "변동성 연 60% 미만", "52주 저점 +30%↑(바닥 아님)"]
    R = {g: {k: [] for k in range(4)} for g in ("합계", "미국 대형주", "미국 아무 종목(추첨)", "한국 ETF")}
    for nm in MAIN:
        m, S = D["G"][nm]
        for t, s0 in S.items():
            a = s0["Adj Close"].values.astype(float); n = len(a); ix = s0.index; mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float)
            s = pd.Series(a); m200 = s.rolling(200).mean().values; hi = s.rolling(250, min_periods=60).max().values; lo = s.rolling(250, min_periods=60).min().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]
            vol = s.pct_change().rolling(20).std().values * np.sqrt(252)
            with np.errstate(invalid="ignore"):
                C = np.array([a > m200, m200 > p20, a / hi - 1 >= -0.10, mk == 1]); ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk) & ~np.isnan(vol)
                X = np.array([a / m200 - 1 < 0.6, np.r_[np.full(60, False), a[60:] > a[:-60]], vol < 0.6, a / lo - 1 >= 0.3])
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
                out.append("%s: 참 %5d건 -10%%↓ %4.1f%% 중앙 %+4.1f%% | 거짓 %5d건 -10%%↓ %4.1f%% 중앙 %+4.1f%%" % (bn, len(T), (np.array(T) <= -.1).mean() * 100, np.median(T) * 100, len(F), (np.array(F) <= -.1).mean() * 100, np.median(F) * 100))
            print("  %s\n     %s\n     %s" % (names[k], out[0], out[1]))
main()
