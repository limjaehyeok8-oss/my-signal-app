# 투자 대가 13F 포트폴리오 → data/13f.json  (SEC EDGAR 공시 + OpenFIGI로 티커 매핑)
import requests, json, time, re, datetime
import xml.etree.ElementTree as ET
UA = {"User-Agent": "SignalApp personal research tool (non-commercial)", "Accept-Encoding": "gzip, deflate"}
MGR = [  # (CIK, 표시 이름, 운용사)
 (1067983, "워런 버핏", "Berkshire Hathaway"), (1336528, "빌 애크먼", "Pershing Square"), (1649339, "마이클 버리", "Scion Asset Mgmt"),
 (1536411, "스탠리 드러켄밀러", "Duquesne Family Office"), (1350694, "레이 달리오", "Bridgewater Associates"), (1656456, "데이비드 테퍼", "Appaloosa"),
 (1040273, "댄 로브", "Third Point"), (1079114, "데이비드 아인혼", "Greenlight Capital"), (1029160, "조지 소로스", "Soros Fund Mgmt"),
 (1167483, "체이스 콜먼", "Tiger Global"), (1697748, "캐시 우드", "ARK Investment"), (1037389, "제임스 사이먼스", "Renaissance Technologies"),
 (1709323, "리 루", "Himalaya Capital"), (1061768, "세스 클라먼", "Baupost Group"), (1166559, "빌 게이츠", "Gates Foundation Trust"),
]
def get(url, **kw):
    for i in range(4):
        r = requests.get(url, headers=UA, timeout=40, **kw)
        if r.status_code == 200: return r
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{url} -> {r.status_code}")
def filings(cik):
    j = get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
    rc = j["filings"]["recent"]; out = []
    for i, f in enumerate(rc["form"]):
        if f == "13F-HR": out.append({"acc": rc["accessionNumber"][i], "rep": rc["reportDate"][i], "filed": rc["filingDate"][i]})
    return j["name"], out[:2]
def holdings(cik, acc):
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/"
    idx = get(base + "index.json").json()["directory"]["item"]
    xmls = [x["name"] for x in idx if x["name"].lower().endswith(".xml") and "primary_doc" not in x["name"].lower()]
    best = None
    for nm in xmls:
        txt = get(base + nm).text
        if "infoTable" in txt: best = txt; break
    if not best: raise RuntimeError("info table not found " + acc)
    txt = re.sub(r'\sxmlns(:\w+)?="[^"]+"', "", best); txt = re.sub(r"<(/?)\w+:", r"<\1", txt)
    root = ET.fromstring(txt); agg = {}
    for it in root.iter("infoTable"):
        if (it.findtext("putCall") or "").strip(): continue            # 옵션은 뺌
        cu = (it.findtext("cusip") or "").strip().upper(); nm = (it.findtext("nameOfIssuer") or "").strip()
        v = float(it.findtext("value") or 0); sp = it.find("shrsOrPrnAmt"); sh = float((sp.findtext("sshPrnamt") if sp is not None else 0) or 0)
        a = agg.setdefault(cu, {"n": nm, "v": 0.0, "sh": 0.0}); a["v"] += v; a["sh"] += sh
    return agg
figi = {}
def map_tickers(cusips):
    need = [c for c in cusips if c not in figi]
    for i in range(0, len(need), 10):
        part = need[i:i + 10]; body = [{"idType": "ID_CUSIP", "idValue": c, "exchCode": "US"} for c in part]
        r = requests.post("https://api.openfigi.com/v3/mapping", json=body, timeout=40)
        if r.status_code == 429: time.sleep(30); r = requests.post("https://api.openfigi.com/v3/mapping", json=body, timeout=40)
        res = r.json() if r.status_code == 200 else [{}] * len(part)
        for c, x in zip(part, res):
            d = ((x.get("data") or [{}])[0]) if isinstance(x, dict) else {}
            figi[c] = d.get("ticker")
        time.sleep(3)
out = {"gen": datetime.date.today().isoformat(), "mgrs": []}
for cik, nm, fund in MGR:
    try:
        ename, fl = filings(cik)
        if not fl: print("SKIP no 13F", cik, ename); continue
        cur = holdings(cik, fl[0]["acc"]); prev = holdings(cik, fl[1]["acc"]) if len(fl) > 1 else {}
        tot = sum(a["v"] for a in cur.values()) or 1; ptot = sum(a["v"] for a in prev.values()) or 1
        top = sorted(cur.items(), key=lambda kv: -kv[1]["v"])[:12]
        gone = sorted([(c, a) for c, a in prev.items() if c not in cur], key=lambda kv: -kv[1]["v"])[:3]
        map_tickers([c for c, _ in top] + [c for c, _ in gone])
        rows = []
        for c, a in top:
            p = prev.get(c)
            if not prev: ch = None
            elif not p: ch = {"t": "new"}
            else:
                d = (a["sh"] / p["sh"] - 1) * 100 if p["sh"] else 0
                ch = {"t": "add" if d > 3 else "cut" if d < -3 else "same", "p": round(d)}
            rows.append({"n": a["n"].title(), "t": figi.get(c), "w": round(a["v"] / tot * 100, 1), "c": ch})
        out["mgrs"].append({"id": cik, "name": nm, "fund": fund, "sec": ename, "rep": fl[0]["rep"], "filed": fl[0]["filed"], "tot": round(tot),
                            "n": len(cur), "top": rows, "gone": [{"n": a["n"].title(), "t": figi.get(c), "w": round(a["v"] / ptot * 100, 1)} for c, a in gone]})
        print("OK", cik, nm, "|", ename, "|", fl[0]["rep"], "| 종목", len(cur), "| top:", ", ".join(f"{r['t']}:{r['w']}%" for r in rows[:5]))
    except Exception as e:
        print("FAIL", cik, nm, str(e)[:100])
    time.sleep(1)
json.dump(out, open("data/13f.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("written", len(out["mgrs"]), "managers")
