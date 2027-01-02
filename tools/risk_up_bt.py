# 하락 위험 표의 같은 칸(흔들림 × 200일선 이격)에서 21거래일(≈30일) 뒤 "오른" 비율. 정보 제공용
import yfinance as yf, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
rows = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="5y", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try: c = df[t]["Close"].dropna().values.astype(float)
        except Exception: continue
        if len(c) < 500 or (c <= 0).any(): continue
        lr = np.diff(np.log(c))
        for j in range(260, len(c) - 22, 3):
            vol = lr[j-20:j].std(ddof=1) * np.sqrt(252); g = c[j] / c[j-199:j+1].mean() - 1
            rows.append((vol, g, c[j+21] > c[j], c[j+1:j+22].min() / c[j] - 1 <= -0.10))
A = np.array(rows, float)
print("종목", len(T), "표본", len(A), "전체: 30일 뒤 오름 %.0f%% · -10%% 닿음 %.0f%%" % (A[:,2].mean()*100, A[:,3].mean()*100))
VE = [0, .2, .3, .4, .6, 99]; GE = [-9, -.1, 0, .2, .4, 99]
print("칸마다: 30일 뒤 오른 비율 / -10% 닿은 비율 (표본 수). 열: 200일선 대비 -10%↓ | -10~0 | 0~20 | 20~40 | 40%↑")
for a, b in zip(VE[:-1], VE[1:]):
    out = []
    for lo, hi in zip(GE[:-1], GE[1:]):
        m = (A[:,0] >= a) & (A[:,0] < b) & (A[:,1] >= lo) & (A[:,1] < hi)
        out.append("%.0f/%.0f(%d)" % (A[m,2].mean()*100, A[m,3].mean()*100, m.sum()) if m.sum() > 150 else "-(%d)" % m.sum())
    print("흔들림 %d~%d%%: " % (a*100, min(b,9.99)*100) + "  ".join(out))
