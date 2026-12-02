# snap.js 가 stdin 으로 [{url}] 를 주면, 야후 차트 주소를 yfinance 로 받아
# 야후 응답과 같은 모양의 JSON 으로 만들어 [{code,text}] 를 stdout 으로 돌려줌.
import sys, json, time, math
from urllib.parse import urlparse, parse_qs, unquote
from concurrent.futures import ThreadPoolExecutor
import yfinance as yf


def clean(v):
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except Exception:
        return None


def one(url):
    u = urlparse(url)
    sym = unquote(u.path.split("/chart/")[-1])
    q = parse_qs(u.query)
    rng = (q.get("range") or ["1y"])[0]
    itv = (q.get("interval") or ["1d"])[0]
    last = ""
    for a in range(4):
        try:
            t = yf.Ticker(sym)
            d = t.history(period=rng, interval=itv, auto_adjust=False, actions=True)
            if d is None or len(d) == 0:
                last = "빈 응답"
                time.sleep(1.5 * (a + 1))
                continue
            try:
                meta = dict(t.get_history_metadata() or {})
            except Exception:
                meta = {}
            ts = [int(i.timestamp()) for i in d.index]
            qd = {k.lower(): [clean(v) for v in d[k].values] for k in ("Open", "High", "Low", "Close", "Volume")}
            ac = d["Adj Close"].tolist() if "Adj Close" in d.columns else d["Close"].tolist()
            name = meta.get("shortName") or meta.get("longName") or sym
            res = {
                "meta": {"symbol": sym, "shortName": name, "longName": meta.get("longName") or name,
                         "regularMarketPrice": clean(d["Close"].values[-1]), "dataGranularity": itv},
                "timestamp": ts,
                "indicators": {"quote": [qd], "adjclose": [{"adjclose": [clean(v) for v in ac]}]},
            }
            if "Dividends" in d.columns:
                dv = {str(ts[i]): {"amount": float(x), "date": ts[i]}
                      for i, x in enumerate(d["Dividends"].values) if x and float(x) > 0}
                if dv:
                    res["events"] = {"dividends": dv}
            return {"code": 200, "text": json.dumps({"chart": {"result": [res], "error": None}}, separators=(",", ":"))}
        except Exception as e:
            last = type(e).__name__ + ": " + str(e)[:100]
            time.sleep(2 * (a + 1))
    sys.stderr.write("실패: %s %s\n" % (sym, last))
    return {"code": 0, "text": ""}


reqs = json.loads(sys.stdin.read() or "[]")
with ThreadPoolExecutor(max_workers=3) as ex:
    out = list(ex.map(lambda r: one(r["url"]), reqs))
sys.stdout.write(json.dumps(out))
