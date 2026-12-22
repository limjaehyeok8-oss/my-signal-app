# 앱의 한국 ETF 목록 전체에 대해 네이버 국가별 비중을 읽어 한국(KR) 비중을 출력
import urllib.request,re,json,time
src=open("gs/KrEtf.gs",encoding="utf-8").read()
src=src[src.index("var KR_ETFS"):src.index("function _krEtfUsOnly") if "function _krEtfUsOnly" in src else len(src)]
rows=[];seen=set()
for c,n,g in re.findall(r'\["([0-9A-Z]{6})", "([^"]+)", "([^"]+)"\]',src):
    if c in seen: continue
    seen.add(c); rows.append((c,n,g))
H={"User-Agent":"Mozilla/5.0","Referer":"https://m.stock.naver.com/"}
print("코드|이름|묶음|KR|US|기타|자산(주식%)|상위종목")
for c,n,g in rows:
    try:
        d=json.loads(urllib.request.urlopen(urllib.request.Request("https://m.stock.naver.com/api/stock/%s/etfAnalysis"%c,headers=H),timeout=20).read().decode("utf-8"))
        cp={x["detailTypeCode"]:x["weight"] for x in d.get("countryPortfolioList",[])}
        ap={x["detailTypeCode"]:x["weight"] for x in d.get("assetPortfolioList",[])}
        top=",".join(x["itemName"][:14] for x in d.get("etfTop10MajorConstituentAssets",[])[:5])
        oth=sum(v for k,v in cp.items() if k not in("KR","US"))
        print("%s|%s|%s|%s|%s|%.1f|%s|%s"%(c,n,g,cp.get("KR","-"),cp.get("US","-"),oth,ap.get("EQUITY","-"),top))
    except Exception as e:
        print("%s|%s|%s|ERR %s"%(c,n,g,str(e)[:40]))
    time.sleep(0.15)
