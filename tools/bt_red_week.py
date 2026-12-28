# 점수별로 산 뒤 1주(5거래일)·2주(10거래일). 구글 호출 없음. 정보 제공용
from bt_c_lib import *
import bt_c_lib as L
L.HS = (5, 10, 15)
CAT = (("빨강(2점 이하)", lambda s: s <= 2), ("노랑(3~4점)", lambda s: 3 <= s <= 4), ("초록(5점)", lambda s: s == 5), ("아무 날", lambda s: s >= 0))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 점수별로 산 뒤 1주(5거래일)·2주(10거래일)·3주 (점수 = 앱 '지금 사도 되나요')"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("다음 날 시가에 삼, 비용 %.2f%% 뺌, 배당 포함. 5거래일마다 한 번씩 뽑음" % FEE); D = load()
    for nm in MAIN:
        m, S = D["G"][nm]; R = {k: [] for k, _ in CAT}
        for t, s0 in S.items():
            o, h, l, c, a = [s0[k].values.astype(float) for k in COLS[:5]]; n = len(c); f = a / c; ao, al = o * f, l * f; ix = s0.index
            mk = REG = D["REG"][m].reindex(ix, method="ffill").values.astype(float); sc = score(a, mk)
            for i in range(252, n - 20, 5):
                if sc[i] < 0: continue
                e = ao[i + 1]; q = dict(d=ix[i], f={H: ((a[i + H] / e - 1) * 100 - FEE, (al[i + 1:i + H + 1].min() / e - 1) * 100) for H in (5, 10, 15)})
                for k, fn in CAT:
                    if fn(sc[i]): R[k].append(q)
        print("\n" + "=" * 10, nm, "· 종목 %d개" % len(S), "=" * 10)
        for H in (5, 10, 15):
            print("\n[%d거래일 뒤]" % H)
            for k, _ in CAT: print("  %-16s" % k, cell(R[k], H))
main()
