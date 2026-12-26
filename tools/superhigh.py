# 비슷한 과거 모양 라이브러리: 주봉 윈도우(특징 12개) + 이후 26주 경로(2주 간격 13점). 정보 제공용
import yfinance as yf, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
EXTRA = """AAOI LITE COHR CIEN VIAV JNPR CMGI EBAY YHOO AOL LVLT SUNW LU NT EMC BRCM XLNX JDSU SEBL AMCC RFMD BVSN ARBA INKT PCLN MSTR SMCI
PTON ZM DOCU CVNA UPST TDOC BYND GME AMC RIVN LCID NKLA FSR WE OPEN CLOV SPCE PLUG FCEL BLNK RUN ENPH SEDG TLRY CGC ACB BBBY SIVB SIVBQ FRC FRCB SBNY CS LEHMQ WM WAMUQ GM F AIG FNMA FMCC CFC MER BSC
^IXIC ^N225 ^GSPC BTC-USD ETH-USD MARA RIOT CLSK DWAC TTCF HYLN CHPT STEM QS LAZR LI NIO XPEV BABA JD BIDU PDD TME""".split()
T = list(dict.fromkeys(T + "MPWR SHOP RBRK ZETA HUM IQV MSI PG CSCO LLY ARM SNDK DELL".split() + EXTRA))

def wilder(c, n=14):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; u = max(d, 0); dn = max(-d, 0)
        if i <= n:
            g += u; l += dn
            if i < n: continue
            g /= n; l /= n
        else: g = (g*(n-1)+u)/n; l = (l*(n-1)+dn)/n
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r
rows = []
for t in T:
    try:
        d = yf.download(t, start="1990-01-01", interval="1wk", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]; d = d.dropna(subset=["Close", "High", "Low"])
    except Exception: continue
    if len(d) < 120: continue
    c = d.Close.values; h = d.High.values; lo = d.Low.values; n = len(c); r = wilder(c); s = pd.Series(c)
    ma = s.rolling(20).mean().values; sd = s.rolling(20).std(ddof=0).values; up = ma + 2*sd
    m40 = s.rolling(40).mean().values; last = -99; cnt = 0
    for i in range(60, n-26):
        sup = r[i] >= 80 and h[i] >= up[i]; weak = (not sup) and r[i] >= 70 and h[i] >= up[i]
        kind = 0
        if sup:
            cnt = cnt + 1 if i - last <= 5 else 1; last = i; kind = 1 if cnt == 1 else 2   # 1=연속의 첫번째, 2=연속 2번째 이상
        elif weak: kind = 3
        rows.append((t, i, kind, c[i+4]/c[i]-1, c[i+13]/c[i]-1, c[i+26]/c[i]-1, lo[i+1:i+14].min()/c[i]-1, c[i]/m40[i]-1 if not np.isnan(m40[i]) else 0, d.index[i].year))
D = pd.DataFrame(rows, columns=["t", "i", "k", "f4", "f13", "f26", "mn13", "gap", "yr"])
def rep(nm, g):
    if len(g) < 30: print(nm, "n", len(g)); return
    print("%-26s n%6d | 4주 중앙 %+5.1f%% 내려있음 %3.0f%% | 13주 중앙 %+5.1f%% 내려있음 %3.0f%% | 26주 중앙 %+5.1f%% 내려있음 %3.0f%% | 13주 안 최저 중앙 %+5.1f%% -10%%이하 %3.0f%% -20%%이하 %3.0f%%" % (nm, len(g), g.f4.median()*100, (g.f4<0).mean()*100, g.f13.median()*100, (g.f13<0).mean()*100, g.f26.median()*100, (g.f26<0).mean()*100, g.mn13.median()*100, (g.mn13<=-.1).mean()*100, (g.mn13<=-.2).mean()*100))
print("주봉 초고점(RSI14 80↑ + 볼린저 상단) 뒤 · 종목 %d개 · 표본 %d" % (D.t.nunique(), len(D)))
rep("아무 주(기준)", D)
rep("초고점 전체", D[D.k.isin([1, 2])]); rep("  연속 첫 번째 🔥", D[D.k == 1]); rep("  연속 2번째 이상 🔥🔥", D[D.k == 2])
rep("약한 고점(RSI70~80)", D[D.k == 3])
x = D[D.k == 1]; print()
rep("🔥첫번째·40주선 +30%↑", x[x.gap >= .3]); rep("🔥첫번째·40주선 +30%↓", x[x.gap < .3]); rep("🔥첫번째·40주선 +60%↑", x[x.gap >= .6])
print("\n시기별 🔥첫번째")
for a, b in [(1990, 2002), (2003, 2014), (2015, 2027)]: rep("%d~%d" % (a, b), x[(x.yr >= a) & (x.yr <= b)])

BUST = set("LU EMC INKT PTON ZM DOCU CVNA UPST TDOC BYND GME AMC RIVN LCID OPEN CLOV SPCE PLUG FCEL BLNK RUN ENPH SEDG TLRY CGC ACB FRCB SBNY WM AIG FNMA FMCC HYLN CHPT STEM QS MARA RIOT".split())
print("\n=== 망한·버블 꺼진 종목 vs 살아남은 종목 (🔥 연속 첫 번째 + 2번째 이상 모두) ===")
y = D[D.k.isin([1, 2])]; b = y.t.isin(BUST)
rep("살아남은 종목", y[~b]); rep("망한/버블 종목", y[b])
rep("망한/버블 종목 🔥첫번째", y[b & (y.k == 1)]); rep("망한/버블 종목 아무 주(기준)", D[D.t.isin(BUST)])
print("\n=== 지수 (닷컴·일본) ===")
for t in ["^IXIC", "^N225", "BTC-USD", "ETH-USD"]:
    rep(t + " 🔥", y[y.t == t])
z = y[(y.t == "^IXIC") & (y.yr.isin([1999, 2000]))]; rep("나스닥 1999~2000", z)
z = y[(y.t == "^N225") & (y.yr <= 1990)]; rep("니케이 ~1990", z)
