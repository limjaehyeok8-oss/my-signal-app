# 🔥 주봉 초고점 뒤 -20%까지 걸린 기간과 그 전 상승폭 (하루 단위). 신호는 bt_hot.py 와 같음. 정보 제공용
import bt_hot as B
from bt_hot import *
B.features = lambda S, days, **k: {t: [dict(lg=1)] * len(v) for t, v in days.items()}      # 여기서는 추천 제외 기준을 안 씀
def times(S):                                                   # 종목·주마다: 13주 안에 처음 -20%·-10%·+20% 닿은 날(거래일), 그 전 최고, 26주 안 회복
    D = B.table(S)
    if not len(D): return D
    R = []
    for t, q in D.groupby("t", sort=False):
        x = S[t]; f = (x["Adj Close"] / x.Close).values; H, L, C = x.High.values * f, x.Low.values * f, x["Adj Close"].values; e = weekly(x)["e"]; n = len(e)
        for i in q.i.values:
            if i + 13 >= n: R.append([np.nan] * 8); continue
            p = C[e[i]]; h, l = H[e[i]+1:e[i+13]+1] / p - 1, L[e[i]+1:e[i+13]+1] / p - 1; fi = lambda m: float(np.argmax(m) + 1) if m.any() else np.inf
            d20, d10, u20 = fi(l <= -.2), fi(l <= -.1), fi(h >= .2); pk = pt = rc = np.nan
            if d20 < np.inf:
                a = h[:int(d20)-1]; pk = max(a.max(), 0) * 100 if len(a) else 0.0; pt = float(a.argmax() + 1) if len(a) and a.max() > 0 else 0.0      # 닿은 날의 고가는 앞뒤를 알 수 없어 안 셈
                if i + 26 < n: rc = float((C[e[i]+int(d20)+1:e[i+26]+1] >= p).any())
            R.append([1, d20, d10, u20, pk, pt, rc, (C[e[i+13]] / p - 1) * 100])
    return pd.concat([D[["t", "i", "d", "st", "g"]].reset_index(drop=True), pd.DataFrame(R, columns=["ok", "d20", "d10", "u20", "pk", "pt", "rc", "f13"])], axis=1).dropna(subset=["ok"])
def line(q, w=None):
    w = np.ones(len(q)) if w is None else w; A = lambda m, z=None: np.average(m, weights=w if z is None else z) * 100; k = np.isfinite(q.d20.values); v, wk = q.d20.values[k], w[k]; o = {}
    o["bad"] = A(k); o["cum"] = [np.average(v <= 5 * z, weights=wk) * 100 for z in (1, 2, 4, 8)] if k.any() else [0] * 4; o["med"] = [wq(v, wk, z) / 5 for z in (.25, .5, .75)] if k.any() else [0] * 3
    o["d10"] = A(np.isfinite(q.d10.values)); z = q.d10.values[np.isfinite(q.d10.values)]; o["m10"] = wq(z, w[np.isfinite(q.d10.values)], .5) / 5 if len(z) else 0
    a, b = q.d20.values, q.u20.values; o["ord"] = [A(a < b), A(b < a), A((a == b) & np.isfinite(a)), A(np.isinf(a) & np.isinf(b))]; o["both"] = A(np.isfinite(a) & np.isfinite(b))
    p = q.pk.values[k]; o["pk"] = [wq(p, wk, z) for z in (.25, .5, .75)] if k.any() else [0] * 3; o["pk5"] = [np.average(p < 5, weights=wk) * 100, np.average(p >= 10, weights=wk) * 100, np.average(p >= 20, weights=wk) * 100] if k.any() else [0] * 3
    r = q.rc.values[k]; g = ~np.isnan(r); o["rc"] = np.average(r[g], weights=wk[g]) * 100 if g.any() else 0; o["pt"] = wq(q.pt.values[k], wk, .5) / 5 if k.any() else 0; return o
def show2(ev, D):
    for nm, lo, hi in BK:
        E = ev[(ev.g >= lo) & (ev.g < hi)]; m = int(np.isfinite(E.d20).sum()); print("\n  ■ %s · %d건, 그중 13주 안 -20%%↓ %d건%s" % (nm, len(E), m, warn(m)))
        if len(E) < 5 or not m: continue
        c = E.t.value_counts(); b = D[D.t.isin(c.index)]; w = (b.t.map(c) / b.t.map(b.t.value_counts())).values.astype(float)
        for lab, o in (("신호", line(E)), ("기준", line(b, w))):
            print("    [%s] -20%%↓ %2.0f%% | 걸린 기간 중앙 %.1f주 (빠른 25%% %.1f주, 느린 25%% %.1f주) | 빠진 것 중 1주 안 %.0f%% · 2주 안 %.0f%% · 4주 안 %.0f%% · 8주 안 %.0f%% | -10%%↓ %.0f%%, 중앙 %.1f주" % (lab, o["bad"], o["med"][1], o["med"][0], o["med"][2], *o["cum"], o["d10"], o["m10"]))
            print("         빠지기 전 최고 상승 중앙 %+.1f%% (하위25%% %+.1f, 상위25%% %+.1f), 꼭대기는 신호 뒤 %.1f주 | 5%%도 못 오르고 빠짐 %.0f%% · 10%%↑ 오른 뒤 빠짐 %.0f%% · 20%%↑ 오른 뒤 빠짐 %.0f%%" % (o["pk"][1], o["pk"][0], o["pk"][2], o["pt"], *o["pk5"]))
            print("         먼저 닿은 쪽: -20%% %.0f%% · +20%% %.0f%% · 같은 날 %.0f%% · 둘 다 안 닿음 %.0f%% (둘 다 겪음 %.0f%%) | -20%% 뒤 26주 안에 신호 때 가격 회복 %.0f%%" % (*o["ord"], o["both"], o["rc"]))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)"); print("🔥 주봉 초고점 뒤 -20%까지 걸린 기간과 그 전 상승폭"); D = load()
    print("신호 = bt_hot.py 와 같음(앱 판정 코드 그대로, 처음 켜진 주). 가격은 신호 주 마지막 종가 대비, 하루 저가·고가로 잼. 13주 안만 봄, 1주 = 5거래일"); print("기준 = 같은 종목의 모든 주 (종목마다 신호 수만큼 무게). 걸린 기간은 13주 안에 -20% 닿은 것만으로 잰 값이라 13주를 넘을 수 없음")
    from concurrent.futures import ThreadPoolExecutor
    K = ("미국 대형주", "미국 아무 종목(추첨)")
    with ThreadPoolExecutor(2) as p: T = dict(zip(K, p.map(times, [D["G"][k][1] for k in K])))
    T["미국 주식 전체"] = pd.concat(list(T.values()), ignore_index=True)
    for k, q in T.items():
        ev = q[q.st]; mid = ev.d.sort_values().iloc[len(ev) // 2]; print("\n" + "=" * 12, k, "· 신호 %d건" % len(ev), "=" * 12); print("\n[전체 기간]"); show2(ev, q)
        for lab, f in (("앞 절반(~%s)" % str(mid)[:7], lambda z: z[z.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], lambda z: z[z.d >= mid])): print("\n[%s]" % lab); show2(f(ev), f(q))
if __name__ == "__main__": main()
