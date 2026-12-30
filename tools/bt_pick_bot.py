# 봇이 초록 테두리 종목만 샀다면? bt_pick.py 가 불러 씀. 정보 제공용
from bt_c_lib import *
N_SLOT = 5
BR = (("지금처럼 (점수 안 봄)", lambda p: p["q"] >= 0), ("매수 4/4만", lambda p: p["z"] == 4), ("매수 4/4 + 40주선", lambda p: (p["z"] == 4) & (p["g"] < 60)),
      ("실적 70↑만", lambda p: p["q"] >= 70), ("★ 초록만", lambda p: (p["q"] >= 70) & (p["z"] == 4) & (p["g"] < 60)))
def wk_ha(x):                                                   # 주봉 하이킨아시 전환이 확정된 주의 마지막 거래일 (주봉봇)
    a = [x[k].values.astype(float) for k in COLS[:4]]; wk = np.array([(d.toordinal() - 1) // 7 for d in x.index])
    s = np.r_[0, np.where(np.diff(wk))[0] + 1]; e = np.r_[s[1:], len(x)] - 1
    o, h, l, c = a[0][s], np.maximum.reduceat(a[1], s), np.minimum.reduceat(a[2], s), a[3][e]
    hc = (o + h + l + c) / 4; ho = np.empty(len(c)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i-1] + hc[i-1]) / 2
    g = hc > ho; pg = np.r_[g[0], g[:-1]]; b = np.zeros(len(x), bool); z = b.copy()
    b[e[:-1][(g & ~pg)[:-1]]] = True; z[e[:-1][(~g & pg)[:-1]]] = True
    return b, z
def bprep(S, REG, Q, kind, z4, g40):
    P = {}
    for t, x in S.items():
        if t not in Q: continue
        o, h, l, c, a = [x[k].values.astype(float) for k in COLS[:5]]; f = a / c; od = np.array([d.toordinal() for d in x.index])
        be, se = flags(o, h, l, c) if kind == "d" else wk_ha(x)
        fd, qv = Q[t]; k = np.searchsorted(fd, od) - 1; k0 = np.maximum(k, 0)          # 제출 다음 날부터
        q = np.where((k >= 0) & (od - fd[k0] <= 150), qv[k0], np.nan); z = z4(c, REG.reindex(x.index, method="ffill").values.astype(float)); g = g40(c, od)
        ok = be & ~np.isnan(q) & (z >= 0) & ~np.isnan(g); ok[:252] = False
        m1 = np.nan_to_num(np.r_[np.full(21, np.nan), a[21:] / a[:-21] - 1], nan=-9)
        P[t] = dict(ix=x.index, ao=o * f, ac=a, be=ok, se=se, q=np.nan_to_num(q, nan=-1), z=z, g=np.nan_to_num(g, nan=999), m1=m1)
    return P
def btrades(P, f):                                              # 신호 다음 날 시가에 사서, 매도 신호 다음 날 시가에 팖
    out = []
    for t, p in P.items():
        b = p["be"] & f(p); se = np.where(p["se"])[0]; n = len(b); last = -1
        for i in np.where(b)[0]:
            if i <= last or i + 1 >= n: continue
            j = se[np.searchsorted(se, i + 1):][:1]
            if not len(j) or j[0] + 1 >= n: last = n; continue
            out.append((p["ix"][i], (p["ao"][j[0]+1] / p["ao"][i+1] - 1) * 100 - FEE, j[0] - i)); last = j[0]
    return pd.DataFrame(out, columns=["d", "r", "h"])
def mats(P, cal):
    C = pd.DataFrame({t: pd.Series(p["ac"], p["ix"]) for t, p in P.items()}).reindex(cal).ffill().values
    O = pd.DataFrame({t: pd.Series(p["ao"], p["ix"]) for t, p in P.items()}).reindex(cal).values
    return C, O, pd.Series(np.arange(len(cal)), cal)
def bslots(P, M, f, key):                                       # 5칸 계좌, 한 칸 20%. 자리가 모자라면 key 순서대로
    C, O, pos = M; n = len(C); B = {}; X = [set() for _ in range(n)]
    for c, p in enumerate(P.values()):
        w = pos.reindex(p["ix"]).fillna(-1).astype(int).values
        for i in np.where(p["be"] & f(p) & (w >= 0))[0]: B.setdefault(w[i], []).append(((-p["q"][i], -p["m1"][i]) if key == "q" else (-p["m1"][i], 0), c))
        for i in np.where(p["se"] & (w >= 0))[0]: X[w[i]].add(c)
    cash = 1.0; H = {}; E = np.ones(n); U = np.zeros(n); fee = FEE / 200
    for d in range(1, n):
        for c in list(H):
            if H[c][1] or c in X[d-1]:
                if np.isnan(O[d, c]): H[c][1] = 1; continue
                cash += H[c][0] * O[d, c] * (1 - fee); del H[c]
        for _, c in sorted(B.get(d - 1, [])):
            if len(H) >= N_SLOT: break
            if c in H or np.isnan(O[d, c]): continue
            amt = min(E[d-1] / N_SLOT, cash)
            if amt < E[d-1] / N_SLOT / 4: continue
            cash -= amt; H[c] = [amt * (1 - fee) / O[d, c], 0]
        v = sum(h[0] * C[d, c] for c, h in H.items()); E[d] = cash + v; U[d] = v / E[d]
    return E, U
def perf(E, c):
    return "연 %+5.1f%% / 낙폭 %3.0f%%" % (((E[-1] / E[0]) ** (365.25 / max((c[-1] - c[0]).days, 1)) - 1) * 100, (E / np.maximum.accumulate(E) - 1).min() * 100)
def bot(nm, S, REG, Q, z4, g40):
    for kind, kn in (("d", "일봉 매수·매도 신호대로"), ("w", "주봉 하이킨아시 봇 (양봉 전환에 사고 음봉 전환에 팖)")):
        P = bprep(S, REG, Q, kind, z4, g40); ds = sorted(d for p in P.values() for d in p["ix"][p["be"]])
        if len(ds) < 30: print("\n[봇] %s · %s: 표본 부족" % (nm, kn)); continue
        mid = ds[len(ds) // 2]; cal = REG.index[REG.index >= ds[0]]
        print("\n" + "=" * 8, "[봇]", nm, "·", kn, "· %s~" % str(ds[0])[:7], "=" * 8); TT = {bn: btrades(P, f) for bn, f in BR}
        for lab, cut in (("전체", lambda d: d == d), ("앞 절반(~%s)" % str(mid)[:7], lambda d: d < mid), ("뒤 절반", lambda d: d >= mid)):
            print("  [%s] 거래 하나하나" % lab)
            for bn, T in TT.items():
                v = T[cut(T.d)] if len(T) else T
                if len(v): print("    %-20s %6d번 | 승률 %2.0f%% | 평균 %+5.2f%% 중앙 %+5.2f%% | -10%%↓ %4.1f%% +20%%↑ %4.1f%% | %3.0f일 보유%s" % (bn, len(v), (v.r > 0).mean() * 100, v.r.mean(), v.r.median(), (v.r <= -10).mean() * 100, (v.r >= 20).mean() * 100, v.h.mean(), warn(len(v))))
        print("  [%d칸 계좌] 전체 | 앞 절반 | 뒤 절반" % N_SLOT); k = int(np.searchsorted(cal, mid)); M = mats(P, cal)
        for bn, f, key in [(a, b, "m") for a, b in BR] + [("지금처럼 + 실적 높은 순", BR[0][1], "q"), ("★ 초록 + 실적 높은 순", BR[4][1], "q")]:
            E, U = bslots(P, M, f, key); print("    %-22s %s | %s | %s | 투자 비중 %.0f%%" % (bn, perf(E, cal), perf(E[:k], cal[:k]), perf(E[k:], cal[k:]), U.mean() * 100))
