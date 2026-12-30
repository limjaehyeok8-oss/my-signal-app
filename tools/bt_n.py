# N자(바닥 → 20일선 위로 첫 상승 → 눌림 → 다시 오름) 자리만 사면? 실패한 N자까지 전부 셈. 앱 변경 없음, 구글 호출 없음. 정보 제공용
from bt_c_lib import *
from bt_pick import z4, g40, ci
from bt_pick2 import etfs
from bt_rec import fetch, universe
from bt_pick_bot import mats, bslots, perf
LEG = .07; HMAX = 63
def nfind(h, l, c, m):                                          # 하루씩 앞으로 가며 그날까지의 봉만 봄. 반환: 패턴마다 dict(L, P, a=눌림 반등 산 날, b=앞 고점 돌파한 날, pa/pb=그때까지의 눌림 저점, end)
    n = len(c); lo20 = pd.Series(l).rolling(20).min().values; out = []; st = 0; q = None
    for i in range(20, n):
        if st and l[i] < L: st = 0; q and q.update(end="바닥 깨짐"); q = None
        if st == 0:
            if l[i] <= lo20[i] and c[i] < m[i]: st, L, p0, P, pp, up, PL = 1, l[i], i, h[i], i, False, 9e99
            continue
        if st == 1:
            if i - p0 > 30: st = 0; continue
            up = up or c[i] > m[i]
            if h[i] >= P: P, pp, PL = h[i], i, 9e99; continue
            PL = min(PL, l[i])
            if not (up and P / L - 1 >= LEG and pp - p0 >= 3 and P - PL >= .3 * (P - L)): continue
            st = 2; q = dict(p0=p0, pp=pp, s=i, L=L, P=P, a=-1, b=-1, pa=0, pb=0, end="진행 중"); out.append(q)
        PL = min(PL, l[i])
        if q["a"] < 0 and i - pp >= 2 and c[i] > h[i-1] and c[i] > m[i]: q.update(a=i, pa=PL)
        if c[i] > P: q.update(b=i, pb=PL, end="돌파"); st = 0; q = None
        elif i - pp > 25: q.update(end="흐지부지"); st = 0; q = None
    return out
def build(S, REG):
    T, B, PT, A = [], [], [], {}
    for t, x in S.items():
        o, h, l, c, a, v = [x[k].values.astype(float) for k in COLS]; f = a / c; n = len(c); ix = x.index; m = pd.Series(c).rolling(20).mean().values
        ao, ah, al = o * f, h * f, l * f; od = np.array([d.toordinal() for d in ix]); z = z4(c, REG.reindex(ix, method="ffill").values.astype(float)); g = g40(c, od); be, se = flags(o, h, l, c); av = pd.Series(v).rolling(20).mean().values
        def ev(i, k, stop, leg=np.nan):
            if i < 252 or i + 1 >= n: return
            e = ao[i+1]; r = dict(t=t, k=k, i=i, d=ix[i], mo=ix[i].to_period("M"), z=z[i], g=g[i], leg=leg, gap=o[i] / c[i-1] - 1, vol=v[i] / av[i-1] if av[i-1] > 0 else np.nan, f21=np.nan, f63=np.nan, mn=np.nan, mx=np.nan, win=np.nan, x1=np.nan, h1=np.nan, x2=np.nan, h2=np.nan, hs=np.nan)
            if i + 21 < n: r["f21"] = (a[i+21] / e - 1) * 100 - FEE
            if i + 40 < n: r["hs"] = a[i+40] / a[i-23] - 1
            if i + HMAX < n:
                L_, H_ = al[i+1:i+HMAX+1], ah[i+1:i+HMAX+1]; r["f63"] = (a[i+HMAX] / e - 1) * 100 - FEE; r["mn"] = (L_.min() / e - 1) * 100; r["mx"] = (H_.max() / e - 1) * 100
                if stop: s = np.where(L_ < stop * f[i])[0]; w = np.where(H_ >= e * 1.2)[0]; s = s[0] if len(s) else 999; w = w[0] if len(w) else 999; r["win"] = 1 if w < s else -1 if s < 999 else 0      # 같은 날이면 실패로 침
            for nm, hh, cond in (("x1", "h1", (lambda j: a[j] < m[j] * f[j] or (stop and a[j] < stop * f[i])) if stop else (lambda j: a[j] < m[j] * f[j])), ("x2", "h2", lambda j: se[j])):   # 매도 1: 20일선 또는 눌림 저점 아래 종가, 매도 2: 앱 일봉 매도 신호. 다음 날 시가에 팖
                j = i + 1
                while j < n - 1 and not cond(j): j += 1
                if j < n - 1: r[nm] = (ao[j+1] / e - 1) * 100 - FEE; r[hh] = j - i
            return r
        N = nfind(h, l, c, m); sa = np.zeros(n, bool); sb = sa.copy()
        for q in N:
            if q["s"] < 252: continue
            PT.append(dict(t=t, d=ix[q["s"]], a=q["a"] >= 0, end=q["end"], z=z[q["s"]]))
            if q["a"] >= 0: T.append(ev(q["a"], "A", q["pa"], q["P"] / q["L"] - 1)); sa[q["a"]] = True
            if q["b"] >= 0: T.append(ev(q["b"], "B", q["pb"], q["P"] / q["L"] - 1)); sb[q["b"]] = True
        last = -99
        for i in np.where(be)[0]: T.append(ev(i, "S", 0))
        for i in range(252, n - 1, 5): B.append(ev(i, "R", 0))
        sa[:252] = sb[:252] = be[:252] = False; m1 = np.nan_to_num(np.r_[np.full(21, np.nan), a[21:] / a[:-21] - 1], nan=-9)
        A[t] = dict(ix=ix, ao=ao, ac=a, se=se, z=z, g=np.nan_to_num(g, nan=999), q=np.zeros(n), m1=m1, A=sa, B=sb, S=be)
    mk = lambda R: pd.DataFrame([r for r in R if r]); return mk(T), mk(B), pd.DataFrame(PT), A
