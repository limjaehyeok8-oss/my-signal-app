# 한국 ETF 시세를 깃허브 러너에서 받아 data/kretf.json 로 저장 (구글 호출 0). today.html 이 이 파일을 읽음.
# 서버(gs/KrEtf.gs getKrEtf)와 같은 계산: p·m1·m3·y1·v200·dd·dy·tv·mb(월봉 하이킨아시 음봉)·sa(일봉 매수신호 며칠 전) + 차트용 일봉 390개
import json, subprocess, sys, time, datetime
import numpy as np, pandas as pd, yfinance as yf

def load_list():
    js = "const fs=require('fs');const s=fs.readFileSync('gs/KrEtf.gs','utf8');const f=new Function(s+';return {L:KR_ETFS,K:KR_ETF_HAS_KOREAN};');console.log(JSON.stringify(f()));"
    o = json.loads(subprocess.check_output(["node", "-e", js]))
    seen, out = set(), []
    for e in o["L"]:
        if e[0] in seen or e[0] in o["K"]: continue
        seen.add(e[0]); out.append(e)
    return out

def ha(o, h, l, c):
    n = len(c); hc = (o + h + l + c) / 4; ho = np.empty(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return hc, ho

def sig_age(o, h, l, c):                                   # haSignalFlags: 마지막 매수가 며칠 전인지(보유 구간일 때만), 없으면 -1
    n = len(c); hc, ho = ha(o, h, l, c); s = 0.0; holding = False; lb = -1
    for k in range(n):
        s += c[k]
        if k >= 20: s -= c[k - 20]
        ma = s / 20 if k >= 19 else None
        g = hc[k] > ho[k]; pg = k > 0 and hc[k - 1] > ho[k - 1]
        be = ma is not None and k > 0 and g and not pg and c[k] > ma; se = ma is not None and k > 0 and (not g) and pg and c[k] < ma
        if (not holding) and be: holding = True; lb = k
        elif holding and se: holding = False
    return (n - 1 - lb) if (holding and lb >= 0) else -1

def month_bear(idx, o, h, l, c):                           # _haMonthBear
    keys, m = [], {}
    for i in range(len(c)):
        k = idx[i].strftime("%Y-%m")
        if k not in m: m[k] = [o[i], h[i], l[i], c[i]]; keys.append(k)
        else: b = m[k]; b[1] = max(b[1], h[i]); b[2] = min(b[2], l[i]); b[3] = c[i]
    if len(keys) < 3: return None
    f = m[keys[0]]; po = (f[0] + f[3]) / 2; pc = (f[0] + f[1] + f[2] + f[3]) / 4
    for k in keys[1:]:
        x = m[k]; po = (po + pc) / 2; pc = (x[0] + x[1] + x[2] + x[3]) / 4
    return 1 if pc < po else 0

def sma(a, p):
    out = [None] * len(a); s = 0.0
    for i, v in enumerate(a):
        s += v
        if i >= p: s -= a[i - p]
        if i >= p - 1: out[i] = s / p
    return out

def caps():
    try:
        import requests
        r = requests.get("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        j = json.loads(r.content.decode("euc-kr")); return {z["itemcode"]: int(round(z.get("marketSum") or 0)) for z in j["result"]["etfItemList"]}
    except Exception as e:
        print("시가총액 못 받음:", e); return {}

import re
def klass(n):                                              # 새로 넣는 ETF의 묶음: 이름 글자로 대충 분류 (기존 묶음 이름과 같게)
    if re.search(r"커버드콜|프리미엄|고배당|배당|분배|인컴", n): return "배당·커버드콜"
    if re.search(r"금현물|골드|KRX금|금선물|은선물|구리", n): return "채권·금"
    if re.search(r"CD금리|KOFR|머니마켓|단기채|단기통안|단기금융|국고채|통안|채권|회사채|금융채|국채|크레딧|하이일드|TDF|TRF", n): return "🛡️ 채권·안전자산"
    if re.search(r"S&P ?500|S&P500", n): return "S&P500"
    if re.search(r"나스닥 ?100", n): return "나스닥100"
    if re.search(r"로봇|휴머노이드|피지컬", n): return "피지컬AI·로봇"
    if re.search(r"소프트웨어|SaaS|에이전트|클라우드", n): return "AI·소프트웨어"
    if re.search(r"원자력|SMR|전력|원전", n): return "AI전력·원전"
    if re.search(r"우주|방산|항공", n): return "우주·방산"
    if re.search(r"바이오|헬스|제약", n): return "헬스·바이오"
    if re.search(r"반도체", n) and re.search(r"미국|글로벌|필라델피아|나스닥|AI", n): return "AI·반도체"
    if re.search(r"미국|글로벌|차이나|중국|일본|인도|베트남|유럽|선진|신흥|브라질|대만|항셍|MSCI|월드", n): return "글로벌 테마"
    return "한국"

US = re.compile(r"미국|나스닥|NASDAQ|S&P|다우|필라델피아|브로드컴|테슬라|엔비디아|애플|마이크로소프트|구글|알파벳|아마존|메타|팔란티어|M7|빅테크|월가|뉴욕|버크셔|코인베이스|넷플릭스|AMD|TSMC|ARM|서클|리게티|아이온큐|오라클|SMR|우주항공|글로벌AI|글로벌반도체|글로벌로봇", re.I)
NONUS = re.compile(r"중국|차이나|홍콩|항셍|일본|니케이|인도|베트남|유럽|독일|프랑스|영국|브라질|대만|신흥|인도네시아|멕시코|사우디|한국|코리아|코스피|코스닥|KRX|삼성|하이닉스|현대|국내")
def extras(L, K):                                          # 네이버 전체 ETF 목록 중 앱 목록에 없는 것: 일 거래대금 약 5천만원↑, 시총 큰 순 900개까지
    try:
        import requests
        r = requests.get("https://finance.naver.com/api/sise/etfItemList.nhn", headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
        items = json.loads(r.content.decode("euc-kr"))["result"]["etfItemList"]
    except Exception as e:
        print("전체 목록 못 받음:", e); return []
    have = set(e[0] for e in L); out = []
    for z in sorted(items, key=lambda z: -(z.get("marketSum") or 0)):
        c = z.get("itemcode"); n = z.get("itemname") or ""
        if not c or c in have or c in K: continue
        if re.search(r"인버스|레버리지|2X|곱버스|ETN", n): continue
        if (z.get("nowVal") or 0) * (z.get("quant") or 0) < 5e7: continue
        if not US.search(n) or NONUS.search(n): continue          # 미국 주식이 중심인 ETF만 (사용자가 국장 비선호, 미국 중심 ETF 원함)
        g = klass(n)
        if g == "한국": g = "글로벌 테마"
        out.append([c, n, g, 1])
        if len(out) >= 900: break
    print("네이버 전체", len(items), "개 중 새로 넣을 것", len(out), "개"); return out

def main():
    L = load_list(); syms = [e[0] + ".KS" for e in L]; print("ETF", len(L), "개"); CAP = caps()
    try:
        K = set(json.loads(subprocess.check_output(["node", "-e", "const fs=require('fs');const s=fs.readFileSync('gs/KrEtf.gs','utf8');console.log(JSON.stringify(Object.keys(new Function(s+';return KR_ETF_HAS_KOREAN;')())))"])))
    except Exception: K = set()
    X = extras(L, K); L = L + X; syms = [e[0] + ".KS" for e in L]; print("합계", len(L), "개")
    df = yf.download(syms, period="5y", interval="1d", auto_adjust=False, actions=True, group_by="ticker", threads=True, progress=False)
    rows, spk = [], {}
    for e, sy in zip(L, syms):
        try:
            d = df[sy].dropna(subset=["Close"]); d = d[d["Close"] > 0]
            if len(d) < 71: continue
            idx = d.index; Cc = d["Close"].values.astype(float); V = d["Volume"].fillna(0).values.astype(float)
            ok = d[["Open", "High", "Low"]].notna().all(axis=1).values
            O = d["Open"].values.astype(float)[ok]; H = d["High"].values.astype(float)[ok]; Lw = d["Low"].values.astype(float)[ok]; CA = Cc[ok]; IA = idx[ok]
            sa = sig_age(O, H, Lw, CA) if len(CA) > 25 else -1; mb = month_bear(IA, O, H, Lw, CA) if len(CA) else None
            c = Cc[-252:]; v = V[-252:]; t = idx[-252:]; n = len(c); p = c[-1]
            r = lambda k: round((p / c[n - 1 - k] - 1) * 100, 1) if n > k else None
            hi = c.max(); vs200 = round((p / c[-200:].mean() - 1) * 100, 1) if n >= 200 else None
            dv = d["Dividends"].fillna(0); cut = t[-1] - pd.Timedelta(days=365); div = float(dv[dv.index >= cut].sum())
            tv = float((c[-20:] * v[-20:]).sum())
            code = e[0]
            rows.append(dict(s=sy, n=e[1], g=e[2], x=(1 if len(e) > 3 else 0), cap=CAP.get(code, 0), mb=mb, sa=sa, p=int(round(p)), m1=r(21), m3=r(63), y1=r(min(n - 1, 250)), v200=vs200, dd=round((p / hi - 1) * 100, 1), dy=round(div / p * 100, 1), tv=int(round(tv / 20 / 1e8))))
            if vs200 is not None and vs200 >= 0 and len(CA) >= 100 and (len(e) <= 3 or tv / 20 / 1e8 >= 10):          # 차트(일봉 390개 + 200일선)는 200일선 위 종목만 (추천 후보가 될 수 있는 것)
                K = 390; m200 = sma(list(CA), 200)
                spk[sy] = {"w": {"o": [round(x, 2) for x in O[-K:]], "h": [round(x, 2) for x in H[-K:]], "l": [round(x, 2) for x in Lw[-K:]], "c": [round(x, 2) for x in CA[-K:]], "m": [None if x is None else round(x, 2) for x in m200[-K:]]}}
        except Exception as ex:
            print("건너뜀", sy, ex)
    if len(rows) < 30: print("종목이 너무 적음:", len(rows)); sys.exit(1)
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    out = {"ok": True, "rows": rows, "spk": spk, "at": now.strftime("%m/%d %H:%M"), "ts": int(time.time())}
    json.dump(out, open("data/kretf.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("저장:", len(rows), "종목, 차트", len(spk), "개")
main()
