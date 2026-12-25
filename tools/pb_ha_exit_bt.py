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
EXS = ["현재(기울기<0)", "일봉 HA 음봉전환 + 종가<20선 (일반 매도)", "주봉 HA 음봉 전환", "주봉 HA 음봉 전환 + 종가<40주선", "월봉 HA 음봉 마감", "주봉 HA 음봉 + 일봉 20선 아래", "종가<50선", "55일 저가"]
def ha(o, h, l, c):
    hc = (o+h+l+c)/4; ho = np.zeros(len(o)); ho[0] = (o[0]+c[0])/2
    for i in range(1, len(o)): ho[i] = (ho[i-1]+hc[i-1])/2
    return hc > ho
res = {e: [] for e in EXS}
def per(x, rule):
    ohlc = x.resample(rule).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    pos = pd.Series(np.arange(len(x)), index=x.index).resample(rule).last().dropna().astype(int).values
    return ohlc, pos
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
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c); w = np.arange(130)-64.5; t130 = np.full(n, np.nan); t130[129:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        ent = np.zeros(n, bool); ent[1:] = (sl[1:] >= 1) & (sl[:-1] < 1); ent &= (c > m200) & (chop <= 50) & (t130 >= 10) & (bx >= 60); ent[20:] &= (m200[20:] > m200[:-20])
        dg = ha(o, h, l, c); dflip = np.zeros(n, bool); dflip[1:] = dg[:-1] & ~dg[1:]
        wo, wp = per(x, "W-FRI"); wg = ha(wo.Open.values, wo.High.values, wo.Low.values, wo.Close.values); w40 = wo.Close.rolling(40).mean().values
        wflip = np.zeros(n, bool); wred = np.zeros(n, bool); wbelow40 = np.zeros(n, bool)
        for q in range(1, len(wp)):
            if q < len(wg): wred[wp[q]] = not wg[q]; wflip[wp[q]] = wg[q-1] and not wg[q]; wbelow40[wp[q]] = (not np.isnan(w40[q])) and wo.Close.values[q] < w40[q]
        try: mo, mp = per(x, "ME")
        except Exception: mo, mp = per(x, "M")
        mg = ha(mo.Open.values, mo.High.values, mo.Low.values, mo.Close.values); mred = np.zeros(n, bool)
        for q in range(len(mp)): mred[mp[q]] = not mg[q]
        wredstate = np.zeros(n, bool); cur = False
        for q in range(n):
            if wred[q] or wflip[q]: pass
        j = 255
        while j < n-2:
            if not ent[j]: j += 1; continue
            for ex in EXS:
                e0 = j+1; k = e0; done = False
                while k < n-1:
                    if ex == EXS[0]: stp = sl[k] < 0
                    elif ex == EXS[1]: stp = dflip[k] and c[k] < m20[k]
                    elif ex == EXS[2]: stp = wflip[k]
                    elif ex == EXS[3]: stp = wflip[k] and wbelow40[k]
                    elif ex == EXS[4]: stp = mred[k]
                    elif ex == EXS[5]: stp = wred[k] and c[k] < m20[k]
                    elif ex == EXS[6]: stp = c[k] < m50[k]
                    else: stp = c[k] < lo55[k]
                    if stp: done = True; break
                    k += 1
                xi = min(k+1, n-1)
                if done: res[ex].append((float((o[xi]/o[e0]*(1-FEE)**2-1)*100), int(xi-e0)))
            j += 8
for ex in EXS:
    v = res[ex]; r = np.array([a for a, b in v]); hd = np.array([b for a, b in v]); big = r[r <= -10]
    print(json.dumps({"청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),1), "중앙": round(float(np.median(r)),1), "합계": round(float(r.sum())), "큰손실": round(float(len(big)/len(r)*100),1), "큰손실평균": round(float(big.mean()),1) if len(big) else None, "큰이익30": round(float((r>=30).mean()*100),1), "보유일": round(float(hd.mean())), "하루평균%": round(float(r.sum()/hd.sum()),3)}, ensure_ascii=False))
