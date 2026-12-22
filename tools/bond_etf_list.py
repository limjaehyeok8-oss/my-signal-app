# 국내 채권·머니마켓 ETF 목록: 네이버 ETF 목록에서 이름으로 고르고, 야후에서 가격이 나오는 것만 1년·3개월 수익률·200일선 대비·최대낙폭 표시
import json, urllib.request, yfinance as yf, warnings, re
warnings.filterwarnings("ignore")
req = urllib.request.Request("https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc", headers={"User-Agent": "Mozilla/5.0"})
items = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("euc-kr", "ignore"))["result"]["etfItemList"]
KEY = re.compile(r"국고채|국채|회사채|머니마켓|단기채|단기금융채|통안채|CD금리|종합채권|채권|KOFR|금리")
BAD = re.compile(r"레버리지|인버스|선물|커버드콜|혼합|미국|글로벌|합성|달러|엔|채권혼합|배당|리츠|금현물|은|원유|주식")
sel = [x for x in items if KEY.search(x["itemname"]) and not BAD.search(x["itemname"]) and x.get("amonut", 0) >= 0]
print("후보", len(sel))
rows = []
for x in sel:
    c = x["itemcode"]
    try:
        h = yf.Ticker(c + ".KS").history(period="14mo", auto_adjust=True)
        if h is None or len(h) < 120: continue
        cl = h["Close"]; px = cl.iloc[-1]
        r1 = (px / cl.iloc[-252] - 1) * 100 if len(cl) > 252 else None
        r3 = (px / cl.iloc[-63] - 1) * 100
        m200 = cl.tail(200).mean(); g = (px / m200 - 1) * 100
        dd = ((cl / cl.cummax()) - 1).min() * 100
        rows.append((c, x["itemname"], x.get("marketSum", 0), x.get("amonut", 0), r1, r3, g, dd))
    except Exception: pass
rows.sort(key=lambda r: -(r[2] or 0))
print("코드 | 이름 | 시총(억) | 거래대금(백만) | 1년% | 3개월% | 200일선대비% | 최대낙폭%")
for r in rows:
    print("%s | %s | %s | %s | %s | %.1f | %.1f | %.1f" % (r[0], r[1], r[2], r[3], ("%.1f" % r[4]) if r[4] is not None else "-", r[5], r[6], r[7]))
