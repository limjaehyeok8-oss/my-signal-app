# KR 비중이 1~30%인 ETF의 상위 10개 구성종목 이름 전체 출력 (한글 이름 = 한국 종목/현금/국내ETF)
import urllib.request,re,json,time
src=open("gs/KrEtf.gs",encoding="utf-8").read()
src=src[src.index("var KR_ETFS"):src.index("function _krEtfUsOnly") if "function _krEtfUsOnly" in src else len(src)]
rows=[];seen=set()
for c,n,g in re.findall(r'\["([0-9A-Z]{6})", "([^"]+)", "([^"]+)"\]',src):
    if c in seen or "채권·안전" in g: continue
    seen.add(c); rows.append((c,n,g))
H={"User-Agent":"Mozilla/5.0","Referer":"https://m.stock.naver.com/"}
for c,n,g in rows:
    try:
        d=json.loads(urllib.request.urlopen(urllib.request.Request("https://m.stock.naver.com/api/stock/%s/etfAnalysis"%c,headers=H),timeout=20).read().decode("utf-8"))
        cp={x["detailTypeCode"]:x["weight"] for x in d.get("countryPortfolioList",[])}
        kr=cp.get("KR",0)
        if not (0.9<=kr<=30): continue
        names=[x["itemName"] for x in d.get("etfTop10MajorConstituentAssets",[])]
        han=[x for x in names if re.search(r"[가-힣]",x)]
        print("%s|%s|KR %.1f|한글: %s|전체: %s"%(c,n,kr,",".join(han) or "없음",",".join(x[:12] for x in names)))
    except Exception as e: print(c,n,"ERR")
    time.sleep(0.15)
