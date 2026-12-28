# '지금 사도 되나요' 4개 조건판(과열 조건 뺌): 점수 0~4별로 [15·30·45·60거래일 뒤 내려 있던 비율, -10% 넘게 빠진 비율]. 구글 호출 없음. 정보 제공용
from bt_c_lib import *
HZ = (15, 30, 45, 60)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 4개 조건(a 종가>200일선 · b 200일선 오르는 중 · d 1년 고점 -10% 밖 · m 시장 200일선 위) 점수별 성적"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("그날 종가 기준, H거래일 뒤 종가가 그날 종가보다 낮은 비율 / 10%% 넘게 낮은 비율. 5거래일마다 한 번 뽑음 (미국 대형주 + 미국 추첨 + 한국 ETF 를 합침)"); D = load()
    ALL = {g: {k: [] for k in range(5)} for g in ("합계", "미국 대형주", "미국 아무 종목(추첨)", "한국 ETF")}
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
    for g, d in ALL.items():
        print("\n===== %s =====" % g)
        for k in range(5):
            v = np.array(d[k]); 
            if len(v) < 30: print("  %d점  %6d건 표본 부족" % (k, len(v))); continue
            print("  %d점  %6d건 | " % (k, len(v)) + " | ".join("%d일 내려 %2.0f%% · -10%%↓ %4.1f%%" % (H, (v[:, j] < 0).mean() * 100, (v[:, j] <= -.10).mean() * 100) for j, H in enumerate(HZ)))
    print("\nSAFE_TB4 =", json.dumps([[[round((np.array(ALL["합계"][k])[:, j] < 0).mean() * 100), round((np.array(ALL["합계"][k])[:, j] <= -.10).mean() * 100, 1)] for j in range(4)] for k in range(5)]))
main()
