# 비교 실험용: 종목별 야후 차트 JSON(일봉 2년·주봉 10년)을 야후 응답과 같은 모양으로 만들어 로그에 base64로 출력
import yfinance as yf, json, base64, gzip, sys
def mk(t, period, interval, gran):
    d = yf.download(t, period=period, interval=interval, auto_adjust=False, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    d = d.dropna()
    ts = [int(i.timestamp()) for i in d.index]
    q = {k.lower(): [float(v) for v in d[k].values] for k in ("Open", "High", "Low", "Close", "Volume")}
    return {"chart": {"result": [{"meta": {"dataGranularity": gran, "regularMarketPrice": q["close"][-1], "shortName": t}, "timestamp": ts, "indicators": {"quote": [q], "adjclose": [{"adjclose": q["close"]}]}}]}}
for t in ["AAPL", "TSLA", "RBLX"]:
    for tag, (p, i, g) in {"d": ("2y", "1d", "1d"), "w": ("10y", "1wk", "1wk")}.items():
        j = json.dumps(mk(t, p, i, g), separators=(",", ":"))
        print("DUMP|%s|%s|%s" % (t, tag, base64.b64encode(gzip.compress(j.encode())).decode()))
