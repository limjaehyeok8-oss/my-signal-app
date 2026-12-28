# 점수 6점 만점(기존 4조건 + 변동성 연 60% 미만 + 200일선 +60% 미만) 점수별 성적, 5점 만점(변동성만 추가) 비교. 구글 호출 없음
from bt_c_lib import *
HZ = (15, 30, 60)
def stat(v, j):
    x = v[:, j]; return "중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -10%%↓ %4.1f%% +10%%↑ %4.1f%%" % (np.median(x) * 100, x.mean() * 100, (x > 0).mean() * 100, (x <= -.1).mean() * 100, (x >= .1).mean() * 100)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 6점(4조건+변동성<연60%+200일선+60%미만) / 5점(4조건+변동성<연60%) 점수별 이후 성적"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다. 그날 종가 매수, 5거래일마다 한 번 뽑음"); D = load()
    G = ("합계", "미국 대형주", "미국 아무 종목(추첨)", "한국 ETF")
    A6 = {g: {k: [] for k in range(7)} for g in G}; A5 = {g: {k: [] for k in range(6)} for g in G}
    for nm in MAIN:
        m, S = D["G"][nm]
        for t, s0 in S.items():
            a = s0["Adj Close"].values.astype(float); n = len(a); ix = s0.index; mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float)
            s = pd.Series(a); m200 = s.rolling(200).mean().values; hi = s.rolling(250, min_periods=60).max().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]; vol = s.pct_change().rolling(20).std().values * np.sqrt(252)
            with np.errstate(invalid="ignore"):
                C = np.array([a > m200, m200 > p20, a / hi - 1 >= -0.10, mk == 1]); ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk) & ~np.isnan(vol)
                E1 = vol < 0.6; E2 = a / m200 - 1 < 0.6
            for i in range(252, n - 60, 5):
                if not ok[i]: continue
                b = int(C[:, i].sum()); r = [a[i + H] / a[i] - 1 for H in HZ]
                for g in ("합계", nm): A5[g][b + int(E1[i])].append(r); A6[g][b + int(E1[i]) + int(E2[i])].append(r)
    for name, A, top in (("6점 만점", A6, 7), ("5점 만점", A5, 6)):
        print("\n######## %s ########" % name)
        for g in G:
            print("\n===== %s =====" % g)
            for k in range(top):
                v = np.array(A[g][k])
                if len(v) < 30: print("  %d점 표본 부족" % k); continue
                print("  %d점 %6d건 | " % (k, len(v)) + " | ".join("%d일 %s" % (H, stat(v, j)) for j, H in enumerate(HZ) if H == 30))
        print("\n  (합계 15일·60일) ")
        for k in range(top):
            v = np.array(A["합계"][k])
            if len(v) >= 30: print("  %d점 15일 %s | 60일 %s" % (k, stat(v, 0), stat(v, 2)))
main()
