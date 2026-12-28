# '지금 사도 되나요' 5개 조건을 하나씩 따로 봄: 나머지 4개가 다 맞는 날에서, 이 조건만 맞을 때 vs 안 맞을 때. 구글 호출 없음. 정보 제공용
from bt_c_lib import *
NM = ("a 종가가 200일선 위", "b 200일선이 20일 전보다 높음", "d 1년 고점 -10% 밖", "e 과열 아님 (RSI 70 미만 · 20일선 +8% 이내)", "m 시장이 200일선 위")
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 5개 조건을 하나씩 따로: 나머지 4개가 다 맞는 날만 놓고, 이 조건이 맞을 때(O) vs 안 맞을 때(X)"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("다음 날 시가에 삼, 비용 %.2f%% 뺌, 배당 포함. 5거래일마다 한 번씩 뽑음" % FEE); D = load()
    for nm in MAIN:
        m, S = D["G"][nm]; R = {(j, v): [] for j in range(5) for v in (0, 1)}
        for t, s0 in S.items():
            o, h, l, c, a = [s0[k].values.astype(float) for k in COLS[:5]]; n = len(c); f = a / c; ao, al = o * f, l * f; ix = s0.index
            mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float); s = pd.Series(a); m200 = s.rolling(200).mean().values; m20 = s.rolling(20).mean().values; hi = s.rolling(250, min_periods=60).max().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]
            with np.errstate(invalid="ignore"): L = np.array([a > m200, m200 > p20, a / hi - 1 >= -0.10, (a / m20 - 1 <= 0.08) & (rsi14(a) < 70), mk == 1]); ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk)
            for i in range(252, n - 61, 5):
                if not ok[i]: continue
                e = ao[i + 1]; q = dict(d=ix[i], f={H: ((a[i + H] / e - 1) * 100 - FEE, (al[i + 1:i + H + 1].min() / e - 1) * 100) for H in HS if i + H < n})
                for j in range(5):
                    if all(L[k][i] for k in range(5) if k != j): R[(j, int(L[j][i]))].append(q)
        print("\n" + "=" * 10, nm, "· 종목 %d개" % len(S), "=" * 10)
        for H in (30, 60):
            print("\n[%d거래일 뒤]" % H)
            for j in range(5):
                for v, lab in ((1, "O 맞음"), (0, "X 안 맞음")): print("  %-34s %-8s" % (NM[j], lab), cell(R[(j, v)], H))
main()
