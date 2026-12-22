# 애매한 ETF: 한국(KR) 비중에서 현금·기타·파생을 뺀 값(= 한국 주식·ETF 추정)
import urllib.request,json,time
H={"User-Agent":"Mozilla/5.0","Referer":"https://m.stock.naver.com/"}
for c in "0186L0 453640 483290 0008S0 490600 482730 0144L0 0127P0 491620 0007G0 491010 441640 426030 0241D0 0236J0 0180V0 487230 0181B0 440910 486290 476550 438080 0019K0 457480 414270 473640 453850 304660 441680 480020 480040 409820 418660 390390".split():
    try:
        d=json.loads(urllib.request.urlopen(urllib.request.Request("https://m.stock.naver.com/api/stock/%s/etfAnalysis"%c,headers=H),timeout=20).read().decode("utf-8"))
        cp={x["detailTypeCode"]:x["weight"] for x in d["countryPortfolioList"]}
        ap={x["detailTypeCode"]:x["weight"] for x in d["assetPortfolioList"]}
        sp={x["detailTypeCode"]:x["weight"] for x in d["sectorPortfolioList"]}
        cash=ap.get("CASH",0)+ap.get("OTHERS",0)+ap.get("DERIVATIVES",0)
        print("%s|%s|KR %s|현금·기타·파생 %.1f|분류불명 %s|한국 주식 추정 %.1f|채권 %s"%(c,d["itemName"],cp.get("KR"),cash,sp.get("UNCLASSIFIED"),cp.get("KR",0)-cash,ap.get("BOND")))
    except Exception as e: print(c,"ERR",e)
    time.sleep(0.15)
