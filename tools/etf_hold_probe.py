# 한국 ETF 구성종목(상위 비중) 데이터를 어디서 받을 수 있는지 확인
import json, urllib.request, yfinance as yf
H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=20); return r.status, r.read().decode("utf-8", "ignore")
    except Exception as e: return "ERR", str(e)[:150]
for code in ["069500", "0102A0", "365780"]:
    print("=====", code)
    for u in ["https://m.stock.naver.com/api/stock/%s/etfAnalysis" % code, "https://api.stock.naver.com/etf/%s/basic" % code, "https://api.stock.naver.com/etf/%s/portfolio" % code, "https://m.stock.naver.com/api/etf/%s/portfolio" % code, "https://finance.naver.com/api/sise/etfItemList.nhn"]:
        s, b = get(u); print(u, s, len(b)); print("   ", b[:400].replace("\n", " "))
    try:
        t = yf.Ticker(code + ".KS"); fd = t.funds_data; th = fd.top_holdings; print("yahoo top_holdings:", None if th is None else th.head(12).to_string())
    except Exception as e: print("yahoo err", str(e)[:150])
