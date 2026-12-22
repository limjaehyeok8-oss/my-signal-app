# SAIL·NTSK 같은 '실적이 받쳐주는 성장주' 조건(매출 성장·현금흐름·순현금·선수금 증가)을 SEC 공시로 재현해서, 그 종목들만 샀을 때 성적 비교 (정보 제공용)
# 재무는 그날 이전에 제출된 최신 분기만 사용(미래 정보 안 씀). 20선 기울기 첫 돌파 매수, 상승추세만, 다음날 시가, 수수료 0.25%씩. 현재 방식(20선 기울기<0 매도) vs 6개월(126거래일) 보유
# 현금흐름은 누적(YTD) 공시를 분기로 풀어서 최근 4분기 합 = FCF(영업현금흐름 - 설비투자), 순현금 = 현금+단기투자 >= 금융부채, 선수금 = 계약부채(이연수익) 전년 대비 증가
import requests, time, datetime as dt, random, warnings, urllib.request
import numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
FEE = 0.0025; H = 126
UA = {"User-Agent": "stock-alimi research contact@example.com"}
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
            p = ln.split("|")
            if len(p) < 7 or p[0].startswith("File"): continue
            test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
            if p[etf] == "Y" or test == "Y" or not p[0].isalpha() or len(p[0]) > 5: continue
            out.append(p[0])
    return out
cikmap = {v["ticker"]: v["cik_str"] for v in requests.get("https://www.sec.gov/files/company_tickers.json", headers=UA, timeout=30).json().values()}
D = dt.date.fromisoformat
FORMS = ("10-Q", "10-K", "10-K/A", "10-Q/A")
def flow(facts, tags):
    """누적(YTD) 공시를 분기 값으로: {end: (val, filed)}. 가장 분기가 많이 나온 태그 사용"""
    best = {}
    for tag in tags:
        e = facts.get("us-gaap", {}).get(tag)
        if not e: continue
        g = {}
        for x in e.get("units", {}).get("USD", []):
            if "start" not in x or x.get("form") not in FORMS: continue
            s, en = D(x["start"]), D(x["end"]); du = (en - s).days
            if du < 80 or du > 380: continue
            cur = g.setdefault(s, {}); f = D(x["filed"])
            if en not in cur or f < cur[en][1]: cur[en] = (x["val"], f, du)
        q = {}
        for s, ends in g.items():
            prev = 0.0; pdu = 0
            for en in sorted(ends):
                v, f, du = ends[en]
                if pdu == 0 and du > 100: continue            # 첫 항목이 분기(약 90일)가 아니면 건너뜀
                if du - pdu < 60 or du - pdu > 130: prev = v; pdu = du; continue
                q[en] = (v - prev, f); prev = v; pdu = du
        if len(q) > len(best): best = q
    return best
def inst(facts, tags):
    best = {}
    for tag in tags:
        e = facts.get("us-gaap", {}).get(tag)
        if not e: continue
        q = {}
        for x in e.get("units", {}).get("USD", []):
            if x.get("form") not in FORMS or "end" not in x: continue
            en = D(x["end"]); f = D(x["filed"])
            if en not in q or f < q[en][1]: q[en] = (x["val"], f)
        if len(q) > len(best): best = q
    return best
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "Close"]].dropna()
def near(dct, e, lo, hi):
    for k in dct:
        if lo <= (e - k).days <= hi: return k
    return None
