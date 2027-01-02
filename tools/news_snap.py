# 홈 '새 소식' 카드: 유튜브 새 영상·뉴스·양자내성 관련 발표의 제목·링크·날짜만 모아 news.json으로 저장 (구글 호출 없음, 본문·요약은 복사하지 않음)
import html, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from concurrent.futures import ThreadPoolExecutor
import xml.etree.ElementTree as ET
PQ = re.compile(r"quantum|양자|BIP[- ]?36[01]|cryptograph", re.I)
MK = re.compile(r"증시|주가|코스피|나스닥|S&P|뉴욕|금리|연준|Fed|반도체|엔비디아|테슬라|애플|ETF|환율|실적|M7|물가|관세|美|미국", re.I)
F = [("yt", "3년후 연구소", "https://www.youtube.com/feeds/videos.xml?channel_id=UCytoDtGoxhSBDBs78yO0bkQ", None),
     ("yt", "슈카월드", "https://www.youtube.com/feeds/videos.xml?channel_id=UCJo6G1u0e_-wS-JQn3T-zEw", None),
     ("yt", "삼프로TV", "https://www.youtube.com/feeds/videos.xml?channel_id=UChlv4GSd7OQl3js-jkLOnFA", None),
     ("yt", "소수몽키", "https://www.youtube.com/feeds/videos.xml?channel_id=UCC3yfxS5qC6PCwDzetUuEWg", None),
     ("yt", "한국경제TV", "https://www.youtube.com/feeds/videos.xml?channel_id=UCF8AeLlUbEpKju6v1H6p8Eg", None),
     ("mk", "한국경제", "https://www.hankyung.com/feed/finance", MK), ("mk", "연합인포맥스", "https://news.einfomax.co.kr/rss/allArticle.xml", MK),
     ("co", "블록미디어", "https://www.blockmedia.co.kr/feed", None),
     ("pq", "CISA", "https://www.cisa.gov/news.xml", PQ), ("pq", "Bitcoin Optech", "https://bitcoinops.org/feed.xml", re.compile(r"^(?!.*Podcast)")), ("pq", "블록미디어", "https://www.blockmedia.co.kr/feed", re.compile("양자"))]
DESC = {}   # 중요도 판단용 설명 글. 그때만 쓰고 news.json 에는 저장하지 않음
F_OK = {(k, s): ok for k, s, u, ok in F}
def ts(s):
    s = (s or "").strip()
    try: d = parsedate_to_datetime(s)
    except Exception:
        try: d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception: return None
    if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc if "GMT" in s or "T" in s else __import__("zoneinfo").ZoneInfo("Asia/Seoul"))   # 국내 언론사는 시간대 표기가 없으면 한국 시간
    return int(d.timestamp())
def parse(raw, src, ok):
    out = []
    for e in ET.fromstring(raw).iter():
        if e.tag.split("}")[-1] not in ("item", "entry"): continue
        d = {}
        for c in e:
            k = c.tag.split("}")[-1]; v = (c.text or "").strip()
            if k == "link" and not v: v = c.get("href") or ""
            d.setdefault(k, v)
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", html.unescape(d.get("title", ""))))).strip(); u = d.get("link", ""); w = ts(d.get("pubDate") or d.get("published") or d.get("updated") or d.get("date"))
        if t and w and re.match(r"https?://", u) and w < time.time() + 86400 and (ok is None or ok.search(t)): u = u.replace("http://", "https://", 1); out.append({"t": t[:140], "u": u, "s": src, "d": w}); DESC[u] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(next(((c.text or "") for c in e.iter() if c.tag.split("}")[-1] in ("description", "summary") and (c.text or "").strip()), ""))))).strip()[:600]
    return out
def one(a):
    k, src, u, ok = a
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r: return k, src, parse(r.read(), src, ok)
        except Exception as e: err = e; time.sleep(3)
    print("못 받음", src, repr(err)); return k, src, None
def main(old):
    try: o = json.load(open(old, encoding="utf-8"))
    except Exception: o = {}
    R = {"at": int(time.time())}
    with ThreadPoolExecutor(6) as p: got = list(p.map(one, F))
    for k in ("yt", "mk", "co", "pq"):
        it = [x for g, s, v in got if g == k for x in (v or []) + [q for q in o.get(k, []) if q.get("s") == s and (F_OK[k, s] is None or F_OK[k, s].search(q["t"]))]]   # 지난번에 모은 것도 이어서 둠 (피드가 짧거나 이번에 못 받아도 안 비게)
        seen, z, per = set(), [], {}; cap = 6 if k in ("mk", "pq") else 5 if k == "yt" else 10                # 한 언론사로 쏠리지 않게
        for x in sorted(it, key=lambda x: -x["d"]):
            if x["t"] in seen or x["u"] in seen or per.get(x["s"], 0) >= cap: continue
            seen.update((x["t"], x["u"])); per[x["s"]] = per.get(x["s"], 0) + 1; z.append(x)
        R[k] = z[:16 if k == "yt" else 10]; print(k, len(R[k]), R[k][0] if R[k] else "없음")
    os.makedirs("sd", exist_ok=True); json.dump([dict(x, k=g) for g, _, v in got for x in (v or [])], open("sd/news_all.json", "w", encoding="utf-8"), ensure_ascii=False)   # 나중 학습용으로 쌓을 제목 전부 (news_hist.py)
    if all(v is None for _, _, v in got): sys.exit("하나도 못 받아서 저장 안 함")
    os.makedirs("sd", exist_ok=True); json.dump(R, open("sd/news.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); json.dump(DESC, open("sd/desc.json", "w", encoding="utf-8"), ensure_ascii=False)
if __name__ == "__main__": sys.stdout.reconfigure(encoding="utf-8"); main(sys.argv[1])
