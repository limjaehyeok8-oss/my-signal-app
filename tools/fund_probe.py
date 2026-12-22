# 매출 항목 이름 점검 + financialData 모듈 점검
import requests, json, time
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
s = requests.Session(); s.headers["User-Agent"] = UA
s.get("https://fc.yahoo.com", timeout=20)
crumb = s.get("https://query2.finance.yahoo.com/v1/test/getcrumb", timeout=20).text
for sym in ["NTSK", "SAIL", "CRWD"]:
    q = ",".join("quarterly" + t for t in ["OperatingRevenue", "TotalRevenue", "Revenue", "CostOfRevenue", "SalesRevenue"]) + ",trailingTotalRevenue,trailingOperatingRevenue"
    u = "https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/%s?type=%s&period1=1577836800&period2=%d&crumb=%s" % (sym, q, int(time.time()), crumb)
    r = s.get(u, timeout=30); print("\n==", sym, "ts", r.status_code)
    for it in r.json()["timeseries"]["result"]:
        k = it["meta"]["type"][0]; vals = it.get(k)
        print("  %-36s %s" % (k, [(v["asOfDate"], v["reportedValue"]["raw"]) for v in vals][-5:] if vals else "(없음)"))
    u = "https://query2.finance.yahoo.com/v10/finance/quoteSummary/%s?modules=financialData&crumb=%s" % (sym, crumb)
    r = s.get(u, timeout=30); print("  financialData", r.status_code)
    try:
        fd = r.json()["quoteSummary"]["result"][0]["financialData"]
        print("  ", {k: (v.get("raw") if isinstance(v, dict) else v) for k, v in fd.items() if k in ("revenueGrowth", "grossMargins", "operatingMargins", "profitMargins", "freeCashflow", "totalRevenue", "totalCash", "totalDebt", "earningsGrowth")})
    except Exception as e: print("  실패", r.text[:150])
