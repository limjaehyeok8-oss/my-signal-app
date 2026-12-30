# 미국 종목 현재가(최근 종가)를 러너에서 받아 data/px.json 으로 저장. 구글 사용량이 막혔을 때 서버가 대신 읽는 값. 구글 호출 0.
# 대상: 추천 스캔 종목 전체(gs/Picks.gs PICK_GROUPS) + 히트맵 30종목 + data/px_extra.txt (줄마다 티커 하나, 내가 따로 넣고 싶은 종목)
import json, re, subprocess, time, datetime, os
import yfinance as yf

def universe():
    js = "const fs=require('fs');const s=fs.readFileSync('gs/Picks.gs','utf8');const f=new Function(s+';return PICK_UNIVERSE;');console.log(JSON.stringify(f()));"
    u = json.loads(subprocess.check_output(["node", "-e", js]))
    h = re.findall(r'\["([A-Z0-9.\-]+)"', re.search(r"const HEAT = \[([\s\S]*?)\];", open("index.html", encoding="utf-8").read()).group(1))
    ex = [x.strip().upper() for x in open("data/px_extra.txt", encoding="utf-8").read().split() if x.strip()] if os.path.exists("data/px_extra.txt") else []
    seen, out = set(), []
    for s in u + h + ex:
        if s and s not in seen and not s.endswith(".KS") and not s.endswith(".KQ"): seen.add(s); out.append(s)
    return out

def main():
    L = universe(); print("종목", len(L), "개"); q = {}
    for i in range(0, len(L), 150):
        part = L[i:i + 150]
        try:
            df = yf.download(part, period="5d", interval="1d", auto_adjust=False, group_by="ticker", threads=True, progress=False)
        except Exception as e:
            print("묶음 실패", i, e); continue
        for s in part:
            try:
                c = (df[s]["Close"] if len(part) > 1 else df["Close"]).dropna().values.astype(float)
                if len(c) < 1: continue
                q[s] = {"px": round(float(c[-1]), 2), "chg": round(float((c[-1] / c[-2] - 1) * 100), 2) if len(c) > 1 else 0}
            except Exception: pass
    if len(q) < 0.5 * len(L): raise SystemExit("너무 적게 받음: %d/%d" % (len(q), len(L)))
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    try:                                                                       # 한국 ETF 현재가도 (kretf.json 기준, 친구·내 종목 NaN 방지)
        for r in json.load(open("data/kretf.json", encoding="utf-8")).get("rows", []):
            if r.get("s") and r.get("p") and r["s"] not in q: q[r["s"]] = {"px": r["p"], "chg": 0}
    except Exception as e: print("kretf 가격 못 붙임", e)
    try:                                                                       # 달러→원 환율 (앱이 원화로 같이 보여줄 때 씀)
        fc = yf.download("KRW=X", period="5d", interval="1d", progress=False, auto_adjust=False)["Close"].dropna().values.astype(float).ravel()
        if len(fc): json.dump({"usdkrw": round(float(fc[-1]), 2), "at": now.strftime("%m/%d %H:%M")}, open("data/fx.json", "w", encoding="utf-8"))
    except Exception as e: print("환율 못 받음", e)
    json.dump({"ok": True, "q": q, "at": now.strftime("%m/%d %H:%M"), "ts": int(time.time())}, open("data/px.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("저장:", len(q), "/", len(L))
main()
