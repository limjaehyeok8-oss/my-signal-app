# 40주선보다 몇 % 위부터 폭락이 많았나 + 실제 폭락 전에 초고점이 먼저 떴나 (SNDK·MU·AAOI 포함). 정보 제공용
from bt_hot import *
from bt_rec import fetch
GB = ((-9, 0, "40주선 아래"), (0, .3, "0~30%"), (.3, .6, "+30~60%"), (.6, .7, "+60~70%"), (.7, .8, "+70~80%"), (.8, 1, "+80~100%"), (1, 1.5, "+100~150%"), (1.5, 99, "+150% 이상")); CR = .30; WIN = 65
def rows(S):                                                    # 종목·주마다: 40주선 대비, 초고점 켜짐/첫 주, 앞으로 13주 최저·최고·수익
    W = {t: weekly(x) for t, x in S.items()}; G = hots(W); R = []
    for t, w in W.items():
        n = len(w["c"]); hot = ~np.isnan(G[t]); m = pd.Series(w["c"]).rolling(40).mean().values; c = w["ac"]; fw = lambda a, fn: np.array([fn(a[i+1:i+14]) if i + 13 < n else np.nan for i in range(n)])
        R.append(pd.DataFrame(dict(t=t, i=np.arange(n), d=w["d"], e=w["e"], g=w["c"] / m - 1, on=hot, st=hot & ~np.r_[False, hot[:-1]], mn=(fw(w["al"], np.min) / c - 1) * 100, mx=(fw(w["ah"], np.max) / c - 1) * 100, f13=np.r_[c[13:] / c[:max(n-13, 0)] - 1, np.full(min(13, n), np.nan)][:n] * 100)).iloc[39:])
    return pd.concat(R, ignore_index=True)
def crashes(x):                                                 # 폭락 = 최근 65거래일 고점(고가)에서 저가가 30% 넘게 빠짐. 한 번 세면 그 뒤 65거래일은 새로 안 셈. (고점 날, 처음 -30% 닿은 날, 그 뒤 65일 안 최대 하락)
    f = (x["Adj Close"] / x.Close).values; H, L = x.High.values * f, x.Low.values * f; out = []; j = 1; s0 = 0
    while j < len(H):
        a = max(s0, j - WIN); p = a + int(np.argmax(H[a:j])) if j > a else j
        if j > a and L[j] <= H[p] * (1 - CR): out.append((p, j, (L[p+1:p+WIN+1].min() / H[p] - 1) * 100)); s0 = j; j += WIN; s0 = j; continue
        j += 1
    return out
def ln(q):
    q = q.dropna(subset=["mn"])
    if not len(q): return "0건"
    return "%6d건 | 13주 안 -20%%↓ %3.0f%% · -30%%↓ %3.0f%% · -40%%↓ %3.0f%% | +20%%↑ %3.0f%% · +50%%↑ %3.0f%% | 13주 뒤 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %2.0f%%%s" % (len(q), *[(q.mn <= -k).mean() * 100 for k in (20, 30, 40)], *[(q.mx >= k).mean() * 100 for k in (20, 50)], q.f13.mean(), q.f13.median(), (q.f13 > 0).mean() * 100, warn(len(q)))
