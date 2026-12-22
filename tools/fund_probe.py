# 야후 재무 시계열 API로 SAIL·NTSK 같은 종목의 분기 재무 항목이 실제로 오는지 확인 (서버에서 쓸 주소와 항목 이름 점검용)
import requests, json, time
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
s = requests.Session(); s.headers["User-Agent"] = UA
s.get("https://fc.yahoo.com", timeout=20)
crumb = s.get("https://query2.finance.yahoo.com/v1/test/getcrumb", timeout=20).text
print("crumb ok:", bool(crumb) and len(crumb) < 40)
TYPES = ["TotalRevenue", "GrossProfit", "OperatingIncome", "NetIncome", "FreeCashFlow", "CurrentDeferredRevenue", "NonCurrentDeferredRevenue", "TotalDebt", "LongTermDebt", "CashAndCashEquivalents", "CashCashEquivalentsAndShortTermInvestments", "OrdinaryShareNumber", "StockBasedCompensation", "TotalAssets"]
for sym in ["NTSK", "SAIL", "CRWD", "PANW", "FTNT"]:
    q = ",".join("quarterly" + t for t in TYPES)
    u = "https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/%s?type=%s&period1=1577836800&period2=%d&crumb=%s" % (sym, q, int(time.time()), crumb)
    r = s.get(u, timeout=30); print("\n==", sym, r.status_code)
    try:
        res = r.json()["timeseries"]["result"]
    except Exception as e:
        print("실패", r.text[:200]); continue
    for it in res:
        k = it["meta"]["type"][0]
        vals = it.get(k)
        if not vals: print("  %-48s (없음)" % k); continue
        last = [(v["asOfDate"], v["reportedValue"]["raw"]) for v in vals if v]
        print("  %-48s n=%2d 최근 %s" % (k, len(last), last[-3:]))