def build(facts):
    rev = flow(facts, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"])
    ocf = flow(facts, ["NetCashProvidedByUsedInOperatingActivities"])
    cpx = flow(facts, ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"])
    gp = flow(facts, ["GrossProfit"])
    cash = inst(facts, ["CashAndCashEquivalentsAtCarryingValue"]); sti = inst(facts, ["MarketableSecuritiesCurrent", "ShortTermInvestments", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"])
    dl = inst(facts, ["LongTermDebtNoncurrent", "LongTermDebt", "ConvertibleNotesPayableNoncurrent", "ConvertibleNotesPayable"]); dc = inst(facts, ["LongTermDebtCurrent", "DebtCurrent"])
    dr = inst(facts, ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"]); drn = inst(facts, ["ContractWithCustomerLiabilityNoncurrent", "DeferredRevenueNoncurrent"])
    out = []
    for e in sorted(rev):
        v, f = rev[e]; p = near(rev, e, 340, 390)
        if p is None or rev[p][0] <= 0: continue
        r = {"f": f, "g": (v / rev[p][0] - 1) * 100, "gm": None, "fcf": None, "net": None, "dr": None}
        if e in gp and v > 0: r["gm"] = gp[e][0] / v * 100
        # FCF: 최근 4분기 합
        ks = sorted(k for k in rev if k <= e)[-4:]
        if len(ks) == 4 and all(k in ocf for k in ks):
            rt = sum(rev[k][0] for k in ks); fc = sum(ocf[k][0] - (cpx[k][0] if k in cpx else 0) for k in ks)
            if rt > 0: r["fcf"] = fc / rt * 100; r["f"] = max([r["f"]] + [ocf[k][1] for k in ks])
        # 순현금: 가장 가까운 대차대조표일(분기말 +-10일)
        k = near(cash, e, -10, 10)
        if k is not None:
            c = cash[k][0] + (sti[near(sti, e, -10, 10)][0] if sti and near(sti, e, -10, 10) else 0)
            d = (dl[near(dl, e, -10, 10)][0] if dl and near(dl, e, -10, 10) else 0) + (dc[near(dc, e, -10, 10)][0] if dc and near(dc, e, -10, 10) else 0)
            r["net"] = c >= d
        k1 = near(dr, e, -10, 10); k0 = near(dr, e - dt.timedelta(days=365), -10, 10)
        if k1 is not None and k0 is not None and dr[k0][0] > 0:
            a1 = dr[k1][0] + (drn[near(drn, e, -10, 10)][0] if drn and near(drn, e, -10, 10) else 0)
            a0 = dr[k0][0] + (drn[near(drn, e - dt.timedelta(days=365), -10, 10)][0] if drn and near(drn, e - dt.timedelta(days=365), -10, 10) else 0)
            r["dr"] = (a1 / a0 - 1) * 100 if a0 > 0 else None
        out.append(r)
    return out
res = {"A": [], "B": []}; done = 0; nofin = 0
U = univ(); random.seed(31); tick = [t for t in random.sample(U, 1500) if t in cikmap][:800]
for t in tick:
    try:
        r = requests.get("https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json" % cikmap[t], headers=UA, timeout=40)
        if r.status_code != 200: nofin += 1; continue
        fl = build(r.json()["facts"]); time.sleep(0.12)
        if len(fl) < 6: nofin += 1; continue
        d = load(t)
        if len(d) < 400: continue
    except Exception as ex: continue
    done += 1
    o = d["Open"].values; c = d["Close"].values; idx = d.index; n = len(c); sc = pd.Series(c)
    m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values
    fd = np.array([x["f"] for x in fl], dtype="datetime64[D]"); order = np.argsort(fd); fd = fd[order]; fl = [fl[i] for i in order]
    def q_at(day):
        k = np.searchsorted(fd, np.datetime64(day.date()), side="right") - 1
        return fl[k] if k >= 0 and (day.date() - D(str(fd[k]))).days < 200 else None
    for mode in ("A", "B"):
        i = 225
        while i < n - 2:
            sl = (m20[i] / m20[i-5] - 1) * 100
            if sl >= 1 and (m20[i-1] / m20[i-6] - 1) * 100 < 1 and c[i] > m200[i] and m200[i] > m200[i-20]:
                q = q_at(idx[i]); ent = o[i+1] * (1 + FEE)
                if mode == "A":
                    j = i + 1
                    while j < n - 1 and (m20[j] / m20[j-5] - 1) * 100 >= 0: j += 1
                    if j >= n - 1: break
                    res["A"].append((o[j+1] * (1 - FEE) / ent - 1, j + 1 - i, q)); i = j
                else:
                    if i + 1 + H >= n: break
                    res["B"].append((o[i+1+H] * (1 - FEE) / ent - 1, H, q)); i += H
            else: i += 1
print("종목 %d개 (재무 없음 %d개 제외)" % (done, nofin))
def stat(name, rows):
    a = np.array([x[0] for x in rows])
    if len(a) < 20: print("   %-34s n=%d (표본 부족)" % (name, len(a))); return
    cl = np.clip(a, *np.percentile(a, [1, 99]))
    print("   %-34s n=%5d 승률 %4.1f%% 평균 %6.2f%% 중앙 %6.2f%%" % (name, len(a), (a > 0).mean() * 100, cl.mean() * 100, np.median(a) * 100))
G = lambda q: q["g"] >= 20
F = lambda q: q["fcf"] is not None and q["fcf"] > 0
N = lambda q: q["net"] is True
R = lambda q: q["dr"] is not None and q["dr"] >= 15
M = lambda q: q["gm"] is not None and q["gm"] >= 50
for m, nm in (("A", "현재 방식(20선 기울기<0 매도)"), ("B", "6개월 고정 보유")):
    Rr = [x for x in res[m] if x[2]]; print("\n▶ " + nm)
    stat("전체(재무 확인 가능)", Rr)
    stat("성장20%+", [x for x in Rr if G(x[2])])
    stat("성장20%+ & FCF흑자", [x for x in Rr if G(x[2]) and F(x[2])])
    stat("성장20%+ & FCF흑자 & 순현금", [x for x in Rr if G(x[2]) and F(x[2]) and N(x[2])])
    stat("성장20%+ & FCF흑자 & 순현금 & 선수금증가", [x for x in Rr if G(x[2]) and F(x[2]) and N(x[2]) and R(x[2])])
    stat("성장20%+ & 선수금증가15%+", [x for x in Rr if G(x[2]) and R(x[2])])
    stat("FCF흑자 & 순현금 (성장 무관)", [x for x in Rr if F(x[2]) and N(x[2])])
    stat("성장20%+ & 적자(FCF<=0)", [x for x in Rr if G(x[2]) and x[2]["fcf"] is not None and x[2]["fcf"] <= 0])
    stat("성장20% 미만", [x for x in Rr if not G(x[2])])
    for k in range(0, 5):
        stat("충족 개수 %d (성장·FCF·순현금·선수금)" % k, [x for x in Rr if sum([G(x[2]), F(x[2]), N(x[2]), R(x[2])]) == k])
