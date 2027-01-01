# 소식 칸 준비: 유튜브 채널 찾기 + 공개 RSS가 러너에서 받아지는지 시험. 제목·링크·날짜만 봄. 구글 스크립트 호출 없음
import re, sys, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8")
def get(u):
    q = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko,en;q=0.8"})
    with urllib.request.urlopen(q, timeout=20) as r: return r.read()
def chan(nm):
    try:
        h = get("https://www.youtube.com/results?sp=EgIQAg%3D%3D&search_query=" + urllib.parse.quote(nm)).decode("utf-8", "ignore"); out = []
        for m in re.finditer(r'"channelRenderer":\{"channelId":"(UC[\w-]{22})","title":\{"simpleText":"(.*?)"\}', h):
            t = h[m.end():m.end() + 6000]; s = re.search(r'"(@[^"/]+)"', t); k = re.search(r'구독자 [^"]{1,20}|[\d.]+[KM]? subscribers', t); out.append("%s %s %s %s" % (m[1], m[2], s and s[1], k and k[0]))
        return "찾기 '%s': %d자 %s" % (nm, len(h), "\n    ".join([""] + out[:6]) if out else "채널 없음")
    except Exception as e: return "찾기 '%s' 실패 %r" % (nm, e)
def feed(a):
    nm, u = a
    try:
        x = ET.fromstring(get(u)); it = [e for e in x.iter() if e.tag.split("}")[-1] in ("item", "entry")]; o = []
        for e in it[:3]:
            d = {c.tag.split("}")[-1]: (c.text or c.get("href") or "").strip() for c in e}; o.append("%s | %s" % ((d.get("pubDate") or d.get("published") or d.get("updated") or d.get("date") or "?")[:25], d.get("title", "")[:70]))
        return "✅ %s %d개\n    " % (nm, len(it)) + "\n    ".join(o)
    except Exception as e: return "❌ %s %r" % (nm, e)
F = [("NIST 보안", "https://www.nist.gov/news-events/cybersecurity/rss.xml"), ("NIST CSRC", "https://csrc.nist.gov/csrc/media/feeds/metafeeds/all.rss"), ("CISA", "https://www.cisa.gov/news.xml"), ("비트코인 개발 Optech", "https://bitcoinops.org/feed.xml"), ("솔라나", "https://solana.com/news/rss.xml"), ("코인데스크", "https://www.coindesk.com/arc/outboundfeeds/rss/"), ("한경 증권", "https://www.hankyung.com/feed/finance"), ("매경 증권", "https://www.mk.co.kr/rss/50200011/"), ("연합 경제", "https://www.yna.co.kr/rss/economy.xml"), ("연합인포맥스", "https://news.einfomax.co.kr/rss/allArticle.xml"), ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html"), ("토큰포스트", "https://www.tokenpost.kr/rss"), ("블록미디어", "https://www.blockmedia.co.kr/feed"), ("유튜브 RSS 시험(구글 개발자)", "https://www.youtube.com/feeds/videos.xml?channel_id=UC_x5XG1OV2P6uZZ5FSM9Ttw")]
with ThreadPoolExecutor(8) as p: print("\n".join(list(p.map(chan, ["3년후 연구소", "3년 후 연구소", "삼년후연구소"])) + list(p.map(feed, F))))
