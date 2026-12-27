# etfAnalysis 응답 구조 확인 (구성종목이 들어 있는지)
import json, urllib.request
H = {"User-Agent": "Mozilla/5.0"}
for code in ["0102A0", "069500"]:
    r = urllib.request.urlopen(urllib.request.Request("https://m.stock.naver.com/api/stock/%s/etfAnalysis" % code, headers=H), timeout=20).read().decode()
    j = json.loads(r); print("=====", code, list(j.keys()))
    for k, v in j.items():
        if k == "etfSummary": continue
        print(" ", k, json.dumps(v, ensure_ascii=False)[:600])
