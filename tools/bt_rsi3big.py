# 주봉 RSI(9)의 '큰 덩어리'만 셈: 봉우리가 big 이상이고, 봉우리에서 10 넘게 내려와야 덩어리가 끝남. 70을 살짝 넘은 것은 안 셈. 구글 호출 없음. 앱 변경 없음
from bt_tridiv import *
def humps(r, h, big=73, rev=10, far=40, brk=40):               # 가격 고점이 앞 큰 덩어리보다 높고, 봉우리 사이가 far주 안이고, 사이에 RSI가 brk 아래로 안 꺾이면 번호가 이어짐. e = 끝난 게 보인 주(그 주까지의 값만 씀)
    P = []; up = True; hi = lo = None; a = 0
    for i in range(len(r)):
        if np.isnan(r[i]): continue
        if hi is None: hi = lo = i; a = i
        if up:
            if r[i] > r[hi]: hi = i
            if r[hi] - r[i] >= rev:
                if r[hi] >= big: P.append(dict(a=a, p=hi, e=i, top=np.nanmax(h[a:i+1])))
                up = False; lo = i
        else:
            if r[i] < r[lo]: lo = i
            if r[i] - r[lo] >= rev: up = True; hi = i; a = lo
    k = 0
    for q, z in enumerate(P):
        y = P[q-1] if q else None; k = k + 1 if y and z["p"] - y["p"] <= far and z["top"] > y["top"] and np.nanmin(r[y["p"]:z["p"]+1]) >= brk else 1; z["k"] = k
    return P
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; C = {t: (rs(w["ac"], 9), w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1) for t, w in W.items()}
    print("주봉 RSI(9) 큰 덩어리. 종목 %d개. 잰 시점 = 봉우리에서 RSI가 10 내려온 다음 주 시가. 가격 고점이 매번 더 높아야 번호가 이어짐. 배당 포함. ⚠ 상장폐지 종목 없음" % len(W))
    def ln(nm, q):
        if len(q) < 10: print("   %-10s %5d건 표본 부족" % (nm, len(q))); return
        print("   %-10s %5d건 종목 %3d | 꼭대기에서 1년 안 -30%%↓ %2.0f%% -50%%↓ %2.0f%% | 판 값에서 -20%%↓ %2.0f%% -30%%↓ %2.0f%% | 새 고점 %2.0f%% | 1년 뒤 이익 %2.0f%% 중앙 %+.0f%% 평균 %+.0f%% | 26주 중앙 %+.0f%%" % (nm, len(q), q.t.nunique(), (q.t52 <= -30).mean() * 100, (q.t52 <= -50).mean() * 100, (q.m52 <= -20).mean() * 100, (q.m52 <= -30).mean() * 100, q.np.mean() * 100, (q.r52 > 0).mean() * 100, q.r52.median(), q.r52.mean(), q.r26.median()))
    for lab, kw in (("봉우리 73 이상 (보내주신 차트에 맞춘 기준)", {}), ("봉우리 80 이상 (아주 큰 것만)", dict(big=80)), ("봉우리 73 이상, 15 내려와야 끝", dict(rev=15)), ("봉우리 73 이상, 사이가 아무리 꺾여도 이어 셈", dict(brk=0, far=60))):
        R = []
        for t, w in W.items():
            n = len(w["c"]); r, G = C[t]; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
            for z in humps(r, h, **kw):
                s = z["e"] + 1; g = G[z["a"]:z["e"]+1]
                if s + 52 > n or np.isnan(g).all(): continue
                e = o[s]; R.append(dict(t=t, d=w["d"][z["e"]], k=z["k"], g=np.nanmax(g) * 100, r26=(c[s+25] / e - 1) * 100, r52=(c[s+51] / e - 1) * 100, m52=(l[s:s+52].min() / e - 1) * 100, t52=(l[z["e"]:s+52].min() / z["top"] - 1) * 100, np=h[s:s+52].max() > z["top"]))
        R = pd.DataFrame(R); mid = R.d.median(); print("\n===== %s =====" % lab)
        for nm, lo, hi in (("전체", -999, 9999), ("40주선 +30% 미만", -999, 30), ("+30~60%", 30, 60), ("+60~100%", 60, 100), ("+100% 이상", 100, 9999)):
            q = R[(R.g >= lo) & (R.g < hi)]; print("  ■ " + nm)
            for a, b, x in ((1, 1, "1번째"), (2, 2, "2번째"), (3, 3, "3번째"), (4, 99, "4번째 이상")): ln(x, q[(q.k >= a) & (q.k <= b)])
            A, B_ = q[q.k == 3], q[q.k < 3]
            if min(len(A), len(B_)) >= 20:
                F = [(A[f(A)], B_[f(B_)]) for f in (lambda u: u.d < mid, lambda u: u.d >= mid)]
                print("     3번째 - (1·2번째): 꼭대기에서 -30%%↓ %s %%p | 1년 수익 평균 %s %%p | 앞 절반 %+.0f · 뒤 절반 %+.0f %%p" % (boot(A, B_, "t52", lambda s: (s <= -30) * 100), boot(A, B_, "r52", lambda s: s), *[((u.t52 <= -30).mean() - (v.t52 <= -30).mean()) * 100 for u, v in F]))
    print("\n===== 보내주신 종목 (73 기준) =====")
    for t in "MU SNDK LITE 000660.KS SOXL RKLB NTSK".split():
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS])
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60])); continue
        n = len(w["c"]); r = rs(w["ac"], 9); L = humps(r, w["ah"]); print("  [%s] 큰 덩어리 %d번 · 지금 RSI %.0f" % (t, len(L), r[-1]))
        for z in [z for z in L if z["k"] >= 3 or z["p"] >= n - 70][-12:]:
            m = min(z["e"] + 53, n); print("     봉우리 %s RSI %.0f %d번째 · 꼭대기에서 %s 최저 %+.0f%% · 꼭대기 대비 그 뒤 최고 %+.0f%%" % (str(w["d"][z["p"]])[:10], r[z["p"]], z["k"], "1년" if z["e"] + 53 <= n else "지금까지", (w["al"][z["e"]:m].min() / z["top"] - 1) * 100, (w["ah"][z["e"]:m].max() / z["top"] - 1) * 100))
if __name__ == "__main__": main()
