# 한국 상장 '미국 투자' ETF 찾기: 네이버 자동완성으로 후보를 모으고 야후에서 가격이 나오는 것만 3개월·1년 수익률과 함께 출력
import requests, yfinance as yf, numpy as np, re, warnings
warnings.filterwarnings("ignore")
K = ["미국", "나스닥", "S&P500", "빅테크", "반도체", "AI", "테슬라", "엔비디아", "필라델피아", "우주", "원자력", "로봇", "배당", "리츠", "비트코인", "이더리움", "금융", "헬스케어", "바이오", "소프트웨어", "팔란티어", "구글", "애플", "마이크로소프트", "아마존", "브로드컴", "양자", "전력", "인프라", "데이터센터", "사이버보안", "클라우드", "방산", "다우존스", "러셀", "TOP10", "TOP7", "TOP3", "레버리지", "인버스", "커버드콜", "월배당", "액티브", "글로벌", "선진국", "금현물", "은", "구리", "우라늄", "리튬", "에너지", "원자재", "달러", "국채", "단기채", "하이일드", "테크", "성장", "가치", "모멘텀", "퀄리티", "저변동", "중소형", "인컴", "조선", "자율주행", "전기차", "드론", "항공", "스페이스", "핵융합", "SMR", "HBM", "광통신", "냉각", "ESS", "배터리", "스테이블", "블록체인", "코인", "메타버스", "게임", "엔터", "소비", "필수소비", "경기방어", "산업재", "유틸리티", "부동산", "채권혼합", "TIGER", "KODEX", "ACE", "SOL", "RISE", "PLUS", "HANARO", "KIWOOM", "TIME", "WON", "1Q", "KOSEF", "ARIRANG", "마이티", "히어로"]
found = {}
BR = ["TIGER", "KODEX", "ACE", "SOL", "RISE", "PLUS", "TIME", "HANARO", "KIWOOM", "1Q", "WON", "마이티", "KOSEF", "ARIRANG", "히어로", "파워"]
TH = ["미국", "미국나스닥", "미국S&P", "미국배당", "미국반도체", "미국AI", "미국테크", "미국빅테크", "미국우주", "미국원자력", "미국전력", "미국로봇", "미국바이오", "미국헬스", "미국금융", "미국리츠", "미국채", "미국달러", "미국양자", "미국비트코인", "미국커버드콜", "미국레버리지", "미국인버스", "미국소프트웨어", "미국클라우드", "미국사이버", "미국데이터센터", "미국에너지", "미국소비", "미국산업", "미국성장", "미국가치", "미국중소형", "글로벌", "엔비디아", "테슬라", "팔란티어", "구글", "애플", "마이크로소프트", "아마존", "브로드컴", "나스닥", "S&P500", "빅테크", "AI", "필라델피아", "월배당", "다우존스", "우주", "원자력", "로봇", "양자", "전력", "데이터센터", "방산", "자율주행", "핵융합", "SMR", "HBM"]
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
US = re.compile(r"미국|월드|글로벌|선진국|테크|AI|나스닥|S&P|필라델피아|빅테크|테슬라|엔비디아|팔란티어|구글|애플|마이크로|아마존|브로드컴|다우|러셀|AI|우주|원자력|로봇|양자|테크|리츠|비트코인|월드|글로벌|선진국")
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
            if len(c) < 70: continue
            p = c[-1]; tv = (c[-20:] * v[-20:]).mean() / 1e8; n = len(c)
            ma = c[-200:].mean() if len(c) >= 200 else np.nan
            rows.append((s[:6], dict(cands)[s[:6]], p, (p/c[-22]-1)*100, (p/c[-min(n-1,63)]-1)*100, (p/c[-min(n-1,250)]-1)*100, (p/ma-1)*100 if ma == ma else np.nan, tv))
        except Exception: pass
rows.sort(key=lambda x: -x[4])
print("코드 | 이름 | 1개월 | 3개월 | 1년 | 200일선대비 | 20일 평균거래대금(억)")
for r in rows: print("%s | %s | %.1f | %.1f | %.1f | %.1f | %.1f" % r[:1] + (r[1],) + r[3:] if False else "%s | %s | %.1f | %.1f | %.1f | %.1f | %.1f" % (r[0], r[1], r[3], r[4], r[5], r[6], r[7]))
