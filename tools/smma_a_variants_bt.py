# 7SMMA 지지 접촉 + 접촉 구간 고정 손절·끝까지 보유(A) 개선 변형 비교 (일봉, 정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
W = """WBA PARA VFC NWL M KSS GPS F AAL UAL CCL NCLH MRNA BNTX PTON ZM DOCU TDOC LUMN CHWY LYFT WBD BIIB VTRS MPW HPQ XRX IPG CLX KHC CAG GIS SJM HRL LULU DG DLTR ENPH SEDG FSLR PLUG RIVN LCID NIO BYND CVNA UPST OPEN PENN DKNG WYNN LVS MGM MAT HAS EL ADM BAX TFC KEY CFG TUP JBLU GME AMC EBAY ETSY W CHPT SPWR RUN SNAP BMBL MTCH PINS ASAN FVRR TWLO PATH BILL OKTA DBX BOX FIVN PYPL INTC""".split()
FEE = 0.0025
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
sp = yf.download("^GSPC", period="max", interval="1d", auto_adjust=True, progress=False)["Close"].squeeze(); spon = (sp > sp.rolling(200).mean())
K = ["A 기본(고정 손절·종가 이탈·끝까지)", "A1 확인 후 진입(접촉 봉 고가 돌파 시 매수)", "A2 시장 필터(S&P500 200일선 위일 때만)", "A3 모멘텀 필터(60일 수익 +10%↑)", "A4 손절에 여유 1%", "A5 시간 손절(10일 안에 +3% 못 가면 정리)", "A6 A1+A2+A4"]
def run(U):
    R = {k: [] for k in K}; HD = {k: [] for k in K}; OUT = []
    for i in range(0, len(U), 30):
        part = U[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if len(x) < 400: continue
            except Exception: continue
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; n = len(c); sm = smma(c); on = spon.reindex(x.index).fillna(False).values; age = 0; busy = -1
            for j in range(70, n-520 if n > 700 else n-30):
                age = age+1 if c[j-1] > sm[j-1] else 0
                if j <= busy or not (age >= 10 and sm[j] > sm[j-3] and l[j] <= sm[j]*1.01 and c[j] > sm[j]): continue
                busy = j+3
                def trade(ent, st, tstop=False):
                    e = o[ent]*(1+FEE)
                    if o[ent] <= st: return None
                    end = min(n-2, ent+500)
                    for q in range(ent, end+1):
                        if c[q] < st: return o[q+1]*(1-FEE)/e-1, q+1-ent
                        if tstop and q-ent+1 >= 10 and c[q]/o[ent]-1 < 0.03 and q-ent+1 == 10: return o[q+1]*(1-FEE)/e-1, q+1-ent
                    return c[end]*(1-FEE)/e-1, end-ent
                def add(k, v):
                    if v: R[k].append(v[0]); HD[k].append(v[1])
                add(K[0], trade(j+1, l[j]))
                _v = trade(j+1, l[j])
                if _v and _v[0] > 5: OUT.append((t, str(x.index[j].date()), round(_v[0], 1), round(float(o[j+1]), 4), _v[1]))
                conf = next((q for q in range(j+1, j+4) if c[q] > h[j]), None)
                v1 = trade(conf+1, l[j]) if conf is not None and conf+1 < n-2 else None
                add(K[1], v1)
                if on[j]: add(K[2], trade(j+1, l[j]))
                if c[j]/c[j-60]-1 >= 0.10: add(K[3], trade(j+1, l[j]))
                add(K[4], trade(j+1, l[j]*0.99))
                add(K[5], trade(j+1, l[j], True))
                if on[j] and conf is not None and conf+1 < n-2: add(K[6], trade(conf+1, l[j]*0.99))
    return R, HD, OUT
for nm, U in (("우량 128개", T), ("부진·하락 종목", [x for x in W if x not in T])):
    R, HD, OUT = run(U); print(f"\n==== {nm} · 일봉 · 끝까지 보유 ====")
    for k in K:
        r = np.array(R[k])
        if len(r) < 100: print(f"  {k} n={len(r)}"); continue
        hi = np.quantile(r, 0.99); tr = r[r <= hi]; w = tr[tr > 0].sum(); ls = -tr[tr <= 0].sum()
        print(f"  {k[:40]:40s} n={len(r):6d} | 승률 {(r>0).mean()*100:4.1f}% 중앙 {np.median(r)*100:6.2f}% 평균 {r.mean()*100:6.2f}% | 상위1% 빼고 평균 {tr.mean()*100:5.2f}% 손익합비 {w/ls:4.2f} | 큰승자(+50%↑) {(r>=0.5).mean()*100:4.1f}% | 하위1% {np.quantile(r,0.01)*100:6.1f}% | 보유 중앙 {np.median(HD[k]):.0f}일")
    print("  [수익 +500% 넘는 A 거래 상위]", sorted(OUT, key=lambda z: -z[2])[:12], "건수", len(OUT))
