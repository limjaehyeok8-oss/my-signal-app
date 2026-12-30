# 과열(주봉 RSI(14) 73 이상) 중 40주선 +150%를 처음 넘은 뒤 최고점이 어디까지, 언제 왔나. 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
def peak(h, l, m, cut):                                        # 산 값 m, 그 뒤 주들. 그때까지 최고가에서 cut 넘게 빠지기 전 최고가와 그 주(1부터). 같은 주의 고가와 저가는 순서를 몰라 앞 주까지의 최고가와 비교. 0 = 더 못 오름
    t, w = m, 0
    for i in range(len(h)):
        if l[i] <= t * (1 - cut): return t, w, True
        if h[i] > t: t, w = h[i], i + 1
    return t, w, False
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load(); S = {}; R = []
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    for t, x in S.items():
        w = weekly(x); n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l = w["ao"], w["ah"], w["al"]
        for z in humps(r, h):
            q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
            if not q or q[0] + 53 > n: continue
            s = q[0] + 1; m = o[s]; H, L = h[s:s+52], l[s:s+52]; j = int(np.argmax(H)); v = dict(t=t, d=w["d"][q[0]], k=z["k"], y=(H.max() / m - 1) * 100, yw=j + 1, yd=(min(L[:j].min() if j else m, m) / m - 1) * 100, aft=(L[j:].min() / H[j] - 1) * 100)
            for c in (20, 30):
                p, a, b = peak(H, L, m, c / 100); v["p%d" % c] = (p / m - 1) * 100; v["w%d" % c] = a; v["b%d" % c] = b
            R.append(v)
    R = pd.DataFrame(R); mid = R.d.median(); Q = lambda v: " ".join("%d%%째 %+.0f%%" % (a * 100, v.quantile(a)) for a in (.1, .25, .5, .75, .9)); P = lambda v: v.mean() * 100
    print("종목 %d개. 기준 값 = +150%%를 처음 넘은 다음 주 시가. 그 뒤 1년. ⚠ 상장폐지 종목 없음" % len(S))
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("1번째 과열", R[R.k == 1])):
        print("\n■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for k, w_, x in (("y", "yw", "1년 안 최고점"), ("p30", "w30", "최고가에서 30% 빠지기 전 최고점"), ("p20", "w20", "최고가에서 20% 빠지기 전 최고점")):
            u = q[k]; print("   %-22s %s | 10%%도 못 감 %.0f%% · 10~30%% %.0f%% · 30~50%% %.0f%% · 50~100%% %.0f%% · 100~200%% %.0f%% · 200%%↑ %.0f%% | 최고점까지 중앙 %.0f주 (4주 안 %.0f%% · 13주 안 %.0f%% · 26주 넘게 %.0f%%)" % (x, Q(u), P(u < 10), P((u >= 10) & (u < 30)), P((u >= 30) & (u < 50)), P((u >= 50) & (u < 100)), P((u >= 100) & (u < 200)), P(u >= 200), q[w_].median(), P(q[w_] <= 4), P(q[w_] <= 13), P(q[w_] > 26)))
        print("   1년 최고점 찍기 전에 기준 값보다 20%%↓ 먼저 겪음 %.0f%% · 30%%↓ %.0f%% | 최고점 뒤 남은 1년 안 하락 중앙 %+.0f%% | 1년 안에 최고가 대비 30%% 하락을 겪음 %.0f%%" % (P(q.yd <= -20), P(q.yd <= -30), q.aft.median(), P(q.b30)))
if __name__ == "__main__": main()
