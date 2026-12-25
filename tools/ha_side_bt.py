# 지금 눌림 매수 규칙을 과거 차트에 적용한 사례 (횡보 필터 통과 vs 걸러진 것) → 앱 '백테스트' 탭에서 5개씩 확인. 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
def ha(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(o)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(o)): ho[i] = (ho[i-1]+hc[i-1])/2
    return hc > ho
rows = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 800: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c); idx = x.index
        m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values; g = ha(o, h, l, c)
        hi250 = pd.Series(h).rolling(250).max().values; lo250 = pd.Series(l).rolling(250).min().values
        hold = False; j0 = None
        for j in range(1, n-1):
            be = g[j] and not g[j-1] and c[j] > m20[j]; se = (not g[j]) and g[j-1] and c[j] < m20[j]
            if not hold and be and j >= 500:
                hold = True; j0 = j
            elif hold and se:
                hold = False; e0 = j0+1; xi = j+1
                f = {"t": t, "d": idx[j0], "ret": float((o[xi]/o[e0]*(1-FEE)**2-1)*100),
                     "r1y": float((c[j0]/c[j0-250]-1)*100), "r2y": float((c[j0]/c[j0-500]-1)*100), "bx": float((hi250[j0]/lo250[j0]-1)*100),
                     "m200s": float((m200[j0]/m200[j0-60]-1)*100), "v200": float((c[j0]/m200[j0]-1)*100)}
                for H in (60, 120):
                    f["h%d" % H] = float((c[e0+H]/o[e0]-1)*100) if e0+H < n else np.nan
                rows.append(f)
D = pd.DataFrame(rows); print("전체 신호", len(D))
DEF = {"A 1년·2년 수익률 모두 ±15% 이내": (D.r1y.abs() <= 15) & (D.r2y.abs() <= 25), "B 1년 박스폭 50% 미만": D.bx < 50, "C 200선 평평(60일 ±3%) & 200선과 ±10%": (D.m200s.abs() <= 3) & (D.v200.abs() <= 10), "D 2년 수익률 0 이하": D.r2y <= 0, "E 1년 수익률 10% 미만": D.r1y < 10}
def line(v, lab):
    r = v.ret; return {"그룹": lab, "n": len(v), "신호청산 승률": round(float((r > 0).mean()*100), 1), "평균": round(float(r.mean()), 2), "중앙": round(float(r.median()), 2), "합계": round(float(r.sum())), "큰손실": round(float((r <= -10).mean()*100), 1), "60일 보유 평균": round(float(v.h60.mean()), 1), "120일 보유 평균": round(float(v.h120.mean()), 1)}
print(json.dumps(line(D, "전체"), ensure_ascii=False))
for k, m in DEF.items():
    print(json.dumps(line(D[m], "[장기횡보] " + k), ensure_ascii=False)); print(json.dumps(line(D[~m], "[그 외] " + k), ensure_ascii=False))