def line(nm, v, B, k="f63"):
    v = v.dropna(subset=["f63"])
    if not len(v): print("    %-30s 0건" % nm); return
    df = lambda k: ci((v.groupby("mo")[k].mean() - B.dropna(subset=[k]).groupby("mo")[k].mean()).dropna().pipe(lambda s: s.set_axis(s.index.to_timestamp())))
    w = " | 눌림 저점 안 깨고 +20%% 먼저 %2.0f%%, 저점 먼저 깨짐 %2.0f%%" % ((v.win == 1).mean() * 100, (v.win == -1).mean() * 100) if v.win.notna().any() else ""
    print("    %-30s %6d건 | 1달 평균 %+5.1f%% | 3달 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %2.0f%% | 3달 안 +20%%↑ 닿음 %2.0f%% -20%%↓ 닿음 %2.0f%%%s | 같은 달 아무 날보다 1달 %s, 3달 %s%s" % (nm, len(v), v.f21.mean(), v.f63.mean(), v.f63.median(), (v.f63 > 0).mean() * 100, (v.mx >= 20).mean() * 100, (v.mn <= -20).mean() * 100, w, df("f21"), df("f63"), warn(len(v))))
def trades(nm, v):
    for k, hh, xn in (("x1", "h1", "20일선·눌림 저점 이탈에 팖"), ("x2", "h2", "앱 매도 신호에 팖")):
        r = v[k].dropna()
        if len(r): p, m = r[r > 0], r[r <= 0]; print("    %-20s %-16s %6d번 | 승률 %2.0f%% | 평균 %+5.2f%% 중앙 %+5.2f%% | 벌 때 %+5.1f%% 잃을 때 %+5.1f%% | +20%%↑ %4.1f%% -10%%↓ %4.1f%% | %3.0f일 보유%s" % (nm, xn, len(r), (r > 0).mean() * 100, r.mean(), r.median(), p.mean(), m.mean(), (r >= 20).mean() * 100, (r <= -10).mean() * 100, v.loc[r.index, hh].mean(), warn(len(r))))
