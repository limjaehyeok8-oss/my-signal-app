# 과열이 꺾인 걸 확인한 다음 주에 팔았을 때: 바로 빠졌나, 더 오른 뒤 빠졌나 (주봉 RSI(14), bt_rsi3app과 같은 기준). 구글 호출 없음
from bt_rsi3big import *
def order(h, l, e, top):                                       # 판 값 e, 그 뒤 52주. 30% 아래로 처음 내려간 주와 그 앞 주까지의 최고 (같은 주는 순서를 모르니 앞에 안 넣음)
    j = np.flatnonzero(l <= e * .7); q = int(j[0]) if len(j) else -1; m = h[:q].max() if q > 0 else e if q == 0 else h.max()
    return dict(dn=q >= 0, wk=q + 1 if q >= 0 else np.nan, pre=(max(m, e) / e - 1) * 100, nt=m > top)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    R = []
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
        for z in humps(r, h):
            s = z["e"] + 1; g = G[z["a"]:z["e"]+1]
            if s + 52 > n or np.isnan(g).all(): continue
            R.append(dict(t=t, d=w["d"][z["e"]], g=np.nanmax(g) * 100, sell=(o[s] / z["top"] - 1) * 100, r52=(c[s+51] / o[s] - 1) * 100, mx=(h[s:s+52].max() / o[s] - 1) * 100, **order(h[s:s+52], l[s:s+52], o[s], z["top"])))
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개. 판 때 = RSI가 봉우리에서 10 꺾인 다음 주 시가. 그 뒤 1년. ⚠ 상장폐지 종목 없음" % len(S))
    for lo, hi in ((-999, 30), (30, 60), (60, 100), (100, 150), (150, 9999), (100, 9999)):
        for nm, f in (("모두", R.d == R.d), ("앞 절반", R.d < mid), ("뒤 절반", R.d >= mid)):
            q = R[(R.g >= lo) & (R.g < hi) & f]; A = q[q.dn]
            if len(A) < 10: print("  40주선 %s~%s%% %s: 표본 부족 %d" % (lo, hi, nm, len(A))); continue
            P = lambda m: m.mean() * 100
            print("  40주선 %s~%s%% %s %d건 | 팔 때 이미 꼭대기에서 %+.0f%% | 30%%↓ 겪음 %.0f%% = 바로(10%%도 못 오르고) %.0f%% + 10~30%% 오른 뒤 %.0f%% + 30~100%% 오른 뒤 %.0f%% + 두 배 넘게 오른 뒤 %.0f%% · 안 겪음 %.0f%% | 겪은 것 중 고점 먼저 넘김 %.0f%% · 빠지기 전 최고 중앙 %+.0f%% · 30%%↓까지 중앙 %.0f주 | 1년 뒤 판 값보다: +30%%↑ %.0f%% 0~30%% %.0f%% -30~0%% %.0f%% -30%%↓ %.0f%%" % (lo, hi, nm, len(q), q.sell.median(), P(q.dn), P(q.dn & (q.pre < 10)), P(q.dn & (q.pre >= 10) & (q.pre < 30)), P(q.dn & (q.pre >= 30) & (q.pre < 100)), P(q.dn & (q.pre >= 100)), P(~q.dn), P(A.nt), A.pre.median(), A.wk.median(), P(q.r52 >= 30), P((q.r52 >= 0) & (q.r52 < 30)), P((q.r52 < 0) & (q.r52 > -30)), P(q.r52 <= -30)))
if __name__ == "__main__": main()
