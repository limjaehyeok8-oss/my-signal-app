# 미국 주식 커버드콜 한국 ETF: 앱 목록에 없는 것 중 추세(200일선 위·3개월·1년)와 분배율 확인
import re, json, urllib.request, warnings, yfinance as yf, pandas as pd
warnings.filterwarnings("ignore")
src = open("gs/KrEtf.gs", encoding="utf8").read()
have = set(re.findall(r'\["(\w{6})",', src))
r = urllib.request.urlopen(urllib.request.Request("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("euc-kr", "ignore")
items = json.loads(r)["result"]["etfItemList"]
cc = [x for x in items if re.search(r"커버드콜|프리미엄|옵션", x["itemname"]) and re.search(r"미국|나스닥|S&P|다우|테크|AI|빅테크|엔비디아|테슬라|팔란티어|반도체|배당", x["itemname"])]
cc.sort(key=lambda x: -x["marketSum"])
print("커버드콜 후보 %d개 (앱 목록에 있음: %d)" % (len(cc), sum(1 for x in cc if x["itemcode"] in have)))
rows = []
for x in cc[:60]:
    code = x["itemcode"]
    try:
        d = yf.download(code + ".KS", start="2023-06-01", auto_adjust=False, progress=False)
        d.columns = [a[0] if isinstance(a, tuple) else a for a in d.columns]; c = d["Close"].dropna()
        n = len(c)
        if n < 120: rows.append((code, x["itemname"], x["marketSum"], n, None, None, None, None, code in have)); continue
        m200 = c.rolling(200).mean().iloc[-1] if n >= 200 else None
        rows.append((code, x["itemname"], x["marketSum"], n, (c.iloc[-1] / m200 - 1) * 100 if m200 else None, (c.iloc[-1] / c.iloc[-64] - 1) * 100, (c.iloc[-1] / c.iloc[-251] - 1) * 100 if n > 251 else None, (c.iloc[-1] / c.max() - 1) * 100, code in have))
    except Exception as e: pass
f = lambda v: "   -  " if v is None else "%+6.1f" % v
print("코드    이름                                  시총(억) 거래일 200일선대비 3개월 1년  고점대비  앱목록")
for q in rows: print("%s %-36s %7d %4d  %s %s %s %s  %s" % (q[0], q[1][:34], q[2], q[3], f(q[4]), f(q[5]), f(q[6]), f(q[7]), "있음" if q[8] else ""))
