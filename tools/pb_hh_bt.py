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
FIL = ["필터 없음(신규규칙)", "스윙 5일: 고점↑·저점↑", "스윙 10일: 고점↑·저점↑", "스윙 5일: 저점만↑", "스윙 5일: 고점만↑", "40일 창: 고점↑·저점↑", "60일 창: 고점↑·저점↑", "60일 창: 저점만↑", "[걸러진것] 스윙5일 고점↑·저점↑ 아님", "[걸러진것] 60일 창 고점↑·저점↑ 아님"]
EXS = ["현재(기울기<0)", "50선 이탈", "55일 저가"]
res = {}
def pivots(a, k, hi):
    out = []
    for i in range(k, len(a)-k):
        seg = a[i-k:i+k+1]
        if (hi and a[i] == seg.max()) or ((not hi) and a[i] == seg.min()): out.append(i)
    return out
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
        PH = {k: pivots(h, k, True) for k in (5, 10)}; PL = {k: pivots(l, k, False) for k in (5, 10)}
        def sw(j, k):
            ph = [q for q in PH[k] if q <= j-k][-2:]; pl = [q for q in PL[k] if q <= j-k][-2:]
            if len(ph) < 2 or len(pl) < 2: return None, None
            return h[ph[1]] > h[ph[0]], l[pl[1]] > l[pl[0]]
        def wn(j, W):
            return h[j-W+1:j+1].max() > h[j-2*W+1:j-W+1].max(), l[j-W+1:j+1].min() > l[j-2*W+1:j-W+1].min()
        j = 255
        while j < n-2:
            if not (sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20] and chop[j] <= 50 and t130[j] >= 10 and bx[j] >= 60): j += 1; continue
            a5 = sw(j, 5); a10 = sw(j, 10); w40 = wn(j, 40); w60 = wn(j, 60)
            ok = {FIL[0]: True, FIL[1]: a5[0] is not None and a5[0] and a5[1], FIL[2]: a10[0] is not None and a10[0] and a10[1], FIL[3]: a5[1] is True, FIL[4]: a5[0] is True,
                  FIL[5]: w40[0] and w40[1], FIL[6]: w60[0] and w60[1], FIL[7]: w60[1], FIL[8]: not (a5[0] is not None and a5[0] and a5[1]), FIL[9]: not (w60[0] and w60[1])}
            for ex in EXS:
                e0 = j+1; k = e0; done = False
                while k < n-1:
                    if ex == EXS[0]: stp = sl[k] < 0
                    elif ex == EXS[1]: stp = c[k] < m50[k]
                    else: stp = c[k] < lo55[k]
                    if stp: done = True; break
                    k += 1
                xi = min(k+1, n-1)
                if done:
                    r = float((o[xi]/o[e0]*(1-FEE)**2-1)*100)
                    for f in FIL:
                        if ok[f]: res.setdefault((f, ex), []).append((r, int(xi-e0)))
            j += 8
for f in FIL:
    for ex in EXS:
        v = res.get((f, ex), [])
        if len(v) < 20: continue
        r = np.array([a for a, b in v]); hd = np.array([b for a, b in v]); big = r[r <= -10]
        print(json.dumps({"필터": f, "청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),2), "중앙": round(float(np.median(r)),2), "합계": round(float(r.sum())), "큰손실비율": round(float(len(big)/len(r)*100),1), "큰이익30%": round(float((r>=30).mean()*100),1), "보유": round(float(hd.mean()))}, ensure_ascii=False))
