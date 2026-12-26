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
PK = [1, 2, 3, 4, 6, 8, 10, 13]; FK = list(range(2, 27, 2)); STEP = 6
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
rows = []; names = []
for t in T:
    try:
        d = yf.download(t, start="1990-01-01", interval="1wk", auto_adjust=True, progress=False)
        d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
        d = d.dropna(subset=["Close", "High"])
    except Exception: continue
    if len(d) < 120: continue
    c = d.Close.values; h = d.High.values; n = len(c); r = wilder(c); wr = np.diff(c, prepend=c[0]) / np.maximum(c, 1e-9)
    names.append(t); ti = len(names) - 1
    for i in range(55, n-26, STEP):
        hi = h[i-51:i+1].max(); m40 = c[i-39:i+1].mean(); vol = float(np.std(np.diff(c[i-26:i+1]) / c[i-26:i][:len(c[i-26:i])]) * np.sqrt(52))
        f = [c[i-k]/c[i]-1 for k in PK] + [c[i]/hi-1, r[i], c[i]/m40-1, vol]
        lo0 = max(0, i-155); f += [c[i-26]/c[i]-1, c[i-52]/c[i]-1, c[i]/h[lo0:i+1].max()-1, c[i]/c[max(0,i-51):i+1].min()-1]   # 6개월·1년 전 대비, 3년 고점 대비, 1년 저점 대비
        fut = [c[i+k]/c[i]-1 for k in FK]
        ym = d.index[i].year*100 + d.index[i].month
        rows.append([ti, ym] + [round(x, 2) for x in f] + [round(x*1000) for x in fut])
NF = 16
arr = np.array([x[2:2+NF] for x in rows], float)
mu = arr.mean(0); sd = arr.std(0) + 1e-9
out = {"nf": NF, "names": names, "pk": PK, "fk": FK, "mu": [round(x, 4) for x in mu], "sd": [round(x, 4) for x in sd], "n": len(rows), "rows": rows}
print(json.dumps(out, separators=(",", ":")))
