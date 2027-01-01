# "상승 3번 → 조정" 검증: 같은 규칙을 일봉·주봉·월봉에 똑같이 적용 (파동은 커지면 주봉·월봉이 된다는 생각)
# 시작 = 최근 구간 최저점(바닥). 바닥 뒤 몇 번째 상승 구간인지 세서, 몇 번째일 때 이후가 어땠나. 정보 제공용
# 로컬 검증: LOCAL=1 python3 tools/wave3_bt.py
import os, glob, gzip, json, warnings
import numpy as np
warnings.filterwarnings("ignore")
EXTRA = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM DELL WDC STX
F GM HPQ EBAY ADSK ADI MCHP NXPI ON SWKS MPWR FTNT WDAY TEAM HUBS OKTA ZM DOCU TWLO ETSY W CHWY LULU DECK TJX ROST DG DLTR KR BBY GPS M KSS
CLF X AA ALB MOS CF NUE STLD DOW LYB EMN IFF ED AEP D EXC SRE PEG XEL WEC
HAL BKR MPC VLO PSX DVN FANG APA MRO HES OKE KMI WMB ET
CI HUM ELV CNC HCA ZBH SYK BSX EW DXCM IDXX ILMN MRNA BIIB VTRS BMY LRCX
NOC GD LHX TXT CMI PCAR ITW EMR ETN ROK PH DOV SWK""".split()


def load_all():
    if os.environ.get("LOCAL"):
        for f in glob.glob("/tmp/sd/full/*.json.gz"):
            try: c = json.load(gzip.open(f))["bt"]["series"]["closes"]
            except Exception: continue
            if not c or len(c) < 400 or any(x is None or x <= 0 for x in c): continue
            c = np.array(c, float); n = len(c); yr = 2021 + (np.arange(n) * 5 // n)
            yield {"d": (c, yr), "w": (c[4::5], yr[4::5]), "m": (c[20::21], yr[20::21])}
        return
    import yfinance as yf
    T = sorted(set(EXTRA)); print("종목 수", len(T))
    for i in range(0, len(T), 30):
        part = T[i:i + 30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t]["Close"].dropna()
                if len(x) < 1500 or (x <= 0).any(): continue
                out = {"d": (x.values.astype(float), x.index.year.values)}
                for k, r in (("w", "W"), ("m", "ME")):
                    try: y = x.resample(r).last().dropna()
                    except Exception: y = x.resample("M").last().dropna()
                    out[k] = (y.values.astype(float), y.index.year.values)
                yield out
            except Exception: continue


def legs(c, TH):
    """각 시점의 (방향, 확정 꼭짓점 목록 끝 6개)  — 미래 안 봄"""
    n = len(c); d = 0; ext = c[0]; ei = 0; P = []; out = [None] * n
    for i in range(1, n):
        x = c[i]
        if d >= 0:
            if x > ext: ext = x; ei = i
            elif x <= ext * (1 - TH): P.append(("H", ei, ext)); d = -1; ext = x; ei = i
            if d == 0 and x >= c[0] * (1 + TH): d = 1
        else:
            if x < ext: ext = x; ei = i
            elif x >= ext * (1 + TH): P.append(("L", ei, ext)); d = 1; ext = x; ei = i
        out[i] = (d, len(P), list(P))
    return out


CFG = {"d": dict(ths=(0.10, 0.20), fw=60, lb=500, nm="일봉", unit="일"),
       "w": dict(ths=(0.15, 0.25), fw=13, lb=100, nm="주봉", unit="주"),
       "m": dict(ths=(0.25, 0.40), fw=6, lb=24, nm="월봉", unit="달")}
R = {}     # (kind, TH, 상승번호) -> [(낙폭, 종가수익, 연도)]
BASE = {}
cnt = 0
for S in load_all():
    cnt += 1
    for k, cf in CFG.items():
        c, yr = S[k]; n = len(c); fw = cf["fw"]
        if n < cf["lb"] + fw + 10: continue
        for i in range(cf["lb"], n - fw - 1, max(1, fw // 12)):
            BASE.setdefault(k, []).append((c[i + 1:i + fw + 1].min() / c[i] - 1, c[i + fw] / c[i] - 1, yr[i]))
        for TH in cf["ths"]:
            st = legs(c, TH); last = {}
            for i in range(cf["lb"], n - fw - 1):
                s = st[i]
                if s is None or s[0] != 1: continue
                P = s[2]
                # 최근 lb 구간 최저 종가 위치 → 그보다 뒤의 L 꼭짓점 개수 = 끝난 조정 횟수
                a = max(0, i - cf["lb"]); bi = a + int(np.argmin(c[a:i + 1]))
                if bi >= i: continue
                nl = sum(1 for q in P if q[0] == "L" and q[1] > bi)
                u = nl + 1                                  # 지금 몇 번째 상승 구간 (바닥 뒤)
                u = min(u, 4)
                key = (k, TH, u)
                if i - last.get(key, -99) < max(3, fw // 2): continue
                last[key] = i
                R.setdefault(key, []).append((c[i + 1:i + fw + 1].min() / c[i] - 1, c[i + fw] / c[i] - 1, yr[i]))


def line(a):
    a = np.array([(x[0], x[1]) for x in a])
    if len(a) < 30: return f"n={len(a):5d} (표본 적음)"
    return f"n={len(a):5d} | -10%↓ {np.mean(a[:,0] <= -.1)*100:3.0f}% -20%↓ {np.mean(a[:,0] <= -.2)*100:3.0f}% 낙폭중앙 {np.median(a[:,0])*100:6.1f}% | 오른 {np.mean(a[:,1] > 0)*100:3.0f}% 중앙 {np.median(a[:,1])*100:+5.1f}%"


print(f"종목 {cnt}개 · 정보 제공용 · 진입=그 날 종가, 이후 일 60 / 주 13 / 월 6 봉\n")
for k, cf in CFG.items():
    print(f"■ {cf['nm']} (이후 {cf['fw']}{cf['unit']}) — 바닥 뒤 '지금 N번째 상승 구간'일 때")
    print("  기준(아무 때):", line(BASE.get(k, [])))
    for TH in cf["ths"]:
        for u in (1, 2, 3, 4):
            L = R.get((k, TH, u), [])
            print(f"  {int(TH*100)}% 되돌림 기준 · {u}번째{'↑' if u == 4 else ''} 상승:", line(L))
            if u == 3 and len(L) >= 60:
                for nm, lo, hi in (("~2009", 0, 2010), ("2010~2019", 2010, 2020), ("2020~", 2020, 3000)):
                    print(f"        └ {nm:10s}", line([x for x in L if lo <= x[2] < hi]))
    print()
