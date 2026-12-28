# 미국 시장 히트맵(대표 30종목) 등락률을 러너에서 받아 data/heat.json 으로 저장. 구글 호출 0. gs/Watch.gs getHeat 와 같은 계산(일봉 마지막 두 종가)
import json, re, time, datetime
import yfinance as yf

def syms():
    s = open("index.html", encoding="utf-8").read()
    m = re.search(r"const HEAT = \[([\s\S]*?)\];", s)
    return re.findall(r'\["([A-Z0-9.\-]+)"', m.group(1))

def main():
    L = syms(); print("종목", len(L), "개")
    df = yf.download(L, period="5d", interval="1d", auto_adjust=False, group_by="ticker", threads=True, progress=False)
    q = {}
    for s in L:
        try:
            c = df[s]["Close"].dropna().values.astype(float)
            if len(c) < 2: continue
            q[s] = {"px": round(float(c[-1]), 2), "chg": round(float((c[-1] / c[-2] - 1) * 100), 2)}
        except Exception as e:
            print("건너뜀", s, e)
    if len(q) < 15: raise SystemExit("종목이 너무 적음: %d" % len(q))
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    json.dump({"ok": True, "q": q, "at": now.strftime("%m/%d %H:%M"), "ts": int(time.time())}, open("data/heat.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("저장:", len(q), "종목")
main()
