# 초고점(주봉 RSI14>=80 + 고가>=볼린저상단) 과거 사례 차트용 JSON (앱 '백테스트' 탭). 128개 미국 종목, 사례마다 신호 전 52주~후 26주 주봉 종가(신호 주=100)·RSI.
# n=몇 번째(5주 안에 이어지면 한 번, 52주 넘게 조용했으면 1번째부터 다시), dd=신호 다음 주 시가 대비 26주 안 최저, r26=26주 뒤 수익률
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def wilder(c, L):
    r = np.full(len(c), 50.0); g = l = 0.0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; up = max(d, 0); dn = max(-d, 0)
        if i <= L:
            g += up; l += dn
            if i < L: continue
            g /= L; l /= L
        else: g = (g*(L-1)+up)/L; l = (l*(L-1)+dn)/L
        r[i] = 100 if l == 0 else 100-100/(1+g/l)
    return r
def ha(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(c)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(c)): ho[i] = (ho[i-1]+hc[i-1])/2
    return ho, hc
import json, sys
out = []
for i in range(0, len(T), 40):
    part = T[i:i+40]
    try: df = yf.download(part, period="max", interval="1wk", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Close", "High", "Low", "Open"]); dts = [d.strftime("%Y-%m-%d") for d in x.index]
            x = x.iloc[:-1]; dts = dts[:-1]
            if len(x) < 150: continue
            o = x.Open.to_numpy(); h = x.High.to_numpy(); l = x.Low.to_numpy(); c = x.Close.to_numpy(); n = len(c)
            r14 = wilder(c, 14); hv = np.zeros(n, int)
            for k in range(20, n):
                w = c[k-19:k+1]; mu = w.mean(); sd = w.std(ddof=1)
                if h[k] >= mu+2*sd and r14[k] >= 80: hv[k] = 1
            ep = []; k = 0
            while k < n:
                if not hv[k]: k += 1; continue
                e = k; q = k; bi = k
                while q < n and q-e <= 4:
                    if hv[q]:
                        e = q
                        if h[q] >= h[bi]: bi = q
                    q += 1
                ep.append((bi, e)); k = e+1
            cnt = 0; lastend = -99
            for (bi, e) in ep:
                if e - lastend > 52: cnt = 0
                cnt += 1; lastend = e
                if bi < 60: continue
                s0 = bi-52; e1 = min(n-1, bi+26); base = c[bi]
                cc = [round(float(v/base*100), 1) for v in c[s0:e1+1]]; rr = [int(round(float(v))) for v in r14[s0:e1+1]]
                e0 = o[bi+1] if bi+1 < n else None
                dd = round(float(l[bi+1:bi+27].min()/e0*100-100), 1) if e0 and bi+1 < n else None
                r26 = round(float(c[bi+26]/e0*100-100), 1) if e0 and bi+26 < n else None
                out.append({"s": t, "d": dts[bi], "n": min(cnt, 4), "k": 52, "c": cc, "r": rr, "dd": dd, "r26": r26, "w": n-1-bi})
        except Exception as ex: print("오류", t, repr(ex), file=sys.stderr)
out.sort(key=lambda z: z["d"], reverse=True)
rep = [z for z in out if z["n"] >= 2]; fst = [z for z in out if z["n"] == 1][:150]
cases = sorted(rep + fst, key=lambda z: z["d"], reverse=True)
print(json.dumps({"n": len(out), "cases": cases}, separators=(",", ":"), ensure_ascii=False))
