# 실적 점수(근사)별 이후 수익. 실적은 SEC 공시(10-K)의 '공시한 날' 기준 → 그날 이후 수익 (미래 정보 안 씀). 구글 호출 없음
from bt_c_lib import *
import requests, time
UA = {"User-Agent": "my-signal-app-backtest github-actions"}
def get(u):
    for _ in range(3):
        try:
            r = requests.get(u, headers=UA, timeout=30)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(1)
    return None
REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"]
def annual(facts, names):
    out = {}
    for nm in names:
        f = facts.get("us-gaap", {}).get(nm)
        if not f: continue
        for u in f["units"].get("USD", []):
            if u.get("form") != "10-K" or not u.get("start") or not u.get("end"): continue
            d = (pd.Timestamp(u["end"]) - pd.Timestamp(u["start"])).days
            if not 350 <= d <= 380: continue
            k = u["end"]
            if k not in out or u["filed"] > out[k][1]: out[k] = (u["val"], u["filed"])
    return out
def pts(rg, gm, om, cm):
    s = 0
    s += 25 if rg >= .30 else 20 if rg >= .20 else 10 if rg >= .10 else 3 if rg >= 0 else 0
    if gm is not None: s += 15 if gm >= .70 else 12 if gm >= .60 else 8 if gm >= .50 else 4 if gm >= .30 else 0
    s += (15 if om >= .15 else 12) if om > 0 else 0
    if cm is not None: s += 15 if cm >= .20 else 12 if cm >= .10 else 8 if cm >= 0 else 0
    return s
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 실적 점수(근사)별 · 공시 다음날 매수 → 6개월(126일)·1년(252일) 뒤 수익")
    print("⚠ 점수는 앱 배점 중 매출성장·총이익률·본업이익률·현금흐름(만점 70)만 쓴 근사 (빚·선수금 항목 빠짐) · 상장폐지 종목 없음 · 10-K(연 1회) 기준")
    D = load(); tk = get("https://www.sec.gov/files/company_tickers.json")
    try:
        rr = requests.get("https://www.sec.gov/files/company_tickers.json", headers=UA, timeout=30); print("SEC 응답", rr.status_code, rr.text[:120].replace("\n", " "))
    except Exception as ex: print("SEC 연결 실패", repr(ex)[:200])
    cik = {v["ticker"].upper(): "%010d" % v["cik_str"] for v in tk.values()} if tk else {}
    rows = []; used = 0
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        m, S = D["G"][nm]
        for t, s0 in S.items():
            c = cik.get(t.upper())
            if not c: continue
            j = get("https://data.sec.gov/api/xbrl/companyfacts/CIK%s.json" % c); time.sleep(0.12)
            if not j: continue
            F = j.get("facts", {}); rev = annual(F, REV); gp = annual(F, ["GrossProfit"]); op = annual(F, ["OperatingIncomeLoss"]); cf = annual(F, ["NetCashProvidedByUsedInOperatingActivities"])
            ends = sorted(rev); used += 1
            a = s0["Adj Close"].values.astype(float); ix = s0.index.tz_localize(None) if getattr(s0.index, "tz", None) else s0.index
            m200 = pd.Series(a).rolling(200).mean().values
            for k in range(1, len(ends)):
                e, e0 = ends[k], ends[k - 1]
                if (pd.Timestamp(e) - pd.Timestamp(e0)).days > 380 or e not in op: continue
                r1, r0 = rev[e][0], rev[e0][0]
                if r0 <= 0 or r1 <= 0: continue
                s = pts(r1 / r0 - 1, gp[e][0] / r1 if e in gp else None, op[e][0] / r1, cf[e][0] / r1 if e in cf else None)
                i = int(ix.searchsorted(pd.Timestamp(rev[e][1]))) + 1
                if i + 252 >= len(a) or i < 200 or np.isnan(m200[i]): continue
                rows.append((s, a[i] > m200[i], a[i + 126] / a[i] - 1, a[i + 252] / a[i] - 1, e[:4], rev[e][0] / r0 - 1))
    print("SEC 공시를 찾은 종목 %d개 · 표본 %d건" % (used, len(rows)))
    R = np.array([(r[0], r[1], r[2], r[3]) for r in rows], dtype=float)
    def show(lbl, mask):
        v = R[mask]
        if len(v) < 40: print("  %-22s 표본 부족 (%d건)" % (lbl, len(v))); return
        print("  %-22s %5d건 | " % (lbl, len(v)) + " | ".join("%s 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -20%%↓ %4.1f%% +30%%↑ %4.1f%%" % (h, np.median(v[:, j]) * 100, v[:, j].mean() * 100, (v[:, j] > 0).mean() * 100, (v[:, j] < -0.20).mean() * 100, (v[:, j] > 0.30).mean() * 100) for h, j in (("6개월", 2), ("1년", 3))))
    B = [("실적 나쁨 (<40/70)", lambda s: s < 40), ("실적 보통 (40~55)", lambda s: (s >= 40) & (s < 55)), ("실적 좋음 (55↑)", lambda s: s >= 55)]
    print("\n===== 전체 ====="); [show(n, f(R[:, 0])) for n, f in B]; show("전체 평균", R[:, 0] >= 0)
    print("\n===== 공시 때 가격이 200일선 위 ====="); [show(n, f(R[:, 0]) & (R[:, 1] == 1)) for n, f in B]
    print("\n===== 공시 때 가격이 200일선 아래 ====="); [show(n, f(R[:, 0]) & (R[:, 1] == 0)) for n, f in B]
    yrs = sorted(set(r[4] for r in rows)); print("\n===== 연도별 1년 뒤 중앙값 (나쁨 / 좋음) =====")
    for y in yrs:
        mk = np.array([r[4] == y for r in rows]); lo = mk & (R[:, 0] < 40); hi = mk & (R[:, 0] >= 55)
        if lo.sum() >= 8 and hi.sum() >= 8: print("  %s  나쁨 %+5.1f%% (%d) · 좋음 %+5.1f%% (%d)" % (y, np.median(R[lo, 3]) * 100, lo.sum(), np.median(R[hi, 3]) * 100, hi.sum()))
main()
