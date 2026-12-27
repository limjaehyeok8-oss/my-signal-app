# 커버드콜 ETF: 가격만 vs 분배금 포함(총수익) 비교 — 상장 이후, 1년, 3개월
import re, json, urllib.request, warnings, yfinance as yf
warnings.filterwarnings("ignore")
r = urllib.request.urlopen(urllib.request.Request("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read().decode("euc-kr", "ignore")
items = json.loads(r)["result"]["etfItemList"]
cc = [x for x in items if re.search(r"커버드콜", x["itemname"]) and re.search(r"미국|나스닥|S&P|다우|테크|AI|빅테크|배당", x["itemname"])]
cc.sort(key=lambda x: -x["marketSum"])
print("이름                                   상장후(가격) 상장후(분배금포함) 1년(가격) 1년(분배금포함) 3개월(가격) 3개월(분배금포함) 200일선(분배금포함)대비")
for x in cc[:28]:
    c = x["itemcode"]
    try:
        p = yf.download(c + ".KS", start="2023-06-01", auto_adjust=False, progress=False); t = yf.download(c + ".KS", start="2023-06-01", auto_adjust=True, progress=False)
        p.columns = [a[0] if isinstance(a, tuple) else a for a in p.columns]; t.columns = [a[0] if isinstance(a, tuple) else a for a in t.columns]
        p = p["Close"].dropna(); t = t["Close"].dropna(); n = len(t)
        if n < 130: continue
        f = lambda s, k: (s.iloc[-1] / s.iloc[-1 - k] - 1) * 100 if n > k else float("nan")
        m2 = t.rolling(200).mean().iloc[-1]
        print("%-36s %8.1f%% %10.1f%% %8.1f%% %10.1f%% %8.1f%% %10.1f%% %8.1f%%" % (x["itemname"][:34], (p.iloc[-1] / p.iloc[0] - 1) * 100, (t.iloc[-1] / t.iloc[0] - 1) * 100, f(p, 250), f(t, 250), f(p, 63), f(t, 63), (t.iloc[-1] / m2 - 1) * 100 if m2 == m2 else float("nan")))
    except Exception: pass
