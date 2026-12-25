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
EXS = ["기울기<0", "50선 이탈", "55일 저가"]
rows = []
def smma(a, p=7):
    o = np.full(len(a), np.nan)
    if len(a) < p: return o
    o[p-1] = a[:p].mean()
    for i in range(p, len(a)): o[i] = (o[i-1]*(p-1)+a[i])/p
    return o
def exits(j, o, c, sl, m50, lo55, n):
    out = {}
    e0 = j+1
    for ex in EXS:
        k = e0; done = False
        while k < n-1:
            stp = (sl[k] < 0) if ex == EXS[0] else ((c[k] < m50[k]) if ex == EXS[1] else (c[k] < lo55[k]))
            if stp: done = True; break
            k += 1
        xi = min(k+1, n-1); out[ex] = (float((o[xi]/o[e0]*(1-FEE)**2-1)*100) if done else np.nan, xi-e0)
    return out
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 800: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c)
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c); w = np.arange(130)-64.5; t130 = np.full(n, np.nan); t130[129:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        newf = (chop <= 50) & (t130 >= 10) & (bx >= 60)
        rise = np.zeros(n, bool); rise[20:] = m200[20:] > m200[:-20]
        dm = smma(c); dc = np.zeros(n, bool); dc[1:] = (dm[1:] > m200[1:]) & (dm[:-1] <= m200[:-1])
        hi250 = pd.Series(h).rolling(250).max().shift(1).values
        hcc=(o+h+l+c)/4; hoo=np.zeros(n); hoo[0]=(o[0]+c[0])/2
        for q in range(1,n): hoo[q]=(hoo[q-1]+hcc[q-1])/2
        mask = dc & (chop <= 50) & (bx >= 50) & ~(hcc < hoo)
        j = 255
        while j < n-130:
            if mask[j]:
                H = hi250[j]; e0 = j+1; ep = o[e0]; dist = (1-c[j]/H)*100
                R = min(n-1, e0+250); seg_c = c[e0:R+1]; seg_h = h[e0:R+1]
                brk = next((k for k in range(len(seg_c)) if seg_c[k] > H), None)
                dn20 = next((k for k in range(len(seg_c)) if seg_c[k] < ep*0.80), None)
                dn10 = next((k for k in range(len(seg_c)) if seg_c[k] < ep*0.90), None)
                full = (R-e0) >= 250
                if full:
                    fin = (seg_c[-1]/ep-1)*100; mx = (seg_h.max()/ep-1)*100
                    px55 = None
                for k in range(1, len(seg_c)):
                    jj = e0+k-1
                    if jj >= 55 and c[jj] < lo55[jj]: px55 = (o[min(jj+1,n-1)]/ep*(1-FEE)**2-1)*100; break
                rows.append({"yr": int(x.index[j].year), "x55": px55 if px55 is not None else (seg_c[-1]/ep-1)*100, "d": dist, "brk": brk is not None, "brk120": brk is not None and brk <= 120, "dn20": dn20 is not None, "dn10": dn10 is not None,
                      "dn20first": dn20 is not None and (brk is None or dn20 < brk), "fin": fin, "mx": mx, "rng": bool(abs(fin) < 15 and mx < 25 and dn20 is None)})
                j += 20
            else: j += 1
D = pd.DataFrame(rows)
def rep(name, v):
    if len(v) < 10: return
    print(json.dumps({"구간": name, "55일저가청산 승률": round((v.x55>0).mean()*100), "평균": round(v.x55.mean(),1), "중앙": round(v.x55.median(),1)}, ensure_ascii=False))
    print(json.dumps({"구간": name, "n": len(v), "1년안에 전고점 돌파": round(v.brk.mean()*100), "돌파(4개월내)": round(v.brk120.mean()*100), "-20% 이탈": round(v.dn20.mean()*100), "-20%가 돌파보다 먼저": round(v.dn20first.mean()*100), "횡보로 끝남(±15%·고점+25%미만)": round(v.rng.mean()*100), "1년뒤 평균": round(v.fin.mean(),1), "1년뒤 중앙": round(v.fin.median(),1), "1년뒤 플러스": round((v.fin>0).mean()*100), "최고점 평균": round(v.mx.mean(),1)}, ensure_ascii=False))
rep("전체", D)
for a, b in ((-99,5),(5,15),(15,25),(25,40),(40,200)):
    rep("1년 고점 대비 %d~%d%% 아래" % (max(a,0), b), D[(D.d>=a)&(D.d<b)])

for yr, v in D.groupby("yr"): rep("진입 %d년" % yr, v)
