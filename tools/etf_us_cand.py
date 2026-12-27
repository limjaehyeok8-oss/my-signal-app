# 미국 주식을 담는 한국 ETF 중, 앱 목록(KR_ETFS)에 아직 없는 것 (시가총액 순)
import re, json, urllib.request
src = open("gs/KrEtf.gs", encoding="utf8").read()
have = set(re.findall(r'\["(\w{6})",', src))
r = urllib.request.urlopen(urllib.request.Request("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("euc-kr", "ignore")
items = json.loads(r)["result"]["etfItemList"]
print("전체 ETF", len(items), "· 앱 목록", len(have))
cand = [x for x in items if x["etfTabCode"] == 4 and x["itemcode"] not in have and re.search(r"미국|나스닥|S&P|NASDAQ|다우|필라델피아|반도체TOP|빅테크|테슬라|엔비디아|애플|마이크로소프트|구글|알파벳|아마존|팔란티어|브로드컴|AI", x["itemname"])]
cand.sort(key=lambda x: -x["marketSum"])
for x in cand[:60]: print("%s %-40s 시총 %6d억 3개월 %6.1f%% 거래량 %d" % (x["itemcode"], x["itemname"], x["marketSum"], x["threeMonthEarnRate"] or 0, x["quant"]))
