# 유튜브 채널 주소(@이름) → 채널 ID·이름·RSS 확인 (제목만 봄, 구글 스크립트 호출 없음)
import re, sys, urllib.request
import xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8")
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko,en;q=0.8"}), timeout=20) as r: return r.read().decode("utf-8", "ignore")
for h in ["3protv", "syukaworld", "sosumonkey", "parkgomhee", "wallstreetajae", "hkwowtv", "mk_stock", "SBSBiz", "UnsoTV", "jubuhyun"]:
    try:
        t = get("https://www.youtube.com/@" + h); i = re.search(r'"channelId":"(UC[\w-]{22})"', t) or re.search(r'channel_id=(UC[\w-]{22})', t); n = re.search(r'<title>(.*?)</title>', t)
        if not i: print("❌ @%s 채널ID 없음 (%d자)" % (h, len(t))); continue
        x = ET.fromstring(get("https://www.youtube.com/feeds/videos.xml?channel_id=" + i[1])); e = [c for c in x.iter() if c.tag.endswith("entry")]
        ti = [c.text for c in e[0] if c.tag.endswith("title")][0] if e else "-"
        print("✅ @%s %s %s | 최근: %s (%d개)" % (h, i[1], n and n[1], ti, len(e)))
    except Exception as ex: print("❌ @%s %r" % (h, ex))
