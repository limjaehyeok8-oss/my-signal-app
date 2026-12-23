# 20이평선 괴리율 구간별 이후 조정 확률 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def run(tf, H):
    rows = []
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"High": "max", "Low": "min", "Close": "last"}).dropna()
                if len(x) < 300: continue
            except Exception: continue
            c, l = x["Close"].values, x["Low"].values; n = len(c)
            ma = pd.Series(c).rolling(20).mean().values
            for j in range(80, n-H-1, 2 if tf == "d" else 1):
                rows.append((c[j]/ma[j]-1, c[j+H]/c[j]-1, l[j+1:j+H+1].min()/c[j]-1))
    return np.array(rows, dtype=float)
for tf, H, nm, edges in (("d", 10, "일봉 10일", [(-9, 0), (0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 999)]), ("w", 4, "주봉 4주", [(0, 10), (10, 20), (20, 30), (30, 50), (50, 999)])):
    A = run(tf, H); print(f"\n==== {nm} · 괴리 구간별 손익 구조 ====")
    for lo_, hi_ in edges:
        s_ = A[(A[:, 0]*100 >= lo_) & (A[:, 0]*100 < hi_)]
        if len(s_) < 100: continue
        r = s_[:, 1]; w = r[r > 0]; ls = r[r <= 0]; mdd = s_[:, 2]
        lab = "아래" if hi_ == 0 else (f"+{lo_}~{hi_}%" if hi_ < 999 else f"+{lo_}%↑")
        print(f"  {lab:9s} n={len(s_):6d} | 승률 {(r>0).mean()*100:4.1f}% 평균이익 {w.mean()*100:5.2f}% 평균손실 {ls.mean()*100:6.2f}% 손익비 {w.mean()/abs(ls.mean()):4.2f} | 기대값 {r.mean()*100:5.2f}% | 하위10% {np.quantile(r,0.1)*100:6.1f}% 하위1% {np.quantile(r,0.01)*100:6.1f}% | 중간최저 중앙 {np.median(mdd)*100:5.1f}% 하위10% {np.quantile(mdd,0.1)*100:6.1f}%")
