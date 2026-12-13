# 네이버 금융의 한국 상장 ETF 전체 목록에서 주제(로봇·소프트웨어·보안 등)로 찾기
import requests, re, json
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.naver.com/"}
r = requests.get("https://finance.naver.com/api/sise/etfItemList.nhn", params={"etfType": 0, "targetColumn": "market_sum", "sortOrder": "desc"}, headers=H, timeout=30)
print("상태", r.status_code, "길이", len(r.text))
try: items = r.json()["result"]["etfItemList"]
except Exception as e:
    print("파싱 실패", repr(e), r.text[:300]); items = []
print("전체 ETF", len(items))
TH = re.compile(r"소프트웨어|SaaS|로봇|로보|휴머노이드|피지컬|보안|사이버|클라우드|에이전트|AI|팔란티어|자율주행|드론|우주|양자")
print("코드 | 이름 | 현재가 | 3개월% | 거래량 | 시총(억) | 거래대금추정(억)")
for it in items:
    n = it.get("itemname", "")
    if TH.search(n):
        px = it.get("nowVal") or 0; q = it.get("quant") or 0
        print("%s | %s | %s | %s | %s | %s | %.1f" % (it.get("itemcode"), n, px, it.get("threeMonthEarnRate"), q, it.get("marketSum"), px * q / 1e8))
