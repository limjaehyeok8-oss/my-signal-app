# '지금 사도 되나요' 4점 만점 점수별 이후 수익 (1점 포함). 구글 호출 없음. 5거래일마다 한 번 뽑음
from bt_c_lib import *
HZ = (5, 15, 30, 60)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 점수(0~4)별 이후 수익률. 그날 종가 매수 → H거래일 뒤 종가 (배당 포함)"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다"); D = load()
    ALL = {g: {k: [] for k in range(5)} for g in ("합계", "미국 대형주", "미국 아무 종목(추첨)", "한국 ETF")}; NX = {k: [] for k in range(5)}
    for nm in MAIN:
        m, S = D["G"][nm]
        for t, s0 in S.items():
            a = s0["Adj Close"].values.astype(float); n = len(a); ix = s0.index; mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float)
            s = pd.Series(a); m200 = s.rolling(200).mean().values; hi = s.rolling(250, min_periods=60).max().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]
            with np.errstate(invalid="ignore"): C = np.array([a > m200, m200 > p20, a / hi - 1 >= -0.10, mk == 1]); ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk)
            for i in range(252, n - 60, 5):
                if not ok[i]: continue
                got = int(C[:, i].sum()); r = [a[i + H] / a[i] - 1 for H in HZ]
                ALL["합계"][got].append(r); ALL[nm][got].append(r)
                if ok[i + 5]: NX[got].append(int(C[:, i + 5].sum()))
    for g, d in ALL.items():
        print("\n===== %s =====" % g)
        for k in range(5):
            v = np.array(d[k])
            if len(v) < 30: print("  %d점 표본 부족" % k); continue
            print("  %d점 %6d건 | " % (k, len(v)) + " | ".join("%d일 표준편차 %4.1f%% 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -10%%↓ %4.1f%% +10%%↑ %4.1f%%" % (H, v[:, j].std() * 100, np.median(v[:, j]) * 100, v[:, j].mean() * 100, (v[:, j] > 0).mean() * 100, (v[:, j] <= -.1).mean() * 100, (v[:, j] >= .1).mean() * 100) for j, H in enumerate(HZ)))
    print("\n===== 일주일 뒤 점수 (합계) =====")
    for k in range(5):
        v = np.array(NX[k]); 
        if len(v): print("  %d점 → 같음 %2.0f%% · 올라감 %2.0f%% · 내려감 %2.0f%% · 3점↑ 됨 %2.0f%%" % (k, (v == k).mean() * 100, (v > k).mean() * 100, (v < k).mean() * 100, (v >= 3).mean() * 100))
main()
