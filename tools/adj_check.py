import yfinance as yf
t = yf.Ticker("365780.KS")
d = yf.download("365780.KS", period="1mo", interval="1d", auto_adjust=False, progress=False)
print(d.tail(8).to_string())
try: print("분배/배당:", t.dividends.tail(5).to_string())
except Exception as e: print("배당 조회 실패", e)
