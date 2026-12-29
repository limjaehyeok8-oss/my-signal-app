# 추천 스캔 종목 전체(+data/px_extra.txt)의 일봉(최근 160개)을 러너에서 받아 ch/<티커>.json 으로 저장. 구글이 막혔을 때 앱이 간단 차트로 보여줌. 구글 호출 0.
# 저장소 기록이 불어나지 않게 'snapdata' 가지에 매번 새로 덮어씀 (워크플로가 처리)
import json, os, sys, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yfinance as yf
import importlib.util
spec = importlib.util.spec_from_file_location("px_snap_u", os.path.join(os.path.dirname(os.path.abspath(__file__)), "px_snap.py"))
src = open(spec.origin, encoding="utf-8").read().replace("\nmain()\n", "\n")        # px_snap 의 종목 목록 함수만 빌려 씀
ns = {}; exec(compile(src, "px_snap", "exec"), ns)

def main():
    L = ns["universe"]()
    if "SPY" not in L: L.append("SPY")
    try:                                                                       # 한국 ETF(앱 한국 ETF 탭 종목)도 같이 저장
        for r in json.load(open("data/kretf.json", encoding="utf-8")).get("rows", []):
            if r.get("s") and r["s"] not in L: L.append(r["s"])
    except Exception as e: print("kretf 목록 못 읽음", e)
    os.makedirs("ch", exist_ok=True); ok = 0; N = 260
    for i in range(0, len(L), 100):
        part = L[i:i + 100]
        try: df = yf.download(part, period="2y", interval="1d", auto_adjust=False, group_by="ticker", threads=True, progress=False)
        except Exception as e: print("묶음 실패", i, e); continue
        for s in part:
            try:
                d = (df[s] if len(part) > 1 else df).dropna(subset=["Open", "High", "Low", "Close"])
                if len(d) < 30: continue
                d = d.tail(N); r = lambda a: [round(float(x), 2) for x in a]
                o = {"s": s, "t": [x.strftime("%y%m%d") for x in d.index], "o": r(d["Open"]), "h": r(d["High"]), "l": r(d["Low"]), "c": r(d["Close"])}
                json.dump(o, open("ch/%s.json" % s.replace("/", "_"), "w"), separators=(",", ":")); ok += 1
            except Exception: pass
    if ok < 0.5 * len(L): raise SystemExit("너무 적게 받음 %d/%d" % (ok, len(L)))
    json.dump({"at": (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%m/%d %H:%M"), "n": ok}, open("ch/_meta.json", "w"))
    print("저장:", ok, "/", len(L))
main()
