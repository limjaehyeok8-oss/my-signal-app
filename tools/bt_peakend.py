# 빨간 띠가 켜진 뒤 상승이 끝날 때까지(주봉 종가가 40주선 아래로 내려간 주) 최고가가 띠 가격의 몇 배였나. 조정을 겪고 다시 오른 것 포함, 기간 제한 없음. 구글 호출 없음. 앱 변경 없음
from bt_waves import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0
    for t, x in fetch(names()):
        n += 1
        try: R += one22(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("띠가 켜진 주 종가 = 0%%. 아직 안 끝난 상승은 뺌. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("1번째 띠", R[R.k == 1]), ("모든 띠", R), ("닮은 묶음", R[(R.k == 1) & (R.gap > -25)]), ("1번째 앞 절반", R[(R.k == 1) & (R.d < mid)]), ("1번째 뒤 절반", R[(R.k == 1) & (R.d >= mid)])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        a = (q["last"].to_numpy(float) - 1) * 100
        print("■ %s %d건 종목 %d | 끝날 때까지 중앙 %.0f주 | 최고가 10%%째 %+.0f 25%%째 %+.0f 중앙 %+.0f 75%%째 %+.0f 90%%째 %+.0f | 닿음 %s" % (nm, len(q), q.t.nunique(), q.wk.median(), *np.quantile(a, [.1, .25, .5, .75, .9]), " ".join("+%d%% %.1f%%" % (g, (a >= g - 1e-9).mean() * 100) for g in (10, 20, 30, 50, 75, 100, 150, 200))))
if __name__ == "__main__": main()
