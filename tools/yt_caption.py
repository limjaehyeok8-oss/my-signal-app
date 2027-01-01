# 유튜브 자막이 러너에서 받아지는지 시험 (자막 글자 수와 앞 30자만 출력, 저장 안 함)
import re, sys, json, urllib.request
import xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8")
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko,en;q=0.8"}), timeout=20) as r: return r.read().decode("utf-8", "ignore")
for nm, cid in [("3년후 연구소", "UCytoDtGoxhSBDBs78yO0bkQ"), ("슈카월드", "UCJo6G1u0e_-wS-JQn3T-zEw"), ("소수몽키", "UCC3yfxS5qC6PCwDzetUuEWg")]:
    try:
        x = ET.fromstring(get("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid)); v = [e for e in x.iter() if e.tag.endswith("videoId")][0].text
        p = get("https://www.youtube.com/watch?v=" + v)
        m = re.search(r'"captionTracks":(\[.*?\])', p)
        st = re.search(r'"playabilityStatus":\{"status":"(\w+)"', p)
        if not m: print("❌ %s %s 자막 목록 없음 (상태 %s, %d자)" % (nm, v, st and st[1], len(p))); continue
        tr = json.loads(m[1]); ko = [t for t in tr if t.get("languageCode", "").startswith("ko")] or tr
        c = get(ko[0]["baseUrl"]); tx = re.sub(r"<[^>]+>", " ", c)
        print("✅ %s %s 자막 %s %d자 앞부분: %s" % (nm, v, ko[0].get("languageCode"), len(tx.strip()), re.sub(r"\s+", " ", tx.strip())[:30]) if len(tx.strip()) > 50 else "❌ %s %s 자막 본문 비어 있음 (%d자)" % (nm, v, len(c)))
    except Exception as e: print("❌ %s %r" % (nm, e))
