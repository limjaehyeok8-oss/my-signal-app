# 앱 추천에 뜬 것(상승 추세만)을 샀을 때. 정보 제공용
from bt_c_lib import *
HZ = (30, 60, 120, 250); LV = ("모든 매수 신호", "추천 화면(상승 추세만)", "매수 추천에서 손익비만 뺌", "✅ 매수 추천 전부"); SLOT = 10
def lev(q):                                                     # 이 신호가 어느 단계까지 통과했나 (화면 trOk·isBuyRec 과 같은 조건)
    if "sc" not in q or not q.get("today"): return 0
    t = (q.get("trs") or "").split("|"); up = t == [""] or (len(t) > 1 and t[1] == "상승" and (len(t) < 3 or t[2] in ("상승", "")) and t[0] != "하락")
    if not up or q["mb"] == 1 or q["hl"] == 0 or (q["bw"] is not None and q["bw"] < 50) or q["rl"] or q["sc"] < 1: return 0
    if q["jk"] or q["side"] or not q["wk"] or q["d52"] >= 40 or 0 <= q["badge"] <= 2 or q["sc"] < 3: return 1
    return 3 if q["rr"] is not None and q["rr"] >= 2 else 2
def fetch(ts):
    import yfinance as yf; out = {}
    for i in range(0, len(ts), 30):
        try: d = yf.download(ts[i:i+30], start="1994-01-01", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
        except Exception as e: print("받기 실패", repr(e)[:80]); continue
        for t in ts[i:i+30]:
            if t not in d.columns.get_level_values(0): continue
            x = d[t].dropna(subset=COLS); x = x[(x.Close > 0) & (x.Open > 0) & (x.Low > 0) & (x["Adj Close"] > 0)][COLS]
            if len(x) >= 400: out[t] = x
    return out
def universe():                                                 # gs/Picks.gs 의 추천 후보 목록 그대로
    s = open(os.path.join(HERE, "..", "gs", "Picks.gs"), encoding="utf8").read(); s = s[s.index("var PICK_GROUPS = {"):s.index("var PICK_NEXT_SECS")]
    return sorted({t for g in re.findall(r'":\s*\[([^\]]*)\]', s) for t in re.findall(r'"([A-Z0-9.\-]+)"', g)})
def prep(mkt, S, REG):
    P, idx = {}, {}
    for t, x in S.items():
        o, h, l, c, a = [x[k].values.astype(float) for k in COLS[:5]]; f = a / c; n = len(c); be, se = flags(o, h, l, c); ev = [i for i in range(252, n - 1) if be[i]]
        fw = {}
        for H in HZ: z = np.full(n, np.nan); z[:max(n - H, 0)] = (a[H:] / (o * f)[1:n-H+1] - 1) * 100 - FEE if n > H else z[:0]; z[:252] = np.nan; fw[H] = z
        P[t] = dict(ix=x.index, ao=o * f, ac=a, be=be, se=se, bd=score(a, REG[mkt].reindex(x.index, method="ffill").values.astype(float)), fw=fw, m1=np.r_[np.full(21, np.nan), a[21:] / a[:-21] - 1]); idx[t] = ev
    F = features(S, idx)
    for t, p in P.items():
        L = np.full(len(p["ac"]), -1)
        for i, q in zip(idx[t], F.get(t, [])): L[i] = lev(dict(q, badge=int(p["bd"][i])))
        p["lv"] = L
    return P
def trades(P, k):                                               # 신호 다음 날 시가에 사서, 매도 신호 다음 날 시가에 팖. 산 상태에서 또 뜬 추천은 안 셈
    out = []
    for t, p in P.items():
        i = 252; n = len(p["ac"]); L, se = p["lv"], p["se"]
        while i < n - 1:
            if L[i] < k: i += 1; continue
            j = i + 1
            while j < n and not se[j]: j += 1
            out.append(dict(t=t, i=i, d=p["ix"][i], tr=((p["ao"][j+1] / p["ao"][i+1] - 1) * 100 - FEE, j - i) if j + 1 < n else None, f={H: p["fw"][H][i] for H in HZ})); i = j + 1
    return out
def month_avg(P):                                               # 같은 달, 같은 목록에서 아무 종목·아무 날이나 샀을 때 평균
    R = {}
    for H in HZ:
        z = pd.concat([pd.Series(p["fw"][H], p["ix"]) for p in P.values()]).dropna(); g = z.groupby([z.index.year, z.index.month]); R[H] = (g.mean().to_dict(), g.apply(lambda v: (v > 0).mean() * 100).to_dict())
    return R
def ci(y, v):                                                   # 해(연도) 단위로 다시 뽑은 평균의 95% 범위
    y = np.array(y); v = np.array(v); u = np.unique(y)
    if len(u) < 6 or len(v) < 30: return "표본 부족"
    s = np.array([v[y == k].sum() for k in u]); m = np.array([(y == k).sum() for k in u]); r = np.random.default_rng(7).integers(0, len(u), (3000, len(u))); a, b = np.percentile(s[r].sum(1) / m[r].sum(1), [2.5, 97.5]); return "%+.1f ~ %+.1f %s" % (a, b, "뚜렷" if a * b > 0 else "우연일 수 있음")
def slots(P, k, hold, cal):                                     # 10칸 계좌: 한 종목에 10%씩, 자리가 나면 1개월 상승률 높은 추천부터. 하루 뒤 시가에 사고팖
    C = pd.DataFrame({t: pd.Series(p["ac"], p["ix"]) for t, p in P.items()}).reindex(cal).ffill().values; O = pd.DataFrame({t: pd.Series(p["ao"], p["ix"]) for t, p in P.items()}).reindex(cal).values
    pos = pd.Series(np.arange(len(cal)), cal); B = {}; X = [set() for _ in cal]
    for c, (t, p) in enumerate(P.items()):
        w = pos.reindex(p["ix"]).fillna(-1).astype(int).values                  # 시작일 전 날짜는 -1 → 건너뜀
        for i in np.where((p["lv"] >= k) & (w >= 0))[0]: B.setdefault(w[i], []).append((-np.nan_to_num(p["m1"][i], nan=-9), c))
        for i in np.where(p["se"] & (w >= 0))[0]: X[w[i]].add(c)
    cash = 1.0; H = {}; E = np.empty(len(cal)); E[0] = 1; U = np.zeros(len(cal)); nb = 0; fee = FEE / 200
    for d in range(1, len(cal)):
        for c in list(H):
            if (H[c][2] or c in X[d-1] or (hold and d - H[c][1] >= hold)) if not hold else d - H[c][1] >= hold:
                if np.isnan(O[d, c]): H[c][2] = 1; continue
                cash += H[c][0] * O[d, c] * (1 - fee); del H[c]
        for _, c in sorted(B.get(d - 1, [])):
            if len(H) >= SLOT: break
            if c in H or np.isnan(O[d, c]): continue
            amt = min(E[d-1] / SLOT, cash)
            if amt < E[d-1] / SLOT / 4: continue
            cash -= amt; H[c] = [amt * (1 - fee) / O[d, c], d, 0]; nb += 1
        v = sum(h[0] * C[d, c] for c, h in H.items()); E[d] = cash + v; U[d] = v / E[d]
    return E, U, nb
def perf(E, cal): y = (cal[-1] - cal[0]).days / 365.25; return ((E[-1] / E[0]) ** (1 / y) - 1) * 100, (E / np.maximum.accumulate(E) - 1).min() * 100
def report(nm, mkt, S, D, IDX):
    P = prep(mkt, S, D["REG"]); M = month_avg(P); print("\n" + "=" * 10, nm, "· 종목 %d개" % len(S), "=" * 10); T = {k: trades(P, k) for k in range(4)}
    ds = sorted(q["d"] for q in T[1]) or sorted(q["d"] for q in T[0]); mid = ds[len(ds) // 2]
    for lab, f in (("전체", lambda q: True), ("앞 절반(~%s)" % str(mid)[:7], lambda q: q["d"] < mid), ("뒤 절반(%s~)" % str(mid)[:7], lambda q: q["d"] >= mid)):
        print("\n[%s] 앱 매도 신호에 팔 때" % lab)
        for k in range(4):
            r = np.array([q["tr"][0] for q in T[k] if f(q) and q["tr"]]); hd = [q["tr"][1] for q in T[k] if f(q) and q["tr"]]
            if len(r): print("  %-20s %6d번 | 승률 %2.0f%% | 평균 %+5.2f%% 중앙 %+5.2f%% | -10%%↓ %4.1f%% +20%%↑ %4.1f%% 최악 %+.0f%% | %2.0f일 보유%s" % (LV[k], len(r), (r > 0).mean() * 100, r.mean(), np.median(r), (r <= -10).mean() * 100, (r >= 20).mean() * 100, r.min(), np.mean(hd), warn(len(r))))
            else: print("  %-20s 0번" % LV[k])
        for H in HZ:
            print("[%s] 매도 신호 무시하고 %d거래일 보유" % (lab, H))
            for k in range(4):
                v = [q for q in T[k] if f(q) and not np.isnan(q["f"][H])]
                if not v: print("  %-20s 0번" % LV[k]); continue
                r = np.array([q["f"][H] for q in v]); key = [(q["d"].year, q["d"].month) for q in v]; b = np.array([M[H][0][z] for z in key]); bw = np.mean([M[H][1][z] for z in key])
                print("  %-20s %6d번 | 승률 %2.0f%% (같은 달 아무거나 %2.0f%%) | 평균 %+5.1f%% (아무거나 %+5.1f%%) | 차이 %+4.1f%%p (%s) | 중앙 %+5.1f%% | -10%%↓ %4.1f%%%s" % (LV[k], len(r), (r > 0).mean() * 100, bw, r.mean(), b.mean(), (r - b).mean(), ci([z[0] for z in key], r - b), np.median(r), (r <= -10).mean() * 100, warn(len(r))))
    yr = pd.Series([q["d"].year for q in T[1]]).value_counts(); print("\n추천 화면 신호가 가장 많은 해:", ", ".join("%d년 %d번" % z for z in yr.head(4).items()), "· 신호가 나온 해 %d개" % len(yr))
    cal = pd.DatetimeIndex(sorted({d for x in S.values() for d in x.index})); first = T[0] and min(q["d"] for q in T[0]); cal = cal[cal >= first]; m2 = cal[len(cal) // 2]; cut = [("전체", cal >= cal[0]), ("앞(~%s)" % str(m2)[:7], cal < m2), ("뒤(%s~)" % str(m2)[:7], cal >= m2)]
    print("\n[10칸 계좌] 한 종목 10%씩 최대 10개, 1개월 상승률 높은 것부터. 남는 돈은 현금 (연 수익 / 최대낙폭)")
    for k in (0, 1, 2):
        for hold, hn in ((0, "매도 신호에 팖"), (60, "60일 보유"), (250, "250일 보유")):
            E, U, nb = slots(P, k, hold, cal); print("  %-20s %-10s" % (LV[k], hn), " | ".join("%s %+5.1f%% / %3.0f%%" % (l, *perf(E[m], cal[m])) for l, m in cut), "| 투자비중 %2.0f%% · %d번 삼" % (U.mean() * 100, nb))
    if IDX.get(mkt) is not None: v = IDX[mkt]["Adj Close"].reindex(cal, method="ffill").bfill().values; print("  %-31s" % "(참고) 지수만 계속 보유", " | ".join("%s %+5.1f%% / %3.0f%%" % (l, *perf(v[m], cal[m])) for l, m in cut))
def main():
    head("앱 추천에 뜬 것만 샀을 때 (앱 서버의 추천 코드를 과거 날짜에 그대로 돌림)"); D = load()
    print("추천 화면 = 오늘 신호 + 중기·장기 상승(단기 하락 아님) + 월봉 음봉 아님 + 저점 상승 + 1년 박스폭 50%↑ + 장기 횡보 아님"); print("매수 추천에서 손익비만 뺌 = 위 + 잡주·횡보장·주봉 음봉 아님, 고점 대비 -40% 안, '지금 사도 되나요' 3점↑, 추천 점수 3↑ / ✅ 전부 = 거기에 손익비 2↑"); print("같은 달 아무거나 = 같은 목록에서 그 달 아무 날 아무 종목이나 샀을 때 평균 (지금 살아 있는 종목만 있는 자료라 좋게 나오는 만큼을 빼고 보려는 것)")
    c = CACHE + ".rec"
    if os.path.exists(c): U, I = pickle.load(open(c, "rb"))
    else: U = fetch(universe()); I = fetch(["SPY", "069500.KS"]); pickle.dump((U, I), open(c, "wb"))
    IDX = {"US": I.get("SPY"), "KR": I.get("069500.KS")}
    for nm in MAIN: report(nm, *D["G"][nm], D, IDX)
    if U: print("\n⚠ 아래 목록은 '지금' 앱에 넣어 둔 종목이라, 이미 많이 오른 것을 알고 고른 셈이에요. 평균 수익은 믿지 말고 '차이'만 보세요"); report("앱 추천 후보 목록", "US", U, D, IDX)
if __name__ == "__main__": main()
