# 급등(장대양봉) 뒤 눌림: 7SMMA가 급등 시작점(장대봉 저가)까지 내려와 만나는 자리에서 진입, 손절=그 저가 이탈 (일봉·주봉 · 정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
FEE = 0.0025
def smma(c, n=7):
    r = np.full(len(c), np.nan); r[n-1] = c[:n].mean()
    for i in range(n, len(c)): r[i] = (r[i-1]*(n-1)+c[i])/n
    return r
def run(tf, WAIT, HOLD, K):
    R = {"급등 다음 날 시가에 바로 매수(손절=장대봉 저가 이탈)": [], "눌림 진입: 7SMMA 터치+장대봉 저가 위(손절=저가 이탈)": [], "눌림 진입 + 7SMMA가 저가 위로 내려옴(수렴)": [], "급등 후 눌림 없이 계속 올라 진입 못 함": []}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                n = len(x)
                if n < (400 if tf == "d" else 150): continue
            except Exception: continue
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; yr = x.index.year.values
            sm = smma(c); atr = pd.Series(np.maximum.reduce([h-l, np.abs(h-np.r_[c[0], c[:-1]]), np.abs(l-np.r_[c[0], c[:-1]])])).rolling(14).mean().values
            last = -99
            for s in range(40, n-WAIT-HOLD-3):
                if not (c[s] > o[s] and c[s]-o[s] >= K*atr[s] and c[s]/c[s-1]-1 >= 0.05): continue
                if s-last < WAIT: continue
                last = s; L = l[s]
                def trade(e_idx):                                        # e_idx 봉의 시가에 진입, 종가가 L 아래로 마감하면 다음 봉 시가 청산, 아니면 HOLD봉 뒤 종가 청산
                    e = o[e_idx]*(1+FEE)
                    for q in range(e_idx, min(n-1, e_idx+HOLD)):
                        if c[q] < L: return o[q+1]*(1-FEE)/e-1
                    return c[min(n-1, e_idx+HOLD)]*(1-FEE)/e-1
                R["급등 다음 날 시가에 바로 매수(손절=장대봉 저가 이탈)"].append((trade(s+1), yr[s]))
                ent = None
                for j in range(s+1, s+1+WAIT):
                    if l[j] <= sm[j]*1.01 and c[j] > L: ent = j; break
                    if c[j] < L: break
                if ent is None or ent+1 >= n-HOLD-1: R["급등 후 눌림 없이 계속 올라 진입 못 함"].append((0.0, yr[s])); continue
                r = trade(ent+1); R["눌림 진입: 7SMMA 터치+장대봉 저가 위(손절=저가 이탈)"].append((r, yr[s]))
                if sm[ent] <= c[s] and sm[ent] >= L*0.97: R["눌림 진입 + 7SMMA가 저가 위로 내려옴(수렴)"].append((r, yr[s]))
    return R
for tf, WAIT, HOLD, K, nm in (("d", 15, 20, 2.0, "일봉(장대양봉=ATR 2배↑ & +5%↑)"), ("w", 8, 13, 1.5, "주봉(장대양봉=ATR 1.5배↑ & +5%↑)")):
    R = run(tf, WAIT, HOLD, K)
    print(f"\n==== {nm} · 진입 후 {HOLD}봉 보유 또는 손절 ====")
    for era, lo in (("전체", 0), ("2015년 이후", 2015)):
        print(f"[{era}]")
        for k, v in R.items():
            a = np.array(v); a = a[a[:, 1] >= lo] if len(a) else a
            if k.startswith("급등 후 눌림 없이"): print(f"  {k:52s} n={len(a)}"); continue
            if len(a) < 60: print(f"  {k:52s} n={len(a)}(적음)"); continue
            r = a[:, 0]; print(f"  {k:52s} n={len(a):5d} | 승률 {(r>0).mean()*100:4.1f}% 평균 {r.mean()*100:5.2f}% 중앙 {np.median(r)*100:5.2f}% | 평균이익 {r[r>0].mean()*100:5.1f}% 평균손실 {r[r<=0].mean()*100:5.1f}% | -10%↓ {np.mean(r<=-0.10)*100:4.1f}%")
