# 40주선보다 얼마나 위에 있느냐에 따라 앞으로 13주의 변동성(표준편차)이 어떻게 다른가. 구글 호출 없음
# 주봉 = 일봉을 금요일 종가로 묶음. 위치 = 주봉 종가 / 40주 평균 - 1. 결과 = 그 주 종가 기준 앞으로 13주
from bt_c_lib import *
import traceback
BINS = [("40주선 아래", -9, 0), ("0~30% 위", 0, .3), ("+30~60%", .3, .6), ("+60~100%", .6, 1.0), ("+100~150%", 1.0, 1.5), ("+150% 이상", 1.5, 99)]
def main():
    D = load()
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]; R = {b[0]: [] for b in BINS}; V = {b[0]: [] for b in BINS}; N = 0
        for t, s0 in S.items():
            try: c = s0["Close"].astype(float).dropna(); w = c.resample("W-FRI").last().dropna().values
            except Exception: continue
            n = len(w)
            if n < 120: continue
            N += 1
            sma = pd.Series(w).rolling(40).mean().values; wr = np.diff(np.log(w))
            for i in range(40, n - 13):
                g = w[i] / sma[i] - 1
                for b, lo, hi in BINS:
                    if lo <= g < hi:
                        R[b].append(w[i+13] / w[i] - 1); V[b].append(np.std(wr[i:i+13], ddof=1) * np.sqrt(52)); break
        print("\n[%s] 종목 %d개 · 상장폐지 없음 · 겹치는 주 포함" % (nm, N))
        print("  %-12s %8s | 13주 수익률: %7s %7s %7s | 앞으로 13주 주간 변동(연환산 %%)" % ("40주선 대비", "건수", "표준편차", "평균", "중앙"))
        for b, lo, hi in BINS:
            a = np.array(R[b]); v = np.array(V[b])
            if len(a) < 50: print("  %-12s 표본 부족 %d" % (b, len(a))); continue
            print("  %-12s %8d |            %6.1f%% %6.1f%% %6.1f%% | 중앙 %5.1f%%" % (b, len(a), a.std(ddof=1) * 100, a.mean() * 100, np.median(a) * 100, np.median(v) * 100))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try: main()
    except Exception: traceback.print_exc(file=sys.stdout)
