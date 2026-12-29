# 시가총액(그때 종가 x 현재 발행주식수, 자사주·증자는 반영 못함)별로 '지금 사도 되나요' 점수별 이후 수익. 구글 호출 없음
from bt_c_lib import *
import yfinance as yf
HZ = (15, 30, 60)
TIERS = [("초대형 2000억달러↑", 2e11, 1e18), ("대형 100~2000억", 1e10 * 1.0, 2e11), ("중형 20~100억", 2e9, 1e10), ("소형 20억 미만", 0, 2e9)]
TIERS[1] = ("대형 100~2000억", 1e10, 2e11); TIERS[2] = ("중형 20~100억", 2e9, 1e10)
def shares(t):
    try:
        v = yf.Ticker(t).fast_info.get("shares")
        if v: return float(v)
    except Exception: pass
    try:
        v = yf.Ticker(t).info.get("sharesOutstanding")
        if v: return float(v)
    except Exception: pass
    return None
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 시가총액별 · 점수별 이후 수익 (그날 종가 매수 → H거래일 뒤 종가)"); print("⚠ 상장폐지 종목 없음 · 시총 = 그날 종가 x 현재 발행주식수 (근사)"); D = load()
    R = {tn[0]: {k: [] for k in range(5)} for tn in TIERS}; miss = 0; used = 0
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]
        for t, s0 in S.items():
            sh = shares(t)
            if not sh: miss += 1; continue
            used += 1
            a = s0["Adj Close"].values.astype(float); cl = s0["Close"].values.astype(float); n = len(a); ix = s0.index; mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float)
            s = pd.Series(a); m200 = s.rolling(200).mean().values; hi = s.rolling(250, min_periods=60).max().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]
            with np.errstate(invalid="ignore"): C = np.array([a > m200, m200 > p20, a / hi - 1 >= -0.10, mk == 1]); ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk)
            for i in range(252, n - 60, 5):
                if not ok[i]: continue
                cap = cl[i] * sh; got = int(C[:, i].sum()); r = [a[i + H] / a[i] - 1 for H in HZ]
                for tn, lo, hi_ in TIERS:
                    if lo <= cap < hi_: R[tn][got].append(r); break
    print("주식수 확인된 종목 %d개 · 못 구한 종목 %d개" % (used, miss))
    for tn, d in R.items():
        print("\n===== %s =====" % tn)
        for k in range(5):
            v = np.array(d[k])
            if len(v) < 50: print("  %d점 표본 부족 (%d건)" % (k, len(v))); continue
            print("  %d점 %6d건 | " % (k, len(v)) + " | ".join("%d일 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -10%%↓ %4.1f%% +10%%↑ %4.1f%% 횡보(±10%%) %2.0f%%" % (H, np.median(v[:, j]) * 100, v[:, j].mean() * 100, (v[:, j] > 0).mean() * 100, (v[:, j] < -0.10).mean() * 100, (v[:, j] > 0.10).mean() * 100, (np.abs(v[:, j]) <= 0.10).mean() * 100) for j, H in enumerate(HZ)))
main()
