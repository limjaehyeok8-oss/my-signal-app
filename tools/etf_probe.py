import urllib.request
H={"User-Agent":"Mozilla/5.0","Referer":"https://m.stock.naver.com/"}
def g(u):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20); b=r.read()
        for enc in ("utf-8","euc-kr"):
            try: return r.status,b.decode(enc)
            except Exception: pass
        return r.status,b.decode("utf-8","ignore")
    except Exception as e: return "ERR",str(e)[:150]
for c in ["0038A0","418670"]:
    for u in ["https://api.stock.naver.com/etf/%s/analysis"%c,
              "https://api.stock.naver.com/etf/%s/basic"%c,
              "https://m.stock.naver.com/api/etf/%s/analysis"%c,
              "https://m.stock.naver.com/api/stock/%s/etfAnalysis"%c,
              "https://navercomp.wisereport.co.kr/v2/ETF/Index.aspx?cmp_cd=%s"%c,
              "https://finance.naver.com/item/main.naver?code=%s"%c]:
        s,t=g(u); print("==",u,s,len(t)); print(t[:500].replace("\n"," "))
