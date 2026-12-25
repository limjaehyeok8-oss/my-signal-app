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
res = {}
def add(k, r, hold): res.setdefault(k, []).append((r, hold))
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 600: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c)
        m7 = s.rolling(7).mean().values; m20 = s.rolling(20).mean().values; m200 = s.rolling(200).mean().values
        ly = np.log(c); 
        def tr130(j): return np.polyfit(np.arange(130), ly[j-129:j+1], 1)[0]*252*100
        hi = pd.Series(h)
        wk = (pd.Series(c).rolling(40).max().values >= hi.rolling(130).max().shift(40).values)
        for name, cond in (("A 7선눌림(일봉만)", lambda j: True), ("B +주봉 26주고점 돌파(최근40일)", lambda j: wk[j])):
            for ex in ("20선 이탈", "7선 2일 이탈", "20일 보유"):
                j = 255
                while j < n-25:
                    ok = (c[j] > m200[j] and m200[j] > m200[j-20] and m20[j] > m20[j-5] and l[j] <= m7[j] and c[j] >= m7[j] and c[j-1] > m7[j-1] and c[j-2] > m7[j-2] and tr130(j) >= 20 and cond(j))
                    if not ok: j += 1; continue
                    e0 = j+1; k = e0
                    if ex == "20일 보유": k = min(e0+20, n-1)
                    else:
                        while k < n-1:
                            if ex == "20선 이탈" and c[k] < m20[k]: break
                            if ex == "7선 2일 이탈" and c[k] < m7[k] and c[k-1] < m7[k-1]: break
                            k += 1
                    xi = min(k+1, n-1) if ex != "20일 보유" else k
                    r = (o[xi]/o[e0]*(1-FEE)**2-1)*100 if ex != "20일 보유" else (c[k]/o[e0]*(1-FEE)**2-1)*100
                    add((name, ex), float(r), int(xi-e0)); j = max(xi, j+1)
for (name, ex), v in res.items():
    r = np.array([a for a, b in v]); hd = np.array([b for a, b in v])
    print(json.dumps({"조건": name, "청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),2), "중앙": round(float(np.median(r)),2), "큰손실10%": round(float((r<=-10).mean()*100),1), "합계": round(float(r.sum())), "평균보유일": round(float(hd.mean()),1)}, ensure_ascii=False))
