# ✅ 초록 테두리(실적 70↑ + 매수 점수 4/4 + 40주선 +60% 미만) 과거 성적. 앱 변경 없음, 구글 호출 없음. 정보 제공용
from bt_c_lib import *
from bt_rec import fetch, universe
from bt_pick_bot import bot
import time, threading
from concurrent.futures import ThreadPoolExecutor
UA = {"User-Agent": "personal backtest research script (non-commercial)", "Accept-Encoding": "gzip"}; HZ = (21, 63, 126, 252, 504, 756); HN = {21: "1달", 63: "3달", 126: "6달", 252: "1년", 504: "2년", 756: "3년"}
REV = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueGoodsNet", "RevenuesNetOfInterestExpense")
COGS = ("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices"); CFO = ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"); CAPEX = ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
FLOW = {"rev": REV, "gp": ("GrossProfit",), "cogs": COGS, "oi": ("OperatingIncomeLoss",), "cfo": CFO, "capex": CAPEX, "sbc": ("ShareBasedCompensation",)}
INST = {"cash": ("CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"), "sti": ("ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "AvailableForSaleSecuritiesCurrent"),
        "ltd": ("LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "ConvertibleNotesPayableNoncurrent", "ConvertibleLongTermNotesPayable", "SeniorLongTermNotes", "LongTermDebt"), "std": ("DebtCurrent", "LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "ShortTermBorrowings", "ConvertibleNotesPayableCurrent"),
        "oll": ("OperatingLeaseLiabilityNoncurrent",), "ols": ("OperatingLeaseLiabilityCurrent",), "dc": ("ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"), "dn": ("ContractWithCustomerLiabilityNoncurrent", "DeferredRevenueNoncurrent")}
day = lambda s: pd.Timestamp(s).toordinal()
def slim(j):                                                    # 공시 원본에서 필요한 항목만: {묶음: [(제출일, 순위, 시작, 끝, 값)]}
    g = (j.get("facts") or {}).get("us-gaap") or {}; out = {}
    for D, fl in ((FLOW, 1), (INST, 0)):
        for k, tags in D.items():
            L = []
            for p, t in enumerate(tags):
                for x in ((g.get(t) or {}).get("units") or {}).get("USD") or []:
                    if x.get("form", "")[:4] in ("10-Q", "10-K") and x.get("filed") and (not fl or x.get("start")): L.append((day(x["filed"]), p, day(x["start"]) if fl else 0, day(x["end"]), float(x["val"])))
            out[k] = sorted(L)
    return out
def sec(ts):                                                    # SEC companyfacts. 초당 8건 이하
    C = CACHE + ".sec"
    if os.path.exists(C): return pickle.load(open(C, "rb"))
    import requests; lock = threading.Lock(); nx = [0.0]
    def get(u):
        for k in range(3):
            with lock: w = max(0, nx[0] - time.time()); nx[0] = max(nx[0], time.time()) + .13
            time.sleep(w)
            try:
                r = requests.get(u, headers=UA, timeout=60)
                if r.status_code == 200: return r.json()
                if r.status_code == 404: return None
                if r.status_code == 403: err[403] = err.get(403, 0) + 1
            except Exception: pass
            time.sleep(2 * (k + 1))
        return None
    err = {}; m = get("https://www.sec.gov/files/company_tickers.json")
    if not m: print("SEC 연결 실패", err); sys.exit(1)
    ck = {v["ticker"]: v["cik_str"] for v in m.values()}
    def one(t):
        j = get("https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json" % ck[t]) if t in ck else None; return t, slim(j) if j else None
    with ThreadPoolExecutor(5) as p: R = {t: v for t, v in p.map(one, ts) if v and v["rev"]}
    print("SEC 공시 자료 있는 종목 %d / %d (거절 %s)" % (len(R), len(ts), err.get(403, 0))); pickle.dump(R, open(C, "wb")); return R
def quarters(L, asof):                                          # 그날까지 제출된 공시만으로 분기 값 {끝나는 날: 값}. 분기 값이 없으면 누적끼리 빼서 구함
    F = {}
    for fd, p, s, e, v in L:
        if fd > asof: break
        k = (s, e)
        if k not in F or p <= F[k][0]: F[k] = (p, v)            # 같은 기간이면 우선순위 높은 항목, 같은 항목이면 나중 공시(정정)
    q = {e: v for (s, e), (p, v) in F.items() if 80 <= e - s <= 100}
    for (s, e), (p, v) in F.items():
        if e in q or not 170 <= e - s <= 380: continue
        b = [x for (s2, e2), (_, x) in F.items() if abs(s2 - s) <= 5 and 80 <= e - e2 <= 100]
        if b: q[e] = v - b[0]
        elif e - s > 350:
            z = [q[k] for k in q if s + 75 <= k < e - 75]
            if len(z) == 3: q[e] = v - sum(z)
    return q
def insts(L, asof):
    F = {}
    for fd, p, s, e, v in L:
        if fd > asof: break
        if e not in F or p <= F[e][0]: F[e] = (p, v)
    return {e: v for e, (p, v) in F.items()}
def near(d, e): return next((d[k] for k in range(e - 6, e + 7) if k in d), None)
def series(X, asof):                                            # 야후 항목 이름으로 최근 5개 분기
    q = {k: quarters(X[k], asof) for k in FLOW}; b = {k: insts(X[k], asof) for k in INST}
    if not q["rev"]: return None
    e0 = max(q["rev"])
    if asof - e0 > 200: return None
    E = [min((k for k in q["rev"] if abs(k - (e0 - 91.3 * n)) <= 20), key=lambda k: abs(k - (e0 - 91.3 * n)), default=None) for n in (4, 3, 2, 1, 0)]; o = {k: [] for k in ("OperatingRevenue", "GrossProfit", "OperatingIncome", "FreeCashFlow", "TotalDebt", "CashCashEquivalentsAndShortTermInvestments", "CurrentDeferredRevenue", "NonCurrentDeferredRevenue", "StockBasedCompensation")}
    if None in E: E = E[len(E) - E[::-1].index(None):]          # 중간에 빈 분기가 있으면 그 뒤만
    for e in E:
        rv = near(q["rev"], e); gp = near(q["gp"], e); cg = near(q["cogs"], e); cf, cx = near(q["cfo"], e), near(q["capex"], e); g = lambda k: near(b[k], e)
        dl = [g(k) for k in ("ltd", "std", "oll", "ols")]; ca, si = g("cash"), g("sti")
        for k, v in (("OperatingRevenue", rv), ("GrossProfit", gp if gp is not None else rv - cg if cg is not None else None), ("OperatingIncome", near(q["oi"], e)), ("FreeCashFlow", cf - (cx or 0) if cf is not None else None), ("TotalDebt", sum(v or 0 for v in dl) if any(v is not None for v in dl) else None), ("CashCashEquivalentsAndShortTermInvestments", ca + (si or 0) if ca is not None else None), ("CurrentDeferredRevenue", g("dc")), ("NonCurrentDeferredRevenue", g("dn")), ("StockBasedCompensation", near(q["sbc"], e))):
            if v is not None: o[k].append(v)
            elif e != E[-1]: o[k] = []                          # 빈 칸이 끼면 그 앞은 버림 (분기 위치가 밀리지 않게)
            else: o[k] = []
    return o
def quality(SEC):                                               # {종목: (제출일 배열, 점수 배열)}
    J = []; K = []
    for t, X in SEC.items():
        for d in sorted({x[0] for k in ("rev", "cash", "oi", "cfo") for x in X[k]}):
            s = series(X, d)
            K.append((t, d))
            if s: J.append(json.dumps(dict(i=len(K) - 1, s=s)))
    r = subprocess.run(["node", os.path.join(HERE, "bt_pick.js")], input="\n".join(J) + "\n", capture_output=True, text=True, encoding="utf8")
    if r.returncode: raise RuntimeError(r.stderr[:500])
    V = dict(json.loads(z) for z in r.stdout.splitlines() if z); Q = {}
    for i, (t, d) in enumerate(K): Q.setdefault(t, ([], [])); Q[t][0].append(d); Q[t][1].append(np.nan if V.get(i) is None else V[i])
    return {t: (np.array(a), np.array(b, float)) for t, (a, b) in Q.items()}
def z4(c, mk):                                                  # 지금 앱의 매수 점수 0~4 (gs/BbAlert.gs _safeZone)
    s = pd.Series(c); m = s.rolling(200).mean().values; p = np.r_[np.full(20, np.nan), m[:-20]]; hi = s.rolling(250, min_periods=60).max().values; ok = ~np.isnan(m) & ~np.isnan(p) & ~np.isnan(mk)
    with np.errstate(invalid="ignore"): return np.where(ok, (c > m).astype(int) + (m > p) + (c / hi - 1 >= -.1) + (mk == 1), -1)
def g40(c, od):                                                 # 40주선 대비 %. 이번 주는 그날 종가, 앞 39주는 주 마지막 종가
    wk = (od - 1) // 7; e = np.where(np.r_[np.diff(wk) != 0, True])[0]; w = np.cumsum(np.r_[0, c[e]]); k = np.searchsorted(e, np.arange(len(c))); out = np.full(len(c), np.nan); ok = k >= 39; out[ok] = c[ok] / ((w[k[ok]] - w[k[ok] - 39] + c[ok]) / 40) - 1; return np.round(out * 100)
def table(S, REG, Q):                                           # 매달 마지막 거래일, 종목마다 한 줄. 다음 날 시가에 사서 H거래일 뒤 종가
    R = []; cal = REG.index; me = set(cal[:-1][cal[:-1].month != cal[1:].month])
    for t, x in S.items():
        if t not in Q: continue
        o, l, c, a = [x[k].values.astype(float) for k in ("Open", "Low", "Close", "Adj Close")]; f = a / c; n = len(c); ix = x.index; od = np.array([d.toordinal() for d in ix]); z = z4(c, REG.reindex(ix, method="ffill").values.astype(float)); g = g40(c, od); fd, qv = Q[t]
        for i in range(252, n - 1):
            if ix[i] not in me: continue
            k = np.searchsorted(fd, od[i]) - 1                  # 제출일 < 그날 (당일 제출은 다음 날부터)
            if k < 0 or np.isnan(qv[k]) or od[i] - fd[k] > 150 or z[i] < 0 or np.isnan(g[i]): continue
            e = o[i+1] * f[i+1]; r = dict(t=t, i=i, d=ix[i], q=qv[k], z=z[i], g=g[i])
            for H in HZ: r["f%d" % H] = (a[i+H] / e - 1) * 100 - FEE if i + H < n else np.nan
            r["mn"] = ((l * f)[i+1:i+64].min() / e - 1) * 100 if i + 63 < n else np.nan; R.append(r)
    return pd.DataFrame(R)
E3 = lambda D: (D.q >= 70) & (D.z == 4) & (D.g < 60)
GR = (("아무거나 (목록 전체)", lambda D: D.q >= 0), ("실적 70↑만", lambda D: D.q >= 70), ("매수 4/4만", lambda D: D.z == 4), ("40주선 +60% 미만만", lambda D: D.g < 60), ("매수 4/4 + 40주선 (실적 안 봄)", lambda D: (D.z == 4) & (D.g < 60)), ("  └ 그중 실적 40 미만", lambda D: (D.z == 4) & (D.g < 60) & (D.q < 40)), ("  └ 그중 실적 40~69", lambda D: (D.z == 4) & (D.g < 60) & (D.q >= 40) & (D.q < 70)), ("★ 셋 다 (초록 테두리)", E3))
def ci(x):                                                      # 달마다의 차이를 해 단위로 다시 뽑은 95% 범위
    x = x.dropna(); y = x.index.year; u = np.unique(y)
    if len(u) < 6 or len(x) < 24: return "표본 부족"
    s = np.array([x[y == k].sum() for k in u]); m = np.array([(y == k).sum() for k in u]); r = np.random.default_rng(7).integers(0, len(u), (3000, len(u))); a, b = np.percentile(s[r].sum(1) / m[r].sum(1), [2.5, 97.5]); return "%+.1f%%p (%+.1f~%+.1f) %s" % (x.mean(), a, b, "뚜렷" if a * b > 0 else "우연일 수 있음")
def show(D):
    for H in HZ:
        k = "f%d" % H; A = D.dropna(subset=[k]); print("\n  ── %s 뒤" % HN[H])
        for nm, f in GR:
            v = A[f(A)]
            if not len(v): print("    %-24s 0건" % nm); continue
            same = A.groupby("d")[k].mean(); print("    %-24s %6d건 %3d종목 | 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %2.0f%% | -20%%↓로 끝 %2.0f%%%s | 같은 달 아무거나보다 %s%s" % (nm, len(v), v.t.nunique(), v[k].mean(), v[k].median(), (v[k] > 0).mean() * 100, (v[k] <= -20).mean() * 100, " · 3달 안 -20%%↓ 닿음 %2.0f%%" % ((v.mn <= -20).mean() * 100) if H == 63 else "", ci(v.groupby("d")[k].mean() - same) if nm[0] != "아" else "-", warn(len(v))))
        a = A[E3(A)].groupby("d")[k].mean(); b = A[(A.z == 4) & (A.g < 60) & (A.q < 70)].groupby("d")[k].mean(); c = A[(A.q >= 70) & ~((A.z == 4) & (A.g < 60))].groupby("d")[k].mean()
        print("    → 같은 달, 매수 4/4+40주선 안에서 실적 70↑ − 70 미만: %s" % ci(a - b)); print("    → 같은 달, 실적 70↑ 안에서 매수 4/4+40주선 맞음 − 안 맞음: %s" % ci(a - c))
def account(S, D):                                              # 매달 마지막 거래일에 다시 골라 똑같이 나눠 담기 (비용은 바뀐 만큼). 해당 종목이 없으면 현금
    P = pd.DataFrame({t: S[t]["Adj Close"] for t in D.t.unique()}); M = P.reindex(sorted(D.d.unique())); R = M.shift(-1) / M - 1; out = []
    B = lambda f: D[f(D)].groupby("d").t.apply(list)
    for nm, f in GR:
        L = B(f); w0 = {}; r = []; nn = []; sp = []
        for d in M.index[:-1]:
            h = [t for t in (L.get(d) if d in L.index else []) if not np.isnan(R.at[d, t])]; w = {t: 1 / len(h) for t in h}; tr = sum(abs(w.get(t, 0) - w0.get(t, 0)) for t in set(w) | set(w0)); r.append(sum(w[t] * R.at[d, t] for t in h) - tr * FEE / 200); w0 = w; nn.append(len(h))
        q = np.cumprod(1 + np.array(r)); y = (M.index[-1] - M.index[0]).days / 365.25; print("    %-24s 연 %+5.1f%% | 최대낙폭(월말 기준) %3.0f%% | 보유 종목 평균 %3.0f개 | 빈 달 %d" % (nm, (q[-1] ** (1 / y) - 1) * 100, (q / np.maximum.accumulate(np.r_[1, q])[1:] - 1).min() * 100, np.mean(nn), sum(n == 0 for n in nn)))
def report(nm, S, D):
    if not len(D): print("\n%s: 자료 없음" % nm); return
    print("\n" + "=" * 12, nm, "· 종목 %d개 · %s ~ %s · 테두리 %d건 (목록의 %.0f%%)" % (D.t.nunique(), str(D.d.min())[:7], str(D.d.max())[:7], E3(D).sum(), E3(D).mean() * 100), "=" * 12); u = np.sort(D.d.unique()); mid = u[len(u) // 2]
    print("\n[전체 기간]"); show(D); print("\n[앞 절반 ~%s]" % str(mid)[:7]); show(D[D.d < mid]); print("\n[뒤 절반 %s~]" % str(mid)[:7]); show(D[D.d >= mid]); print("\n[매달 다시 골라 똑같이 나눠 담은 계좌]"); account(S, D)
def same_as_app(Q):                                             # 공시로 만든 점수가 지금 앱 점수(야후 자료)와 얼마나 같은지
    try: m = json.loads(urllib.request.urlopen("https://raw.githubusercontent.com/limjaehyeok8-oss/my-signal-app/snapdata/q.json", timeout=30).read())["m"]
    except Exception as e: print("앱 점수와 비교 못 함", repr(e)[:80]); return
    v = [(Q[t][1][-1], m[t]["q"]) for t in Q if t in m and m[t].get("q") is not None and not np.isnan(Q[t][1][-1])]
    if len(v) < 10: print("앱 점수와 비교 못 함 (겹치는 종목 %d개)" % len(v)); return
    a, b = np.array(v, float).T
    print("[점수 확인] 공시로 만든 점수 vs 지금 앱 점수: %d종목, 상관 %.2f, 차이 중앙 %.0f점, 70점 기준 판정이 같은 비율 %.0f%% (앱 70↑ 중 공시도 70↑ %.0f%%, 공시 70↑ 중 앱도 70↑ %.0f%%)" % (len(v), np.corrcoef(a, b)[0, 1], np.median(abs(a - b)), ((a >= 70) == (b >= 70)).mean() * 100, (a[b >= 70] >= 70).mean() * 100, (b[a >= 70] >= 70).mean() * 100))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("✅ 초록 테두리 조건 세 개(실적 70점↑ + 매수 점수 4/4 + 40주선 +60% 미만)를 합친 과거 성적"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (지금 살아 있는 종목만 있음). '앱 추천 후보 목록'은 지금 잘나가는 종목 위주라 특히 좋게 보임 → '같은 달 아무거나보다'를 볼 것")
    print("실적 점수 = 앱 서버 코드 그대로, 재료는 SEC 공시. 공시 제출 다음 날부터만 씀. 매달 마지막 거래일에 고르고 다음 날 시가에 삼. 비용 %.2f%%, 배당 포함" % FEE); D0 = load(); A = D0["G"]["미국 대형주"][1]; B = D0["G"]["미국 아무 종목(추첨)"][1]
    C = CACHE + ".app"
    if os.path.exists(C): U = pickle.load(open(C, "rb"))
    else: U = fetch([t for t in universe() if t not in A and t not in B]); pickle.dump(U, open(C, "wb"))
    al = {**A, **B, **U}; APP = set(universe()); Q = quality(sec(sorted(al))); same_as_app(Q); D = table(al, D0["REG"]["US"], Q)
    if not len(D): print("자료 없음"); sys.exit(1)
    for nm, ks in (("앱 추천 후보 목록 (미국 주식)", APP), ("미국 대형주", set(A)), ("미국 아무 종목(추첨)", set(B))): report(nm, al, D[D.t.isin(ks)]); bot(nm, {t: x for t, x in al.items() if t in ks}, D0["REG"]["US"], Q, z4, g40)
if __name__ == "__main__": main()
