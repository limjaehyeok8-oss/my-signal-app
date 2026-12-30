# 주봉 RSI(9) 과열 덩어리(70 이상)가 1·2·3번째일 때 그 뒤 성적. 구글 호출 없음. 앱 변경 없음. 정보 제공용
from bt_tridiv import *
def lumps(r, h, gap=3, far=40, brk=40):                         # 70 이상이 이어진 구간. gap주 미만으로 끊기면 한 덩어리. 앞 덩어리보다 가격 고점이 높고, 사이에 RSI가 brk 아래로 안 꺾이고, far주 안이면 번호가 이어짐
    L = []; i = 0; n = len(r)
    while i < n:
        if not r[i] >= 70: i += 1; continue
        a = b = i; j = i + 1
        while j < n and j - b <= gap:
            if r[j] >= 70: b = j
            j += 1
        L.append([a, b]); i = b + 1
    out = []; k = 0
    for q, (a, b) in enumerate(L):
        top = np.nanmax(h[a:b+1]); ok = q > 0 and a - L[q-1][1] <= far and top > out[-1]["top"] and np.nanmin(r[L[q-1][1]:a+1]) >= brk; k = k + 1 if ok else 1; out.append(dict(a=a, b=b, k=k, top=top, first=out[-1]["first"] if ok else a))
    return out
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; print("주봉 RSI(9)가 70 이상인 구간 = 과열 덩어리. 3주 이상 70 아래로 내려갔다 다시 오르면 새 덩어리. 가격 고점이 앞 덩어리보다 높고 사이에 RSI가 40 아래로 안 꺾였으면 번호가 이어짐. 종목 %d개" % len(W))
    print("잰 시점 = 덩어리가 끝난 게 보인 때(RSI가 3주째 70 아래) 다음 주 시가. 배당 포함. ⚠ 상장폐지 종목이 없음: 실제로는 떨어진 경우가 더 많았을 수 있음")
    def ev(w, z, s, n):
        o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]
        if s + 52 > n: return None
        e = o[s]; return dict(r26=(c[s+25] / e - 1) * 100, r52=(c[s+51] / e - 1) * 100, m26=(l[s:s+26].min() / e - 1) * 100, m52=(l[s:s+52].min() / e - 1) * 100, t52=(l[z["b"]:s+52].min() / z["top"] - 1) * 100, np=h[s:s+52].max() > z["top"], up=(h[s:s+52].max() / e - 1) * 100)
    def ln(nm, q):
        if len(q) < 10: print("   %-18s %5d건 표본 부족" % (nm, len(q))); return
        print("   %-18s %5d건 종목 %3d | 판 값에서 1년 안 -20%%↓ %2.0f%% -30%%↓ %2.0f%% -50%%↓ %2.0f%% | 꼭대기에서 1년 안 -30%%↓ %2.0f%% | 1년 안 새 고점 %2.0f%% | 뒤 수익 중앙 26주 %+.0f%% 1년 %+.0f%% (이익 %.0f%%, 평균 %+.0f%%)" % (nm, len(q), q.t.nunique(), (q.m52 <= -20).mean() * 100, (q.m52 <= -30).mean() * 100, (q.m52 <= -50).mean() * 100, (q.t52 <= -30).mean() * 100, q.np.mean() * 100, q.r26.median(), q.r52.median(), (q.r52 > 0).mean() * 100, q.r52.mean()))
    BK = (("전체", -999, 9999), ("40주선 +30% 미만", -999, 30), ("+30~60%", 30, 60), ("+60~100%", 60, 100), ("+100% 이상", 100, 9999))
    for lab, kw in (("기본 (3주 끊기면 새 덩어리)", {}), ("5주 끊겨야 새 덩어리", dict(gap=5)), ("RSI가 50 아래로 안 꺾인 것만 이어 셈", dict(brk=50))):
        R = []; g_ = kw.get("gap", 3)
        for t, w in W.items():
            n = len(w["c"]); r = rs(w["ac"], 9); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1
            for z in lumps(r, w["ah"], **kw):
                s = z["b"] + g_ + 1; v = ev(w, z, s, n); g = np.nanmax(G[z["a"]:z["b"]+1]) if not np.isnan(G[z["a"]:z["b"]+1]).all() else np.nan
                if v and not np.isnan(g): R.append(dict(t=t, d=w["d"][z["b"]], k=z["k"], g=g * 100, **v))
        R = pd.DataFrame(R); mid = R.d.median(); print("\n===== %s =====" % lab)
        for nm, lo, hi in BK:
            q = R[(R.g >= lo) & (R.g < hi)]; print("  ■ " + nm + (" (덩어리 안에서 가장 많이 벌어졌을 때)" if lo == -999 and hi == 30 else ""))
            for a, b, x in ((1, 1, "1번째"), (2, 2, "2번째"), (3, 3, "3번째"), (4, 99, "4번째 이상")): ln(x, q[(q.k >= a) & (q.k <= b)])
            A, B_ = q[q.k == 3], q[q.k < 3]
            if min(len(A), len(B_)) >= 20: print("     3번째 - (1·2번째): 1년 안 -30%%↓ %s %%p | 1년 수익 평균 %s %%p | 앞 절반 %+.0f · 뒤 절반 %+.0f %%p" % (boot(A, B_, "m52", lambda s: (s <= -30) * 100), boot(A, B_, "r52", lambda s: s), *[((A[f(A)].m52 <= -30).mean() - (B_[f(B_)].m52 <= -30).mean()) * 100 for f in (lambda u: u.d < mid, lambda u: u.d >= mid)]))
    print("\n===== 보내주신 종목 (기본 기준으로 세 번째 이상인 것 전부) =====")
    for t in "MU SNDK LITE 000660.KS SOXL RKLB NTSK NVDA AVGO TSLA".split():
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS])
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60])); continue
        n = len(w["c"]); r = rs(w["ac"], 9); L = lumps(r, w["ah"]); Z = [z for z in L if z["k"] >= 3]; print("  [%s] 덩어리 %d번 중 3번째 이상 %d번 · 마지막 덩어리: %s" % (t, len(L), len(Z), "%s~%s %d번째" % (str(w["d"][L[-1]["a"]])[:10], str(w["d"][L[-1]["b"]])[:10], L[-1]["k"]) if L else "없음"))
        for z in Z[-8:]:
            s = min(z["b"] + 4, n - 1); e = w["ao"][s]; m = min(s + 52, n); print("     %s~%s %d번째 · 꼭대기에서 그 뒤 %s 최저 %+.0f%% · 끝난 뒤 최고 %+.0f%% 마지막 %+.0f%%" % (str(w["d"][z["a"]])[:7], str(w["d"][z["b"]])[:7], z["k"], "1년" if s + 52 <= n else "지금까지", (w["al"][z["b"]:m].min() / z["top"] - 1) * 100, (w["ah"][s:m].max() / e - 1) * 100, (w["ac"][m-1] / e - 1) * 100))
if __name__ == "__main__": main()