def report(nm, D, REG):
    T, B, PT, A = D; print("\n" + "=" * 12, nm, "· 종목 %d개 · N자 후보 %d건" % (len(A), len(PT)), "=" * 12); k = {x: T[T.k == x] for x in "ABS"}; n = len(PT); W = PT[PT.end != "진행 중"]
    print("  [N자는 얼마나 완성되나] '첫 상승 뒤 눌림'까지 온 %d건 (진행 중 뺌)" % len(W))
    for lab, w in (("전체", W), ("눌림 뒤 다시 오르기 시작한 것(산 자리 A)", W[W.a]), ("  매수 점수 4/4", W[W.z == 4]), ("  매수 점수 2 이하", W[W.z.between(0, 2)])):
        if len(w): print("    %-34s %6d건 | 앞 고점 돌파 %2.0f%% · 바닥까지 깨짐 %2.0f%% · 흐지부지 %2.0f%%%s" % (lab, len(w), *[(w.end == e).mean() * 100 for e in ("돌파", "바닥 깨짐", "흐지부지")], warn(len(w))))
    mid = T[T.k == "A"].d.sort_values().iloc[len(k["A"]) // 2]; s = str(mid)[:7]
    for lab, f in (("전체 기간", lambda x: x), ("앞 절반(~%s)" % s, lambda x: x[x.d < mid]), ("뒤 절반(%s~)" % s, lambda x: x[x.d >= mid])):
        b = f(B); print("\n  [%s] 다음 날 시가에 사서 그냥 들고 있기" % lab); line("아무 날", b, B); line("아무 날, 매수 4/4", b[b.z == 4], B); line("앱 일봉 매수 신호", f(k["S"]), B)
        for z, zn in (("A", "N자 A 눌림 뒤 반등"), ("B", "N자 B 앞 고점 돌파")):
            v = f(k[z]); line(zn, v, B)
            for cn, m in (("+ 매수 4/4", v.z == 4), ("+ 매수 2점 이하", v.z.between(0, 2)), ("+ 첫 상승 15%↑", v.leg >= .15), ("+ 그날 3%↑ 갭 상승", v.gap >= .03), ("+ 거래량 1.5배↑", v.vol >= 1.5)): line("  " + cn, v[m], B)
        print("  [%s] 신호로 팔 때" % lab)
        for z, zn in (("A", "N자 A"), ("B", "N자 B"), ("S", "앱 매수 신호")): v = f(k[z]); trades(zn, v); trades(zn + " + 4/4", v[v.z == 4])
    print("\n  [화면 착시] 산 날을 끼고 3달 동안 25%↑ 오른 종목(지금 화면 같은 목록)만 골라 보면"); hs = lambda v: v[v.hs >= .25]
    for z, zn in (("A", "N자 A"), ("B", "N자 B")): v = k[z]; line(zn + " 전부", v, B); line(zn + " 중 이미 오른 종목만", hs(v), B); print("      → 이미 오른 종목은 전체 N자의 %.0f%%" % ((v.dropna(subset=["hs"]).hs >= .25).mean() * 100))
    line("아무 날 중 이미 오른 종목만", hs(B), B)
    st = min(p["ix"][252] for p in A.values() if len(p["ix"]) > 252); cal = REG.index[REG.index >= st]; M = mats(A, cal); c = int(np.searchsorted(cal, mid)); print("\n  [5칸 계좌] 앱 매도 신호에 팔고, 자리가 모자라면 1달 상승률 높은 순. 전체 | 앞 절반 | 뒤 절반")
    for z, zn in (("S", "앱 매수 신호"), ("A", "N자 A"), ("B", "N자 B")):
        for f, fn in ((lambda p: p["z"] >= 0, ""), (lambda p: p["z"] == 4, " + 4/4")):
            E, U = bslots({t: dict(p, be=p[z]) for t, p in A.items()}, M, f, "m"); print("    %-20s %s | %s | %s | 투자 비중 %.0f%%" % (zn + fn, perf(E, cal), perf(E[:c], cal[:c]), perf(E[c:], cal[c:]), U.mean() * 100))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("N자 자리만 사면? (실패한 N자까지 전부 셈)"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (지금 살아 있는 종목만). '같은 달 아무 날보다'를 볼 것. 괄호 = 95%% 범위, 0이 걸치면 우연일 수 있음. 비용 %.2f%%, 배당 포함" % FEE)
    print("N자 = ① 20일 최저가(20일선 아래) ② 거기서 30일 안에 7%↑ 오르며 20일선 위로 ③ 오른 폭의 30%↑를 되돌림, 바닥은 안 깨짐 ④ A: 전날 고가 위 + 20일선 위로 마감(눌림 뒤 반등) / B: 앞 고점 위로 마감(돌파). 고점 뒤 25일 안. 매일 그날까지의 봉만 보고 판정"); D0 = load(); REG = D0["REG"]["US"]
    a, b = D0["G"]["미국 대형주"][1], D0["G"]["미국 아무 종목(추첨)"][1]; C = CACHE + ".app"
    if os.path.exists(C): U = pickle.load(open(C, "rb"))
    else: U = fetch([t for t in universe() if t not in a and t not in b]); pickle.dump(U, open(C, "wb"))
    X = etfs(); al = {t: x for t, x in {**a, **b, **U}.items() if t not in X}; T, B, PT, A = build(al, REG); app = set(universe())
    sec = set(re.findall(r'"([A-Z0-9.\-]+)"', re.search(r'"🔒 보안":\s*\[([^\]]*)\]', open(os.path.join(HERE, "..", "gs", "Picks.gs"), encoding="utf8").read()).group(1)))
    for nm, ks in (("미국 대형주", set(a)), ("미국 아무 종목(추첨)", set(b)), ("앱 추천 후보 목록", app), ("🔒 보안 종목만 (화면 그 목록)", sec)):
        A_ = {t: p for t, p in A.items() if t in ks}
        if len(A_) > 4: report(nm, (T[T.t.isin(ks)], B[B.t.isin(ks)], PT[PT.t.isin(ks)], A_), REG)
if __name__ == "__main__": main()
