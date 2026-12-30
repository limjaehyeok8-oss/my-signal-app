# 업종별 대표 종목의 오늘 등락·시가총액을 러너에서 받아 data/heatsec.json 으로 저장 (업종을 누르면 뜨는 히트맵용). 구글 호출 0
# 종목 목록은 gs/Watch.gs SECTOR_STOCKS 그대로. 시총은 하루 한 번만 새로 받고, 그 사이에는 저장해 둔 값을 씀
import json, os, re, time, datetime
from concurrent.futures import ThreadPoolExecutor
import yfinance as yf
OUT = "data/heatsec.json"

def lists():
    s = open("gs/Watch.gs", encoding="utf-8").read(); m = re.search(r"var SECTOR_STOCKS = \{([\s\S]*?)\n\};", s).group(1)
    return {k: list(dict.fromkeys(v.split())) for k, v in re.findall(r'([A-Z]+): "([^"]+)"', m)}

def cap(s):
    for _ in range(2):
        try:
            v = yf.Ticker(s).info.get("marketCap")
            if v and v > 0: return round(v / 1e9, 3)
        except Exception: time.sleep(1)
    return None

def main():
    sec = lists(); L = sorted({s for v in sec.values() for s in v}); print("업종", len(sec), "종목", len(L)); old = {}
    try: old = json.load(open(OUT, encoding="utf-8"))
    except Exception: pass
    caps = {s: v[1] for s, v in old.get("q", {}).items()}; now = int(time.time()); fresh = now - old.get("capTs", 0) < 20 * 3600
    need = [s for s in L if s not in caps] if fresh else L
    with ThreadPoolExecutor(4) as p: got = {s: v for s, v in zip(need, p.map(cap, need)) if v}
    caps.update(got); print("시총 새로 받음", len(got), "/", len(need))
    df = yf.download(L, period="5d", interval="1d", auto_adjust=False, group_by="ticker", threads=True, progress=False); q = {}; miss = []
    for s in L:
        try:
            c = df[s]["Close"].dropna().values.astype(float)
            if len(c) >= 2 and s in caps: q[s] = [round(float((c[-1] / c[-2] - 1) * 100), 2), caps[s]]
            else: miss.append(s)
        except Exception: miss.append(s)
    print("빠진 종목", miss)
    if len(q) < len(L) * 0.6: raise SystemExit("종목이 너무 적음: %d" % len(q))
    at = (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime("%m/%d %H:%M")
    json.dump({"ok": True, "at": at, "ts": now, "capTs": old.get("capTs", 0) if fresh and old else now, "sec": sec, "q": q}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("저장:", len(q), "종목", os.path.getsize(OUT), "바이트")
if __name__ == "__main__": main()
