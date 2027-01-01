# ARK 5개 펀드 보유 종목을 매일 받아 어제와 비교 → 매수·매도 내역 저장 (data/ark.json). 보유 스냅샷은 data/ark_hold.json
import urllib.parse
import csv, io, json, os, sys, urllib.request
F = {
 "ARKK": "ARK_INNOVATION_ETF_ARKK_HOLDINGS.csv",
 "ARKW": "ARK_NEXT_GENERATION_INTERNET_ETF_ARKW_HOLDINGS.csv",
 "ARKQ": "ARK_AUTONOMOUS_TECH._&_ROBOTICS_ETF_ARKQ_HOLDINGS.csv",
 "ARKG": "ARK_GENOMIC_REVOLUTION_ETF_ARKG_HOLDINGS.csv",
 "ARKF": "ARK_FINTECH_INNOVATION_ETF_ARKF_HOLDINGS.csv",
 "ARKX": "ARK_SPACE_EXPLORATION_&_INNOVATION_ETF_ARKX_HOLDINGS.csv",
}
BASE = "https://assets.ark-funds.com/fund-documents/funds-etf-csv/"
def num(x):
    try: return float(str(x).replace(",", "").replace("$", "").replace("%", ""))
    except Exception: return None
def iso(d):
    m, dd, y = d.split("/"); return "%s-%02d-%02d" % (y, int(m), int(dd))
hold = json.load(open("data/ark_hold.json")) if os.path.exists("data/ark_hold.json") else {}
out = json.load(open("data/ark.json")) if os.path.exists("data/ark.json") else {"days": []}
new_tr = {}
for fund, fn in F.items():
    try:
        raw = urllib.request.urlopen(urllib.request.Request(BASE + urllib.parse.quote(fn, safe="&._"), headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode("utf-8-sig")
    except Exception as e:
        print("실패", fund, str(e)[:80]); continue
    rows = [r for r in csv.DictReader(io.StringIO(raw)) if r.get("ticker") and r.get("date") and num(r.get("shares")) is not None]
    if not rows: print("빈 자료", fund); continue
    date = iso(rows[0]["date"]); pos = {r["ticker"].strip(): {"n": r["company"].strip().title(), "sh": num(r["shares"]), "w": num(r.get("weight (%)"))} for r in rows}
    old = hold.get(fund)
    if old and old["date"] < date:
        tr = []
        for t in set(pos) | set(old["pos"]):
            a, b = old["pos"].get(t), pos.get(t)
            sa, sb = (a["sh"] if a else 0), (b["sh"] if b else 0)
            if sa == sb: continue
            kind = "new" if not a else "out" if not b else "buy" if sb > sa else "sell"
            tr.append({"f": fund, "s": t, "n": (b or a)["n"], "k": kind, "p": None if not sa else round((sb / sa - 1) * 100, 1), "w": round(b["w"], 2) if b and b["w"] is not None else 0})
        new_tr.setdefault(date, []).extend(tr)
    if not old or old["date"] < date: hold[fund] = {"date": date, "pos": pos}
    print(fund, date, len(pos), "종목")
mx = max([h["date"] for h in hold.values()] or [""])
for f in list(hold):                                           # 공개 자료가 오래 멈춘 펀드(날짜가 5일 넘게 뒤처짐)는 뺌
    if (int(mx[:4]) * 372 + int(mx[5:7]) * 31 + int(mx[8:])) - (int(hold[f]["date"][:4]) * 372 + int(hold[f]["date"][5:7]) * 31 + int(hold[f]["date"][8:])) > 5: print("오래된 자료 제외", f, hold[f]["date"]); hold.pop(f)
byd = {d["date"]: d for d in out["days"]}
for d, tr in new_tr.items():
    byd[d] = {"date": d, "tr": [x for x in byd.get(d, {}).get("tr", []) if x["f"] not in {t["f"] for t in tr}] + tr}
out["days"] = sorted(byd.values(), key=lambda x: x["date"], reverse=True)[:20]
out["updated"] = max([h["date"] for h in hold.values()] or [""])
os.makedirs("data", exist_ok=True)
json.dump(hold, open("data/ark_hold.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(out, open("data/ark.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("저장", out["updated"], "거래일", len(out["days"]))
