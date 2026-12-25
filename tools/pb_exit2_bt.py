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
EX = ["1 20선 기울기<0 (현재)", "2 종가<20선", "3 종가<50선", "4 20일 저가 이탈", "5 55일 저가 이탈", "6 고점대비 -15%", "7 고점대비 -20%", "8 샹들리에 3ATR",
      "9 기울기<0 + 손절-10%", "10 50선 이탈 + 손절-10%", "11 55일저가 + 손절-10%", "12 고점-15% + 손절-10%", "13 50선 이탈 + 손절-8%"]
ENT = ["신규규칙(눌림)", "골든크로스만", "골든크로스+횡보50", "골든크로스+신규규칙필터"]
res = {}
def smma(a, p=7):
    o = np.full(len(a), np.nan); o[p-1] = a[:p].mean()
    for i in range(p, len(a)): o[i] = (o[i-1]*(p-1)+a[i])/p
    return o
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
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values; sm7 = smma(c)
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); atr = pd.Series(tr).rolling(22).mean().values
        lo20 = pd.Series(l).rolling(20).min().shift(1).values; lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c); w = np.arange(130)-64.5; t130 = np.full(n, np.nan); t130[129:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        wcl = x["Close"].resample("W-FRI").last().dropna(); w20 = wcl.rolling(20).mean(); wlab = wcl.index.values
        wi = np.searchsorted(wlab, x.index.values, side="right")-1; wok = np.array([(q >= 20 and wcl.values[q] > w20.values[q]) for q in wi])
        al = (sm7 > m20) & (m20 > m200) & (c > m200)
        ent = {}
        base = (c > m200) & (np.r_[np.nan, m200[:-1]] == np.r_[np.nan, m200[:-1]])
        rise = np.zeros(n, bool); rise[20:] = m200[20:] > m200[:-20]
        cross = np.zeros(n, bool); cross[1:] = (sl[1:] >= 1) & (sl[:-1] < 1)
        newf = (chop <= 50) & (t130 >= 10) & (bx >= 60)
        ent[ENT[0]] = cross & (c > m200) & rise & newf
        first = np.zeros(n, bool)
        for q in range(15, n): first[q] = al[q] and not al[q-15:q].any()
        gc = first & rise & wok
        ent[ENT[1]] = gc; ent[ENT[2]] = gc & (chop <= 50); ent[ENT[3]] = gc & newf
        for en, mask in ent.items():
            for ex in EX:
                if en != ENT[0] and ex[0] not in ("1 ", "5 ") and ex[:2] not in ("1 ", "5 "): continue
                j = 255
                while j < n-2:
                    if not mask[j]: j += 1; continue
                    e0 = j+1; k = e0; pk = c[j]; done = False; ent_p = o[e0]
                    while k < n-1:
                        pk = max(pk, c[k]); e = ex.split(" ")[0]; stop = False
                        hs10 = c[k] <= ent_p*0.90; hs8 = c[k] <= ent_p*0.92
                        if e == "1": stop = sl[k] < 0
                        elif e == "2": stop = c[k] < m20[k]
                        elif e == "3": stop = c[k] < m50[k]
                        elif e == "4": stop = c[k] < lo20[k]
                        elif e == "5": stop = c[k] < lo55[k]
                        elif e == "6": stop = c[k] < pk*0.85
                        elif e == "7": stop = c[k] < pk*0.80
                        elif e == "8": stop = c[k] < np.max(h[e0:k+1]) - 3*atr[k]
                        elif e == "9": stop = sl[k] < 0 or hs10
                        elif e == "10": stop = c[k] < m50[k] or hs10
                        elif e == "11": stop = c[k] < lo55[k] or hs10
                        elif e == "12": stop = c[k] < pk*0.85 or hs10
                        elif e == "13": stop = c[k] < m50[k] or hs8
                        if stop: done = True; break
                        k += 1
                    xi = min(k+1, n-1)
                    if done: res.setdefault((en, ex), []).append((float((o[xi]/ent_p*(1-FEE)**2-1)*100), int(xi-e0)))
                    j = max(xi, j+1)
for (en, ex), v in res.items():
    r = np.array([a for a, b in v]); hd = np.array([b for a, b in v]); big = r[r <= -10]; los = r[r < 0]
    print(json.dumps({"진입": en, "청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),2), "중앙": round(float(np.median(r)),2), "합계": round(float(r.sum())), "보유일": round(float(hd.mean()),1), "하루평균%": round(float(r.sum()/hd.sum()),3), "큰손실비율": round(float(len(big)/len(r)*100),1), "큰손실평균": round(float(big.mean()),1) if len(big) else None, "손실평균": round(float(los.mean()),1), "최악": round(float(r.min()),1), "큰이익30%": round(float((r>=30).mean()*100),1)}, ensure_ascii=False))