def bands(D):
    ev = D[D.st]; mid = ev.d.sort_values().iloc[len(ev) // 2]
    for lab, q in (("전체 기간", D), ("앞 절반(~%s)" % str(mid)[:7], D[D.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], D[D.d >= mid])):
        print("\n[%s] 초고점이 처음 뜬 주" % lab)
        for a, b, nm in GB[1:]: print("  %-12s" % nm, ln(q[q.st & (q.g >= a) & (q.g < b)]))
        z = []
        for a in (0, .3, .6, .7, .8, 1, 1.5): v = q[q.st & (q.g >= a)].dropna(subset=["mn"]); z.append(((v.mn <= -30).mean() if len(v) else -1, "+%d%% 이상" % round(a * 100), v))
        print("[%s] 초고점이 처음 뜬 주 · 기준을 'N%% 이상'으로 잡으면 (-30%%↓ 비율 큰 순서)" % lab)
        for _, nm, v in sorted(z, key=lambda k: -k[0]): print("  %-12s" % nm, ln(v))
        print("[%s] 초고점과 상관없이 그 위치에 있던 모든 주" % lab)
        for a, b, nm in GB: print("  %-12s" % nm, ln(q[(q.g >= a) & (q.g < b)]))
def link(S, D):                                                 # 폭락마다 고점 전 13주(고점이 있는 주의 앞 주까지)에 신호가 켜졌나. 비교: 아무 주나 골랐을 때 직전 13주에 켜져 있던 비율
    T = []; base = {k: [] for k in KS}
    for t, q in D.groupby("t", sort=False):
        e = q.e.values; on, g = q.on.values, q.g.values; M = {k: fn(on, g) for k, fn in KS.items()}
        for k, m in M.items(): base[k] += [m[max(0, i-13):i].any() for i in range(13, len(m))]
        for p, j, dp in crashes(S[t]):
            i = int(np.searchsorted(e, p)); 
            if i < 13 or i >= len(e): continue                  # i = 고점이 있는 주
            r = dict(t=t, pk=S[t].index[p], hit=S[t].index[j], dp=dp, days=j - p, gp=g[i])
            for k, m in M.items(): z = np.where(m[i-13:i])[0]; r[k] = len(z) > 0; r[k + "_w"] = 13 - z[0] if len(z) else np.nan
            T.append(r)
    return pd.DataFrame(T), {k: np.mean(v) * 100 for k, v in base.items()}
KS = {"초고점": lambda on, g: on, "초고점 & +60%↑": lambda on, g: on & (g >= .6), "초고점 & +100%↑": lambda on, g: on & (g >= 1), "+60%↑ (초고점 무관)": lambda on, g: g >= .6, "+100%↑ (초고점 무관)": lambda on, g: g >= 1}
def recall(T, base):
    print("\n[실제 폭락(고점에서 13주 안 -30%%↓) %d번] 고점 전 13주 안에 미리 떠 있었나" % len(T))
    for k in KS: v = T[k]; print("  %-22s 미리 뜬 폭락 %3.0f%% (아무 때나 고르면 %2.0f%%, %.1f배) | 처음 뜨고 고점까지 중앙 %.0f주" % (k, v.mean() * 100, base[k], v.mean() * 100 / max(base[k], .01), T.loc[v, k + "_w"].median() if v.any() else 0))
def case(t, x):
    S = {t: x}; D = rows(S); T, _ = link(S, D); print("\n" + "=" * 10, t, "· %s ~ %s" % (x.index[0].date(), x.index[-1].date()), "=" * 10); print("폭락 %d번 (고점에서 13주 안 -30%%↓)" % len(T))
    for _, r in T.iterrows(): print("  고점 %s → -30%% 닿음 %s (%d거래일) | 13주 최대 %.0f%% | 고점 주 40주선 대비 %+.0f%% | 고점 전 13주 안: 초고점 %s · 초고점&+60%%↑ %s" % (r.pk.date(), r.hit.date(), r.days, r.dp, r.gp * 100, "떴음(%d주 전)" % r["초고점_w"] if r["초고점"] else "안 뜸", "떴음(%d주 전)" % r["초고점 & +60%↑_w"] if r["초고점 & +60%↑"] else "안 뜸"))
    ev = D[D.st]; print("초고점이 뜬 때 %d번" % len(ev))
    for _, r in ev.iterrows(): print("  %s | 40주선 %+.0f%% | %s" % (r.d.date(), r.g * 100, "뒤 13주: 최저 %+.0f%% 최고 %+.0f%% 끝 %+.0f%%" % (r.mn, r.mx, r.f13) if not np.isnan(r.mn) else "아직 13주가 안 지남"))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)"); print("40주선보다 몇 % 위부터 폭락이 많았나 · 실제 폭락 전에 초고점이 먼저 떴나"); D = load()
    print("초고점 = 앱 판정 코드 그대로. 가격은 그 주 종가 대비 13주 안 저가·고가. 폭락을 셀 때 고점은 지나고 나서야 알 수 있음")
    from concurrent.futures import ThreadPoolExecutor
    K = ("미국 대형주", "미국 아무 종목(추첨)"); L = [D["G"][k][1] for k in K]
    with ThreadPoolExecutor(2) as p: Q = list(p.map(rows, L))
    for nm, S, q in (("미국 주식 전체", {**L[0], **L[1]}, pd.concat(Q, ignore_index=True)), (K[0], L[0], Q[0]), (K[1], L[1], Q[1])): print("\n" + "=" * 12, nm, "=" * 12); bands(q); recall(*link(S, q))
    C = CACHE + ".case"; X = pickle.load(open(C, "rb")) if os.path.exists(C) else fetch(["SNDK", "MU", "AAOI"])
    for t in ("SNDK", "MU", "AAOI"):
        if t in X: case(t, X[t])
        else: print("\n%s: 자료를 못 받음" % t)
if __name__ == "__main__": main()
