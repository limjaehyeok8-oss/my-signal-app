# 빨간 띠(40주선 +150%)가 켜진 주에 같은 업종도 같이 오르고 있었나로 나눠 그 뒤 최고점 비교. 나누는 데는 그 주까지의 값만 씀. 구글 호출 없음. 앱 변경 없음
import time
from bt_redpeak import *
from bt_rsi3clue import out, bt
CUT = 10                                                       # 미리 정한 기준: 동료 26주 수익 중앙 - 전체 중앙 >= 10%p 이면 '같이 오름'
wid = lambda ds: [(d.toordinal() - 1) // 7 for d in ds]
def rel(A, t, w, P):                                           # A: 주 번호 x 종목 가격표. w주까지만 봄. (동료 26주 수익 중앙 - 전체 중앙, 동료 수)
    if w - 26 not in A.index or w not in A.index: return np.nan, 0
    g = (A.loc[w] / A.loc[w-26] - 1).drop(t, errors="ignore") * 100; q = g.reindex(P).dropna(); return (q.median() - g.median(), len(q)) if len(q) >= 3 else (np.nan, len(q))
def mates(X, t, w, k=8):                                       # w주까지 52주 동안 전체 움직임을 뺀 주간 수익이 가장 비슷했던 k종목. X = 주간 수익 - 그 주 중앙
    Y = X.loc[w-51:w]; y = Y[t]
    if y.notna().sum() < 40: return []
    Y = Y.drop(columns=t); Y = Y.loc[:, Y.notna().sum() >= 40]; return list(Y.corrwith(y).nlargest(k).index)
def info(T):
    from concurrent.futures import ThreadPoolExecutor
    import yfinance as yf
    def f(t):
        for i in range(3):
            try:
                z = yf.Ticker(t).info; return t, z.get("industry"), z.get("sector")
            except Exception: time.sleep(2 + 3 * i)
        return t, None, None
    with ThreadPoolExecutor(6) as p: return {t: (a, b) for t, a, b in p.map(f, T)}
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; D = load(); S = {}; R = []; U = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    base = list(S)
    for t in "MU SNDK LITE 000660.KS RKLB NTSK".split():
        if t in S: continue
        try: x = yf.download(t, start="2000-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); U[t] = x[(x[COLS[:5]] > 0).all(axis=1)][COLS]
        except Exception as e: print("  %s 받기 실패 %s" % (t, str(e)[:60]))
    W = {t: weekly(x) for t, x in {**S, **U}.items()}; A = pd.DataFrame({t: pd.Series(w["ac"], index=wid(w["d"])) for t, w in W.items()}).sort_index(); A = A.reindex(range(A.index[0], A.index[-1] + 1)).ffill(limit=2)
    B_ = A[base]; X = A.pct_change(fill_method=None); X = X.sub(X[base].median(axis=1), axis=0); I = info(list(W)); ok = sum(1 for t in base if I[t][0]); by = lambda j, v, t: [u for u in base if u != t and v and I[u][j] == v]
    print("종목 %d개 · 업종을 받은 종목 %d개. 기준 값 = 띠가 켜진 다음 주 시가, 그 뒤 1년. '같이 오름' = 동료 26주 수익 중앙이 전체 중앙보다 %d%%p 이상 높음. ⚠ 상장폐지 종목 없음 · 업종은 지금 분류" % (len(base), ok, CUT))
    def both(t, w):
        P = by(0, I[t][0], t); a, n = rel(B_, t, w, P)
        if n < 3: a, n = rel(B_, t, w, by(1, I[t][1], t))
        M = [m for m in mates(X[list(dict.fromkeys(base + [t]))], t, w)] if w in X.index else []; b, m = rel(B_, t, w, M); return a, b, M
    for t in base:
        w = W[t]; n = len(w["c"]); r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; o, h, l, c = w["ao"], w["ah"], w["al"], w["ac"]; ids = wid(w["d"])
        for z in humps(r, h):
            for LV in (100, 150):
                q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= LV / 100]
                if not q or q[0] + 53 > n: continue
                s = q[0] + 1; m = o[s]; H, L = h[s:s+52], l[s:s+52]; a, b, _ = both(t, ids[q[0]]); p, pw, _ = peak(H, L, m, .3)
                R.append(dict(LV=LV, t=t, d=w["d"][q[0]], ind=a, cor=b, y=out(H, L, m), p30=(p / m - 1) * 100, pw=pw, mx=(H.max() / m - 1) * 100, r52=(c[s+51] / m - 1) * 100, dn13=(L[:13].min() / m - 1) * 100))
    R = pd.DataFrame(R); P = lambda v: v.mean() * 100; st = lambda q: (q.y == 1) * 100.; hi = lambda q: (q.p30 >= 30) * 100.; up = lambda q: (q.r52 > 0) * 100.
    def ln(nm, q):
        if len(q) < 5: print("     %-22s %d건 표본 부족" % (nm, len(q))); return
        print("     %-22s %3d건 종목 %3d | 꺾이기 전 최고점 25%%째 %+.0f%% 중앙 %+.0f%% 75%%째 %+.0f%% 90%%째 %+.0f%% · 10%%도 못 감 %.0f%% · 30%%↑ %.0f%% · 100%%↑ %.0f%% · 중앙 %.0f주 | 1년 안 최고점 중앙 %+.0f%% | 시작 %.0f%% 끝 %.0f%% | 13주 안 -20%%↓ %.0f%% | 1년 뒤 오른 비율 %.0f%% 중앙 %+.0f%%" % (nm, len(q), q.t.nunique(), q.p30.quantile(.25), q.p30.median(), q.p30.quantile(.75), q.p30.quantile(.9), P(q.p30 < 10), P(q.p30 >= 30), P(q.p30 >= 100), q.pw.median(), q.mx.median(), P(q.y == 1), P(q.y == -1), P(q.dn13 <= -20), P(q.r52 > 0), q.r52.median()))
    for LV in (150, 100):
        A_ = R[R.LV == LV]; mid = A_.d.median(); print("\n===== 40주선 +%d%% 처음 넘음 · %d건 =====" % (LV, len(A_))); ln("전체", A_)
        for k, nm in (("ind", "야후 업종 동료"), ("cor", "실제로 같이 움직인 8종목")):
            q = A_.dropna(subset=[k]); a, b = q[q[k] >= CUT], q[q[k] < CUT]; print("   ■ %s (자료 부족으로 뺀 것 %d건)" % (nm, len(A_) - len(q))); ln("같이 오름", a); ln("혼자 오름", b)
            if min(len(a), len(b)) >= 10:
                print("     차이: 30%%↑ 더 간 비율 %s | 시작 비율 %s | 1년 뒤 오른 비율 %s" % (bt(a, b, hi), bt(a, b, st), bt(a, b, up)))
                print("     30%%↑ 더 간 비율 차이: 앞 절반 %+.0f · 뒤 절반 %+.0f %%p" % tuple(hi(a[f(a)]).mean() - hi(b[f(b)]).mean() for f in (lambda u: u.d < mid, lambda u: u.d >= mid)))
            c1, c2 = q[k].quantile([1/3, 2/3]); ln("동료 약함 (~%+.0f%%p)" % c1, q[q[k] <= c1]); ln("동료 중간", q[(q[k] > c1) & (q[k] <= c2)]); ln("동료 강함 (%+.0f%%p~)" % c2, q[q[k] > c2])
    print("\n===== 보내주신 종목 =====")
    for t in "MU SNDK LITE 000660.KS RKLB NTSK".split():
        if t not in W: continue
        w = W[t]; r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; ids = wid(w["d"]); L = []; o, h, l = w["ao"], w["ah"], w["al"]; i = 0
        for i in range(1, len(r)):
            if w["d"][i].year >= 2024 and r[i] >= 73 and G[i] >= 1.5 and not (G[i-1] >= 1.5): a, b, M = both(t, ids[i]); m = o[i+1] if i + 1 < len(o) else np.nan; pk = (peak(h[i+1:i+53], l[i+1:i+53], m, .3)[0] / m - 1) * 100 if i + 1 < len(o) else np.nan; L.append("%s 업종 %+.0f%%p · 같이 움직인 종목 %+.0f%%p (%s) → 꺾이기 전 최고 %+.0f%%" % (str(w["d"][i])[:10], a, b, " ".join(M), pk))
        print("  [%s · %s] %s" % (t, I[t][0], "\n      ".join(L) or "2024년부터 없음"))
if __name__ == "__main__": main()
