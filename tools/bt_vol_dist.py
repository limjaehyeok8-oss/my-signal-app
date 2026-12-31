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
        print("\n[%s] 종목 %d개 · 상장폐지 없음 · 겹치는 주 포함 · 40주선 위치별 앞으로 13주 종가 수익률이 어디에 몰렸나" % (nm, N))
        CUT = [-1, -.3, -.1, .1, .3, 9]; LB = ["-30%↓", "-30~-10", "-10~+10", "+10~+30", "+30%↑"]
        print("  %-11s %7s | %s | 하위10%% 하위25%% 중앙 상위25%% 상위10%% | 표준편차" % ("위치", "건수", " ".join("%8s" % x for x in LB)))
        for b, lo, hi in BINS:
            a_ = np.array(R[b])
            if len(a_) < 50: print("  %-11s 표본 부족 %d" % (b, len(a_))); continue
            h = np.histogram(a_, bins=CUT)[0] / len(a_) * 100; q = np.percentile(a_, [10, 25, 50, 75, 90]) * 100
            print("  %-11s %7d | %s | %+5.0f%% %+5.0f%% %+5.0f%% %+5.0f%% %+5.0f%% | %5.1f%%" % (b, len(a_), " ".join("%7.0f%%" % x for x in h), q[0], q[1], q[2], q[3], q[4], a_.std(ddof=1) * 100))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try: main()
    except Exception: traceback.print_exc(file=sys.stdout)
