# 기존 128개(우량 위주) vs 부진·하락 종목 묶음 비교 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
W = """WBA PARA PSKY VFC NWL M KSS GPS F AAL UAL CCL NCLH MRNA BNTX PTON ZM DOCU TDOC LUMN CHWY LYFT WBD BIIB VTRS MPW HPQ XRX IPG CLX KHC CAG GIS SJM HRL LULU DG DLTR ENPH SEDG FSLR PLUG RIVN LCID NIO BYND CVNA UPST OPEN PENN DKNG WYNN LVS MGM MAT HAS EL ADM BAX TFC KEY CFG NYCB TUP SAVE JBLU BBBY GME AMC EBAY ETSY W CHPT STEM SPWR RUN NKLA FUBO SNAP BMBL MTCH PINS ASAN FVRR TWLO PATH BILL OKTA ZI DBX BOX FIVN PYPL INTC""".split()
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
def run(U):
    D = {"d": {"기준": [], "7SMMA 지지 터치": [], "7SMMA 첫 이탈": []}, "w": {"기준": [], "20선 저항": [], "20선 아래·터치 없음": []}}; got = 0
    for i in range(0, len(U), 30):
        part = U[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try: x0 = df[t].dropna(subset=["Open", "High", "Low", "Close"])
            except Exception: continue
            if len(x0) < 400: continue
            got += 1
            for tf in ("d", "w"):
                x = x0 if tf == "d" else x0.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; n = len(c); H = 20 if tf == "d" else 13
                if n < 150: continue
                sm = smma(c); ma = pd.Series(c).rolling(20).mean().values; age = 0; la = lb = ls = -99
                for j in range(60, n-H-1):
                    age = age+1 if c[j-1] > sm[j-1] else 0
                    e = o[j+1]; hi = h[j+1:j+H+1]/e-1; lo = l[j+1:j+H+1]/e-1; rec = (c[j+H]/e-1, lo.min() <= -0.10, hi.max() >= 0.20)
                    if j % 4 == 0: D[tf]["기준"].append(rec)
                    if tf == "d":
                        if age >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j] and j-la >= 5: D["d"]["7SMMA 지지 터치"].append(rec); la = j
                        if age >= 10 and c[j] < sm[j] and j-lb >= 5: D["d"]["7SMMA 첫 이탈"].append(rec); lb = j
                    else:
                        below = (c[j-6:j+1] < ma[j-6:j+1]).sum() >= 6
                        if below and h[j] >= ma[j] and c[j] < o[j] and c[j] < ma[j] and j-la >= 3: D["w"]["20선 저항"].append(rec); la = j
                        elif below and h[j] < ma[j]*0.98 and j-ls >= 3 and j % 2 == 0: D["w"]["20선 아래·터치 없음"].append(rec); ls = j
    return D, got
for nm, U in (("기존 128개 우량 위주", T), ("부진·하락 종목 묶음", [x for x in W if x not in T])):
    D, got = run(U); print(f"\n==== {nm} (데이터 확보 {got}종목) ====")
    for tf, lab in (("d", "일봉 20일 뒤"), ("w", "주봉 13주 뒤")):
        print(f" [{lab}]")
        for k, v in D[tf].items():
            a = np.array(v, dtype=float)
            if len(a) < 50: print(f"   {k:20s} n={len(a)}(적음)"); continue
            r = a[:, 0]; print(f"   {k:20s} n={len(a):6d} | 오름 {(r>0).mean()*100:4.1f}% 중앙 {np.median(r)*100:5.2f}% 평균 {r.mean()*100:5.2f}% | -10%↓ {a[:,1].mean()*100:4.1f}% +20%↑도달 {a[:,2].mean()*100:4.1f}%")
