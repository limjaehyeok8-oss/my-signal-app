# 상승 추세(종가 > 200일선 이고 200일선이 20일 전보다 높음)인 날만 놓고, 점수(2~5점)별로 샀을 때. 구글 호출 없음. 정보 제공용
from bt_c_lib import *
CAT = (("2점(빨강)", lambda s: s == 2), ("3점(노랑)", lambda s: s == 3), ("4점(노랑)", lambda s: s == 4), ("5점(초록)", lambda s: s == 5), ("상승 추세 아무 날", lambda s: s >= 2))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 상승 추세(종가 > 200일선, 200일선이 20일 전보다 높음)인 날만, 점수별로 샀을 때"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("이 조건이면 점수는 최소 2점. 2점 = 나머지 3개(1년 고점 -10%% 밖·과열 아님·시장 강세)가 다 안 맞는 날. 다음 날 시가에 삼, 비용 %.2f%% 뺌, 배당 포함. 5거래일마다 한 번씩 뽑음" % FEE); D = load()
    for nm in MAIN:
        m, S = D["G"][nm]; R = {k: [] for k, _ in CAT}
        for t, s0 in S.items():
            o, h, l, c, a = [s0[k].values.astype(float) for k in COLS[:5]]; n = len(c); f = a / c; ao, al = o * f, l * f; ix = s0.index
            mk = D["REG"][m].reindex(ix, method="ffill").values.astype(float); sc = score(a, mk); m200 = pd.Series(a).rolling(200).mean().values; p20 = np.r_[np.full(20, np.nan), m200[:-20]]
            up = (a > m200) & (m200 > p20)
            for i in range(252, n - 61, 5):
                if sc[i] < 0 or not up[i]: continue
                e = ao[i + 1]; q = dict(d=ix[i], f={H: ((a[i + H] / e - 1) * 100 - FEE, (al[i + 1:i + H + 1].min() / e - 1) * 100) for H in HS if i + H < n})
                for k, fn in CAT:
                    if fn(sc[i]): R[k].append(q)
        print("\n" + "=" * 10, nm, "· 종목 %d개" % len(S), "=" * 10)
        for H in (30, 60):
            print("\n[%d거래일 뒤]" % H)
            for k, _ in CAT: print("  %-16s" % k, cell(R[k], H))
main()
