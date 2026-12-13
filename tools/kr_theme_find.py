# 한국 상장 '미국 투자' ETF 찾기: 네이버 자동완성으로 후보를 모으고 야후에서 가격이 나오는 것만 3개월·1년 수익률과 함께 출력
import requests, yfinance as yf, numpy as np, re, warnings
warnings.filterwarnings("ignore")
K = ["피지컬AI", "피지컬 AI", "휴머노이드", "로봇", "로보틱스", "자율주행", "소프트웨어", "SaaS", "AI에이전트", "에이전트", "클라우드", "사이버보안", "보안", "방화벽", "팔란티어", "데이터센터", "생성형AI", "AI소프트웨어", "AI플랫폼", "엣지AI", "온디바이스", "스마트팩토리", "자동화", "우주", "드론", "UAM"]
found = {}
BR = ["TIGER", "KODEX", "ACE", "SOL", "RISE", "PLUS", "TIME", "HANARO", "KIWOOM", "1Q", "WON", "마이티", "KOSEF", "ARIRANG", "히어로", "파워"]
TH = ["피지컬AI", "휴머노이드", "로봇", "로보틱스", "AI소프트웨어", "소프트웨어", "사이버보안", "보안", "클라우드", "AI에이전트", "팔란티어", "자율주행"]
K = K + [b + " " + t for b in BR for t in TH]
try:
    _r = requests.get("https://ac.stock.naver.com/ac", params={"q": "TIGER 미국", "target": "stock"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=15); print("샘플", _r.status_code, _r.text[:600])
except Exception as e: print("샘플 오류", repr(e))
for q in K:
    try:
        r = requests.get("https://ac.stock.naver.com/ac", params={"q": q, "target": "stock"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=15).json()
        for it in r.get("items", []):
            if isinstance(it, dict) and str(it.get("nationCode")) == "KOR" and re.match(r"^[0-9][0-9A-Z]{5}$", str(it.get("code"))) and re.match(r"^(TIGER|KODEX|ACE|SOL|RISE|PLUS|HANARO|KIWOOM|TIME|WON|1Q|KOSEF|ARIRANG|파워|마이티|히어로)", str(it.get("name"))):
                found[it["code"]] = it["name"]
    except Exception as e: print("검색 오류", q, repr(e))
print("후보", len(found))
US = re.compile(r"피지컬|휴머노이드|로봇|로보|소프트웨어|보안|클라우드|에이전트|미국|월드|글로벌|선진국|테크|AI|나스닥|S&P|필라델피아|빅테크|테슬라|엔비디아|팔란티어|구글|애플|마이크로|아마존|브로드컴|다우|러셀|AI|우주|원자력|로봇|양자|테크|리츠|비트코인|월드|글로벌|선진국")
cands = [(c, n) for c, n in found.items() if US.search(n)]
rows = []
codes = [c + ".KS" for c, _ in cands]
for i in range(0, len(codes), 40):
    part = codes[i:i+40]
    try: df = yf.download(part, period="14mo", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception as e: print("야후 오류", repr(e)); continue
    for s in part:
        try:
            c = df[s]["Close"].dropna().to_numpy(); v = df[s]["Volume"].dropna().to_numpy()
            if len(c) < 40: continue
            p = c[-1]; tv = (c[-20:] * v[-20:]).mean() / 1e8; n = len(c)
            ma = c[-200:].mean() if len(c) >= 200 else np.nan
            rows.append((s[:6], dict(cands)[s[:6]], p, (p/c[-22]-1)*100, (p/c[-min(n-1,63)]-1)*100, (p/c[-min(n-1,250)]-1)*100, (p/ma-1)*100 if ma == ma else np.nan, tv))
        except Exception: pass
rows.sort(key=lambda x: -x[4])
print("코드 | 이름 | 1개월 | 3개월 | 1년 | 200일선대비 | 20일 평균거래대금(억)")
for r in rows: print("%s | %s | %.1f | %.1f | %.1f | %.1f | %.1f" % r[:1] + (r[1],) + r[3:] if False else "%s | %s | %.1f | %.1f | %.1f | %.1f | %.1f" % (r[0], r[1], r[3], r[4], r[5], r[6], r[7]))
