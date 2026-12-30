# 장외 가격: 종목마다 1건(지금 방식) vs 여러 종목 묶음(spark·quote)이 같은 값을 주는지 비교. 구글 호출 없음
import json, time, urllib.request, urllib.parse, http.cookiejar, sys
sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
jar = http.cookiejar.CookieJar(); op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar)); op.addheaders = [("User-Agent", UA)]
def get(u):
    try: return op.open(u, timeout=20).read().decode()
    except urllib.error.HTTPError as e: return "HTTP %d %s" % (e.code, e.read()[:150])
S = "NVDA TSLA AAPL MSFT AMZN GOOGL META AVGO AMD MU PLTR SNOW NET PANW CRWD COIN MSTR HOOD SOFI IONQ QQQ SPY SOXL TQQQ SGOV BRK-B TSM ASML KTOS GTLB 005930.KS 418670.KS 0102A0.KS 459580.KS 000660.KS BTC-USD ETH-USD ELF VRSN CME".split()
def last(res):
    c = res["indicators"]["quote"][0].get("close") or []; t = res.get("timestamp") or []
    for k in range(len(c) - 1, -1, -1):
        if c[k] is not None: return c[k], t[k]
def j(x):
    try: return json.loads(x)
    except Exception: print("   응답 이상:", x[:160]); return None
for rnd in range(2):
    print("\n##### %d번째" % (rnd + 1), time.strftime("%H:%M:%S UTC", time.gmtime())); A, meta = {}, {}
    for s in S:
        d = j(get("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1d&interval=1m&includePrePost=true" % s))
        if d and d["chart"]["result"]: r = d["chart"]["result"][0]; A[s] = (last(r), r["meta"].get("regularMarketPrice"), r["meta"].get("fulldayPrice")); meta[s] = r["meta"]
    if rnd == 0: print("chart meta:", sorted(meta["NVDA"]))
    B = {}
    for i in range(0, len(S), 20):
        x = get("https://query1.finance.yahoo.com/v7/finance/spark?symbols=%s&range=1d&interval=1m&includePrePost=true" % ",".join(S[i:i+20])); d = j(x)
        for q in (((d or {}).get("spark") or {}).get("result") or []):
            r = q["response"][0]; B[q["symbol"]] = (last(r), r["meta"].get("regularMarketPrice"), r["meta"].get("fulldayPrice"))
            if rnd == 0 and q["symbol"] == "NVDA": print("spark meta:", sorted(r["meta"]), "크기", len(x))
    x = get("https://query1.finance.yahoo.com/v7/finance/spark?symbols=%s&range=1d&interval=1m&includePrePost=true" % ",".join(S)); print("40개 한 번에:", x[:120].replace("\n", " "))
    get("https://fc.yahoo.com"); cr = get("https://query2.finance.yahoo.com/v1/test/getcrumb"); C = {}
    d = j(get("https://query2.finance.yahoo.com/v7/finance/quote?symbols=%s&overnightPrice=true&crumb=%s" % (",".join(S), urllib.parse.quote(cr)))); Q = {q["symbol"]: q for q in ((d or {}).get("quoteResponse") or {}).get("result", [])}
    if rnd == 0 and "NVDA" in Q: print("quote:", {k: v for k, v in Q["NVDA"].items() if "arket" in k or "vernight" in k or "ullday" in k})
    n = m = 0
    for s in S:
        a, b, q = A.get(s), B.get(s), Q.get(s, {}); n += 1
        same = a and b and a[0] and b[0] and abs(b[0][0] / a[0][0] - 1) < .002 and a[1] == b[1]; m += bool(same)
        f = lambda z: "없음" if not z or not z[0] else "%.4f @%s 정규 %s 종일 %s" % (z[0][0], time.strftime("%H:%M", time.gmtime(z[0][1])), z[1], z[2])
        print("  %-10s %s | 지금: %s | spark: %s | quote: pre %s post %s reg %s %s" % (s, "같음" if same else "다름", f(a), f(b), q.get("preMarketPrice"), q.get("postMarketPrice"), q.get("regularMarketPrice"), q.get("marketState")))
    print("같은 종목 %d / %d" % (m, n)); time.sleep(20)
