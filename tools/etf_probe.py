import urllib.request,re,json
H={"User-Agent":"Mozilla/5.0","Referer":"https://m.stock.naver.com/"}
def g(u):
    r=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=20); b=r.read()
    try: return b.decode("utf-8")
    except Exception: return b.decode("euc-kr","ignore")
t=g("https://m.stock.naver.com/api/stock/0038A0/etfAnalysis")
d=json.loads(t); print(list(d.keys()))
for k,v in d.items():
    if k!="etfSummary": print(k, str(v)[:400])
w=g("https://navercomp.wisereport.co.kr/v2/ETF/Index.aspx?cmp_cd=0038A0")
print(set(re.findall(r"[\w/\.]*(?:Json|json|ashx|aspx)[\w/\.\?=&]*",w)))
for u in ["https://navercomp.wisereport.co.kr/v2/ETF/Json/ETF_Portfolio.aspx?cmp_cd=0038A0","https://navercomp.wisereport.co.kr/v2/ETF/Index.aspx?cmp_cd=0038A0&cn=&menu=PDF"]:
    try: x=g(u); print("==",u,len(x)); print(x[:600])
    except Exception as e: print("ERR",u,e)
