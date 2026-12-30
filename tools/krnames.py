# 한국 종목·ETF 이름표 (코드 → 한글 이름). 앱이 005930.KS 대신 '삼성전자'로 보여주는 데 씀. 구글 호출 0
import requests, json, re, time, datetime
H = {"User-Agent": "Mozilla/5.0"}
names = {}
try:
    src = open("gs/KrEtf.gs", encoding="utf-8").read()
    for c, n, g in re.findall(r'\["([0-9A-Z]{6})",\s*"([^"]+)",\s*"([^"]+)"\]', src): names[c] = n
except Exception as e: print("ETF 목록 못 읽음", e)
for mk in ("KOSPI", "KOSDAQ"):
    got = 0
    for pg in range(1, 40):
        try:
            r = requests.get("https://m.stock.naver.com/api/stocks/marketValue/%s?page=%d&pageSize=100" % (mk, pg), headers=H, timeout=20)
            if r.status_code != 200: print(mk, pg, "상태", r.status_code); break
            L = r.json().get("stocks", [])
            if not L: break
            for s in L:
                c = s.get("itemCode"); n = s.get("stockName")
                if c and n: names.setdefault(c, n); got += 1
        except Exception as e: print(mk, pg, "실패", repr(e)[:80]); break
        time.sleep(0.15)
    print(mk, "받은 종목", got)
try:                                                                          # ETF 전체 목록(네이버)
    r = requests.get("https://finance.naver.com/api/sise/etfItemList.nhn", headers=H, timeout=20)
    for x in r.json()["result"]["etfItemList"]: names.setdefault(x["itemcode"], x["itemname"])
except Exception as e: print("ETF 전체 목록 실패", repr(e)[:80])
print("이름 총", len(names))
if len(names) < 300: raise SystemExit("너무 적음")
json.dump({"at": (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%m/%d %H:%M"), "n": names}, open("data/krnames.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
