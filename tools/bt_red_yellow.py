# 빨강(2점 이하) → 노랑(3~4점) 으로 바뀐 날에 샀을 때. 구글 호출 없음. 정보 제공용
from bt_c_lib import *
CAT = ("빨강→노랑(3~4점) 첫날", "빨강→초록(5점) 첫날", "오래 빨강(10일 중 8일↑) 뒤 노랑·초록 첫날", "계속 노랑(3~4점)", "계속 초록(5점)", "빨강(2점 이하)인 날", "아무 날")
def rows(mkt, S, REG):
    R = {k: [] for k in CAT}
    for t, s0 in S.items():
        o, h, l, c, a = [s0[k].values.astype(float) for k in COLS[:5]]; n = len(c); f = a / c; ao, al = o * f, l * f; ix = s0.index
        mk = REG[mkt].reindex(ix, method="ffill").values.astype(float); sc = score(a, mk); last = -99
        def fw(i): e = ao[i + 1]; return {H: ((a[i + H] / e - 1) * 100 - FEE, (al[i + 1:i + H + 1].min() / e - 1) * 100) for H in HS if i + H < n}
        for i in range(252, n - 61):
            if sc[i] < 0 or sc[i - 1] < 0: continue
            q = None
            if sc[i] >= 3 and sc[i - 1] <= 2:
                if i - last >= 5:                               # 빨강·노랑을 오락가락하는 것은 첫 전환만 셈
                    last = i; q = dict(d=ix[i], f=fw(i)); R[CAT[0] if sc[i] <= 4 else CAT[1]].append(q)
                    if (sc[i - 10:i] <= 2).sum() >= 8 and (sc[i - 10:i] >= 0).all(): R[CAT[2]].append(q)
            elif i % 5 == 0:
                q = dict(d=ix[i], f=fw(i)); R[CAT[6]].append(q)
                if sc[i] <= 2: R[CAT[5]].append(q)
                elif sc[i] <= 4 and sc[i - 1] >= 3: R[CAT[3]].append(q)
                elif sc[i] == 5 and sc[i - 1] == 5: R[CAT[4]].append(q)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 빨강(2점 이하)에서 노랑(3~4점)·초록(5점)으로 바뀐 날 샀을 때 (점수 = 앱 '지금 사도 되나요')"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("전환일 = 점수가 어제 2점 이하 → 오늘 3점 이상인 첫날 (5일 안에 또 전환하면 안 셈). 다음 날 시가에 삼, 비용 %.2f%% 뺌, 배당 포함. 비교 묶음(계속 노랑·계속 초록·빨강·아무 날)은 5거래일마다 한 번씩 뽑음" % FEE); D = load()
    for nm in MAIN:
        m, S = D["G"][nm]; R = rows(m, S, D["REG"]); title(nm, S, R[CAT[0]] + R[CAT[1]])
        for pn, pf in halves(R[CAT[6]]):
            for H in (30, 60):
                print("\n[%s · %d거래일 뒤]" % (pn, H))
                for k in CAT: print("  %-34s" % k, cell([q for q in R[k] if pf(q)], H))
main()
