# 볼린저 중단선 아래에서 조여지며 7일선을 못 넘는 패턴 → 뒤에 크게 빠지나. 정보 제공용
from bt_c_lib import *
sys.stdout.reconfigure(encoding="utf-8"); print("볼린저 중단선 아래 조임 패턴 (회피·매도 신호로 쓸모가 있나)"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (지금 살아 있는 종목만 있어서 크게 망한 사례가 빠져 있음 → 폭락 비율은 실제보다 낮게 나올 수 있음)")
print("수익률 = 신호 다음 날 시가 → 15·30·60거래일 뒤 종가, 배당 포함, 비용 안 뺌(이미 들고 있는 사람 기준). 폭락 = 30거래일 안에 장중 -10%에 닿음. 신호 = 조건이 처음 다 맞은 날, 10거래일 안에 다시 맞으면 같은 신호로 봄")
print("기준 = 같은 종목·같은 기간의 모든 날(종목별 신호 수만큼 무게). 배수 = 신호 폭락 비율 ÷ 기준 폭락 비율, 괄호는 95% 범위(같은 달은 한 덩어리) → 1이 걸치면 우연일 수 있음")
D = load(); BASE = (4, .8, .2, .5); LOOSE = (3, .7, .3, .7)
VAR = [("교차 3번", (3, .8, .2, .5)), ("교차 6번", (6, .8, .2, .5)), ("체류 70%", (4, .7, .2, .5)), ("체류 90%", (4, .9, .2, .5)), ("조임 하위10%", (4, .8, .1, .5)), ("조임 하위30%", (4, .8, .3, .5)), ("흔들림 40%", (4, .8, .2, .4)), ("흔들림 70%", (4, .8, .2, .7)), ("흔들림 조건 없이", (4, .8, .2, 99))]
STEP = ["교차", "체류", "조임", "작은 흔들림", "고점 낮아짐", "7일선"]
def prep(x):
    f = (x["Adj Close"] / x.Close).values; o, h, l, c = x.Open.values * f, x.High.values * f, x.Low.values * f, x["Adj Close"].values; n = len(c); s = pd.Series(c); r = lambda v, w: pd.Series(v).rolling(w)
    ma = s.rolling(20).mean(); sd = s.rolling(20).std(ddof=0); ab = (c > ma).values; cr = np.r_[0, (ab[1:] != ab[:-1])].astype(float); cr[:20] = 0; dev = (c / ma - 1).values; rg = (h - l) / c
    sm = np.full(n, np.nan); sm[6] = c[:7].mean()
    for i in range(7, n): sm[i] = (sm[i-1] * 6 + c[i]) / 7
    m7 = s.rolling(7).mean().values; g = lambda v: r(v.astype(float), 5).min().values == 1; hh, ll = r(h, 5).max(), r(l, 5).min()
    P = dict(x60=r(cr, 60).sum().values, dn=r((dev < 0).astype(float), 15).mean().values, up=r((dev > 0).astype(float), 15).mean().values, mx=r(dev, 15).max().values, mn=r(dev, 15).min().values, bw=(4 * sd / ma).rolling(120).rank(pct=True).values, rg=(r(rg, 10).mean() / r(rg, 60).mean()).values, lh=(hh < hh.shift(5)).values, hl=(ll > ll.shift(5)).values, b1=g(c < m7), b2=g(c < sm), a1=g(c > m7), a2=g(c > sm), c=c, l=l, h=h, n=n, idx=x.index, hi60=r(h, 60).max().values)
    e = np.r_[o[1:], np.nan]; P["e"] = e; P["r"] = {H: (np.r_[c[H:], np.full(H, np.nan)] / e - 1) * 100 for H in HS}
    lo = pd.Series(l[::-1]).rolling(30).min().values[::-1]; lo = np.r_[lo[1:], np.nan]; P["cr"] = np.where(np.isnan(P["r"][30]), np.nan, (lo / e - 1 <= -.10).astype(float))
    ok = np.arange(n) >= 252; P["ok"] = ok; return P
def conds(P, v, ma, mirror):
    k, st, sq, wb = v
    with np.errstate(invalid="ignore"):
        a = [P["x60"] >= k, (P["up"] >= st - 1e-9) & (P["mn"] >= -.01) if mirror else (P["dn"] >= st - 1e-9) & (P["mx"] <= .01), P["bw"] <= sq, P["rg"] <= wb, P["hl"] if mirror else P["lh"], P[("a" if mirror else "b") + str(ma)]]
    return a
def first(m, ok):                                                # 처음 맞은 날만, 10거래일 안에 다시 맞으면 같은 신호
    out, last = [], -99
    for i in np.flatnonzero(m & ok):
        if i - last > 10: out.append(i)
        last = i
    return out
def ev(PP, v, ma, mirror=False, drop=None):
    R = {}
    for t, P in PP.items():
        a = conds(P, v, ma, mirror); m = np.ones(P["n"], bool)
        for j, x in enumerate(a): m &= ~x if j == drop else x
        R[t] = first(m, P["ok"])
    return R
def stat(PP, E, H, lo=None, hi=None, keep=None):                 # keep: 기준으로 쓸 날(앱 제외 규칙용)
    r, cr, mo, v, w, bc = [], [], [], [], [], []
    for t, ix in E.items():
        P = PP[t]; a, k = P["r"][H], P["cr"]; use = P["ok"] & ~np.isnan(a) & ~np.isnan(k)
        if lo is not None: use &= P["idx"] >= lo
        if hi is not None: use &= P["idx"] < hi
        g = [i for i in ix if use[i]]; b = use & keep[t] if keep is not None else use
        if not g or not b.any(): continue
        r += [a[i] for i in g]; pb = k[b].mean(); cr += [(k[i], pb) for i in g]; mo += [(P["idx"][i].year, P["idx"][i].month) for i in g]; v.append(a[b]); w.append(np.full(b.sum(), len(g) / b.sum())); bc.append(len(g) * pb)
    if not r: return None
    r = np.array(r); cr = np.array(cr); v, w = np.concatenate(v), np.concatenate(w); k = w / w.sum(); o = np.argsort(v); q = np.cumsum(k[o])
    keys = sorted(set(mo)); pos = {x: i for i, x in enumerate(keys)}; M = np.zeros((len(keys), 2))
    for x, y in zip(mo, cr): M[pos[x]] += y
    rng = np.random.default_rng(5); B = np.array([M[rng.integers(0, len(M), len(M))].sum(0) for _ in range(1000)]); B = B[B[:, 1] > 0]; ci = np.percentile(B[:, 0] / B[:, 1], [2.5, 97.5]) if len(B) else (np.nan, np.nan)
    return dict(n=len(r), m=len(keys), s=(r.mean(), np.median(r), (r > 0).mean() * 100, (r <= -10).mean() * 100, r.min()), b=(v @ k, v[o][min(np.searchsorted(q, .5), len(v) - 1)], (v > 0) @ k * 100, (v <= -10) @ k * 100, v.min()), c=cr[:, 0].mean() * 100, bc=cr[:, 1].mean() * 100, x=cr[:, 0].mean() / cr[:, 1].mean() if cr[:, 1].mean() > 0 else np.nan, ci=ci)
FM = "평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% -10%%↓ %4.1f%% 최악 %+4.0f%%"
def line(nm, z, H, base=True):
    if z is None: print("  %-22s %2d일  0건" % (nm, H)); return
    print("  %-22s %2d일 %5d건(%3d달) %s%s%s" % (nm, H, z["n"], z["m"], FM % z["s"], " | 기준 " + FM % z["b"] if base else " | 기준보다 평균 %+.1f%%p 오름 %+.0f%%p" % (z["s"][0] - z["b"][0], z["s"][2] - z["b"][2]), warn(z["n"])))
def crash(nm, z):
    if z is None: print("  %-22s 0건" % nm); return
    print("  %-22s %5d건 | 폭락 %4.1f%% · 기준 %4.1f%% · %.2f배 (%.2f~%.2f) | 30일 뒤 평균: 계속 보유 %+.2f%%, 신호에 팔면 0%%(비용 %.2f%%) → 판 쪽이 %+.2f%%p | 기준 보유 %+.2f%%%s" % (nm, z["n"], z["c"], z["bc"], z["x"], *z["ci"], z["s"][0], FEE, -z["s"][0] - FEE, z["b"][0], warn(z["n"])))
END = []
for un in ("미국 대형주", "미국 아무 종목(추첨)", "한국 ETF", "한국 채권·금리 ETF", "미국 채권·금리 ETF"):
    m, S = D["G"][un]; PP = {t: prep(x) for t, x in S.items()}; print("\n" + "=" * 10, un, "· 종목 %d개 · 종목×날 %d" % (len(S), sum(int(P["ok"].sum()) for P in PP.values())), "=" * 10)
    print("\n[깔때기] 조건을 하나씩 더할 때 남는 신호 수 (괄호 = 남는 날 수)")
    for nm, v in (("기본값", BASE), ("느슨하게", LOOSE)):
        for ma, mn in ((1, "SMA7"), (2, "7SMMA")):
            o = []
            for k in range(1, 7):
                e = d = 0
                for P in PP.values(): x = np.logical_and.reduce(conds(P, v, ma, False)[:k]); e += len(first(x, P["ok"])); d += int((x & P["ok"]).sum())
                o.append("+%s %d(%d)" % (STEP[k-1], e, d))
            print("  %s·%s: %s%s" % (nm, mn, " → ".join(o), "  ⚠ 조건이 너무 엄격해서 사건이 거의 없음" if e < 30 else ""))
    G = [("신호·기본·SMA7", ev(PP, BASE, 1)), ("신호·기본·7SMMA", ev(PP, BASE, 2)), ("신호·느슨·SMA7", ev(PP, LOOSE, 1)), ("신호·느슨·7SMMA", ev(PP, LOOSE, 2)), ("대칭·기본·SMA7", ev(PP, BASE, 1, True)), ("대칭·기본·7SMMA", ev(PP, BASE, 2, True)), ("대칭·느슨·SMA7", ev(PP, LOOSE, 1, True)), ("대칭·느슨·7SMMA", ev(PP, LOOSE, 2, True))]
    print("\n[성적] 느슨 = 교차 3번·체류 70%·조임 하위 30%·흔들림 70%")
    for nm, E in G:
        for H in HS: line(nm, stat(PP, E, H), H)
    print("\n[폭락 배수와 이득]"); Z = {}
    for nm, E in G: Z[nm] = stat(PP, E, 30); crash(nm, Z[nm])
    print("\n[변형] 하나만 바꿈 (SMA7)")
    for nm, v in VAR: crash(nm, stat(PP, ev(PP, v, 1), 30))
    print("\n[부분 사례] 하나만 안 맞고 나머지 다섯은 맞은 날 (SMA7)")
    for vn, v in (("기본", BASE), ("느슨", LOOSE)):
        for j in range(6):
            E = ev(PP, v, 1, drop=j); nm = "%s·%s만 안 맞음" % (vn, STEP[j]); crash(nm, stat(PP, E, 30))
            for H in (15, 60): line("", stat(PP, E, H), H, False)
    print("\n[하락이 시작되는 때] 폭락한 신호만. 시작 = -10%에 닿기 전 종가가 가장 높았던 날 (0일 = 신호 다음 날부터 바로 내려감)")
    for nm, E in G[:4]:
        st, hit, pre, tot = [], [], [], 0
        for t, ix in E.items():
            P = PP[t]
            for i in ix:
                if np.isnan(P["cr"][i]): continue
                tot += 1; pre.append((P["c"][i] / P["hi60"][i] - 1) * 100)
                if P["cr"][i] == 1: k = int(np.argmax(P["l"][i+1:i+31] / P["e"][i] - 1 <= -.10)); hit.append(k + 1); st.append(int(np.argmax(P["c"][i:i+k+1])))
        if not tot: print("  %-18s 0건" % nm); continue
        s, h = np.array(st), np.array(hit); f = lambda a, b: ((s >= a) & (s <= b)).mean() * 100 if len(s) else 0; q = lambda a, b: ((h >= a) & (h <= b)).mean() * 100 if len(h) else 0
        print("  %-18s 폭락 %d/%d건 | 시작: 0일 %2.0f%% · 1~5일 %2.0f%% · 6~10일 %2.0f%% · 11일↑ %2.0f%% | -10%% 닿은 날: 1~5일 %2.0f%% · 6~10일 %2.0f%% · 11~20일 %2.0f%% · 21~30일 %2.0f%%, 중앙 %s일 | 신호 때 이미 60일 고점에서 중앙 %.1f%% 빠져 있음%s" % (nm, len(s), tot, f(0, 0), f(1, 5), f(6, 10), f(11, 30), q(1, 5), q(6, 10), q(11, 20), q(21, 30), "%.0f" % np.median(h) if len(h) else "-", np.median(pre), warn(len(s))))
    print("\n[앞 절반/뒤 절반]"); hv = {}
    for nm, E in G:
        ds = sorted(PP[t]["idx"][i] for t, ix in E.items() for i in ix)
        if not ds: print("  %s 0건" % nm); continue
        mid = ds[len(ds) // 2]
        for pn, a, b in (("앞(~%s)" % str(mid)[:7], None, mid), ("뒤(%s~)" % str(mid)[:7], mid, None)):
            z = stat(PP, E, 30, a, b); hv[(nm, pn[0])] = z; crash("%s %s" % (nm, pn), z)
            for H in HS: line("", stat(PP, E, H, a, b), H, False)
    print("\n[앱 추천 기준으로 거른 뒤] 월봉 음봉·1년 박스폭 50% 미만·장기 하락·횡보 제외 / 장기 하락·횡보만 제외 (기준도 같은 규칙으로 거른 날, 5일 간격으로 봄)")
    smp = {t: sorted(set(range(252, P["n"] - 60, 5)) | {int(i) for _, E in G for i in E[t]}) for t, P in PP.items()}; F = features(S, smp, lg=1)
    for key, kn in (("lg", "추천 제외 전부"), ("lt", "하락·횡보만")):
        good = {t: {i for i, q in zip(smp[t], F.get(t, [])) if q.get(key) == 1} for t in PP}; keep = {}
        for t, P in PP.items(): k = np.zeros(P["n"], bool); k[[i for i in good[t] if (i - 252) % 5 == 0]] = True; keep[t] = k
        for nm, E in G:
            X = {t: [i for i in ix if i in good[t]] for t, ix in E.items()}; crash("%s·%s" % (kn, nm), stat(PP, X, 30, keep=keep))
            for H in (15, 60): line("", stat(PP, X, H, keep=keep), H, False)
    pick = "기본" if Z["신호·기본·SMA7"] and Z["신호·기본·SMA7"]["n"] >= 30 else "느슨"; a, b = Z["신호·%s·SMA7" % pick], Z["대칭·%s·SMA7" % pick]
    if a is None or a["n"] < 30: END.append("%s: 표본 부족이라 판단 못 함 (느슨하게 해도 %d건)" % (un, a["n"] if a else 0)); continue
    h1, h2 = hv.get(("신호·%s·SMA7" % pick, "앞")), hv.get(("신호·%s·SMA7" % pick, "뒤"))
    END.append("%s (%s 조건, %d건): 폭락 %.1f%% vs 기준 %.1f%% = %.2f배 (%.2f~%.2f) → %s | 앞 %s배, 뒤 %s배 | 대칭 사례 %s" % (un, pick, a["n"], a["c"], a["bc"], a["x"], *a["ci"], "기준보다 뚜렷하게 많이 빠짐" if a["ci"][0] > 1 else "오히려 덜 빠짐" if a["ci"][1] < 1 else "기준과 다르다고 할 수 없음", "%.2f" % h1["x"] if h1 else "-", "%.2f" % h2["x"] if h2 else "-", "%.2f배 (%.2f~%.2f)%s" % (b["x"], *b["ci"], warn(b["n"])) if b else "0건"))
print("\n[결론] 이 패턴 뒤에 기준보다 크게 하락하는가? 몇 배? 대칭 사례와 다른가?"); print("\n".join("  " + x for x in END))
