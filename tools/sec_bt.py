# 실적이 좋은 종목(매출 성장 20%+, 총이익률 50%+)만 후보로 했을 때 20선 기울기 첫 돌파 매수 성적 (정보 제공용)
# 재무는 SEC EDGAR 공시(제출일 기준)로 '그날 알 수 있었던' 최신 분기만 사용. 상승추세(종가>200선·200선 우상향)에서만, 다음날 시가, 수수료 0.25%씩
# A: 현재 봇 매도(20선 기울기<0) · B: 6개월(126거래일) 고정 보유. 상장폐지 종목이 빠져 있어 실제보다 좋게 나올 수 있음
import requests, json, time, datetime as dt, random, warnings, urllib.request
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
def D(s): return dt.date.fromisoformat(s)
def quarters(facts, tags):
    best = []
    for tag in tags:
        e = facts.get("us-gaap", {}).get(tag)
        if not e: continue
        rows = {}
        for x in e.get("units", {}).get("USD", []):
            if "start" not in x or x.get("form") not in ("10-Q", "10-K", "10-K/A", "10-Q/A"): continue
            s, en = D(x["start"]), D(x["end"]); du = (en - s).days
            rows.setdefault((s, en), (x["val"], D(x["filed"]), du))
        q = {}; an = []
        for (s, en), (v, f, du) in rows.items():
            if 80 <= du <= 100: q[en] = (v, f)
            elif 350 <= du <= 380: an.append((en, v, f))
        for en, v, f in an:                                     # 4분기 = 연간 - (1~3분기)
            if en in q: continue
            ps = [q[k][0] for k in q if 50 < (en - k).days < 300]
            ps = sorted([(k, q[k][0]) for k in q if 50 < (en - k).days < 300])
            if len(ps) == 3: q[en] = (v - sum(p[1] for p in ps), f)
        if len(q) > len(best): best = [(k, q[k][0], q[k][1]) for k in sorted(q)]
    return best
def flags(rev, gp):
    # rev, gp: [(end, val, filed)] -> 날짜별로 (성장>=20, 총이익률>=50) 계산용 시계열: [(filed, g, gm)]
    out = []; rd = {e: (v, f) for e, v, f in rev}; gd = {e: (v, f) for e, v, f in gp}
    for e, v, f in rev:
        prev = [k for k in rd if 340 <= (e - k).days <= 390]
        if not prev or rd[prev[0]][0] <= 0: continue
        g = (v / rd[prev[0]][0] - 1) * 100; gm = None
        if e in gd and v > 0: gm = gd[e][0] / v * 100
        out.append((max(f, gd[e][1]) if e in gd else f, g, gm))
    return sorted(out)
REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"]
def load(t):
    d = yf.download(t, start="2012-01-01", auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    return d[["Open", "Close"]].dropna()
res = {"A": [], "B": []}; done = 0; nofin = 0
U = univ(); random.seed(21); tick = [t for t in random.sample(U, 900) if t in cikmap][:450]
for t in tick:
    try:
        r = requests.get("https://data.sec.gov/api/xbrl/companyfacts/CIK%010d.json" % cikmap[t], headers=UA, timeout=40)
        if r.status_code != 200: nofin += 1; continue
        facts = r.json()["facts"]; time.sleep(0.15)
        rev = quarters(facts, REV); gp = quarters(facts, ["GrossProfit"])
        fl = flags(rev, gp)
        if len(fl) < 6: nofin += 1; continue
        d = load(t)
        if len(d) < 400: continue
    except Exception as ex: continue
    done += 1
    o = d["Open"].values; c = d["Close"].values; idx = d.index; n = len(c); sc = pd.Series(c)
    m20 = sc.rolling(20).mean().values; m200 = sc.rolling(200).mean().values
    fd = [x[0] for x in fl]
    def q_at(day):
        k = np.searchsorted(np.array(fd, dtype="datetime64[D]"), np.datetime64(day.date()), side="right") - 1
        return fl[k] if k >= 0 and (day.date() - fl[k][0]).days < 200 else None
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
    if len(a) < 20: print("   %-24s n=%d (표본 부족)" % (name, len(a))); return
    cl = np.clip(a, *np.percentile(a, [1, 99]))
    print("   %-24s n=%5d 승률 %4.1f%% 평균 %6.2f%% 중앙 %6.2f%% 보유 %5.1f일" % (name, len(a), (a > 0).mean() * 100, cl.mean() * 100, np.median(a) * 100, np.mean([x[1] for x in rows])))
for m, nm in (("A", "현재 방식(20선 기울기<0 매도)"), ("B", "6개월 고정 보유")):
    R = res[m]; print("\n▶ " + nm)
    stat("전체(재무 확인 가능)", [x for x in R if x[2]])
    stat("매출성장 20%+", [x for x in R if x[2] and x[2][1] >= 20])
    stat("매출성장 20%+ & 총이익률 50%+", [x for x in R if x[2] and x[2][1] >= 20 and x[2][2] is not None and x[2][2] >= 50])
    stat("매출성장 30%+", [x for x in R if x[2] and x[2][1] >= 30])
    stat("매출성장 20% 미만", [x for x in R if x[2] and x[2][1] < 20])
    stat("총이익률 50% 미만/모름", [x for x in R if x[2] and (x[2][2] is None or x[2][2] < 50)])
