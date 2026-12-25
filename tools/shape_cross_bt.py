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
        hcc=(o+h+l+c)/4; hoo=np.zeros(n); hoo[0]=(o[0]+c[0])/2
        for q in range(1,n): hoo[q]=(hoo[q-1]+hcc[q-1])/2
        hadown = hcc < hoo
        mask = dc & (chop <= 50) & (bx >= 50) & ~hadown & (c > m200)
        j = 255
        while j < n-2:
            if mask[j]:
                ex_ = exits(j, o, c, sl, m50, lo55, n); r55 = ex_["55일 저가"]
                s200 = (m200[j]/m200[j-20]-1)*100
                pk = np.nanmax(m200[j-120:j+1]); s20 = (m200[j]/m200[j-20]-1)*100; s60 = (m200[j-20]/m200[j-80]-1)*100
                if s20 > 0: shp = "200선 상승 중" + (" (최근 꺾였다 재상승)" if pk > m200[j]*1.0 and False else "")
                elif s60 > 0 and pk >= m200[j]*1.02: shp = "200선 올라가다 꺾여 내려가는 중"
                else: shp = "200선 계속 하락 중"
                yr = int(x.index[j].year); per = "2016~2019" if yr <= 2019 else ("2020" if yr == 2020 else "2021 이후")
                for g in (shp, shp + " | " + per, "전체"): rows.append({"kind": "7SMMA×200 돌파", "grp": g, "55일 저가": r55, "기울기<0": ex_["기울기<0"], "50선 이탈": ex_["50선 이탈"]})
                j += 8
            else: j += 1
D = pd.DataFrame(rows)
for (kind, grp), v in D.groupby(["kind", "grp"]):
    for ex in EXS[2:]:
        r = np.array([a[0] for a in v[ex] if not np.isnan(a[0])]); hd = np.array([a[1] for a in v[ex] if not np.isnan(a[0])])
        if len(r) < 15: continue
        print(json.dumps({"종류": kind, "조건": grp, "청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),1), "중앙": round(float(np.median(r)),1), "합계": round(float(r.sum())), "큰손실": round(float((r<=-10).mean()*100),1), "보유": round(float(hd.mean()))}, ensure_ascii=False))

