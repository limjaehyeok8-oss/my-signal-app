# 일목구름 위/안/아래 + 구름 두께·색에 따른 이후 성과 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = 20; S = {}
def add(k, r, dd): S.setdefault(k, []).append((r, dd))
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["High","Low","Close"]); x = x[x.index.year >= 1990]
            if len(x) < 400: continue
        except Exception: continue
        h, l, c = x["High"], x["Low"], x["Close"]; cv = c.values; n = len(cv)
        tk = (h.rolling(9).max()+l.rolling(9).min())/2; kj = (h.rolling(26).max()+l.rolling(26).min())/2
        A = ((tk+kj)/2).shift(26).values; B = ((h.rolling(52).max()+l.rolling(52).min())/2).shift(26).values
        ch = []
        for j in range(80, n-H-1, 3):
            if np.isnan(A[j]) or np.isnan(B[j]): continue
            top, bot = max(A[j], B[j]), min(A[j], B[j]); r = (cv[j+H]/cv[j]-1)*100; dd = (cv[j+1:j+H+1].min()/cv[j]-1)*100
            pos = "구름 위" if cv[j] > top else "구름 아래" if cv[j] < bot else "구름 안"
            thick = (top-bot)/cv[j]*100
            add(pos, r, dd); add("전체", r, dd)
            col = "양운(A>B)" if A[j] >= B[j] else "음운(A<B)"
            add(pos+" · "+col, r, dd)
            if pos != "구름 안": add(pos+" · 두께 "+("5%↑ 두꺼움" if thick >= 5 else "5%↓ 얇음"), r, dd)
            if j >= 1 and not np.isnan(A[j-3]) and not np.isnan(B[j-3]):
                pt, pb = max(A[j-3], B[j-3]), min(A[j-3], B[j-3])
                if cv[j-3] <= pt and cv[j] > top: add("★ 구름 위로 돌파(3봉 사이)", r, dd)
                if cv[j-3] >= pb and cv[j] < bot: add("★ 구름 아래로 이탈(3봉 사이)", r, dd)
print("일목구름 위치별 20일 뒤 (128종목 일봉, 종가 기준)")
for k in sorted(S):
    a = np.array(S[k]); r, dd = a[:,0], a[:,1]
    if len(r) < 200: continue
    print("%-30s n=%6d | 오름 %.1f%% 중앙 %+.2f%% 평균 %+.2f%% | -5%%↓ %.0f%% -10%%↓ %.0f%% | 중앙 낙폭 %.1f%%" % (k, len(r), (r>0).mean()*100, np.median(r), r.mean(), (dd<=-5).mean()*100, (dd<=-10).mean()*100, np.median(dd)))
