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
        d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d>0,d,0)).ewm(alpha=1/14, adjust=False).mean().values; dn = pd.Series(np.where(d<0,-d,0)).ewm(alpha=1/14, adjust=False).mean().values
        rsi = 100-100/(1+up/np.where(dn==0,1e-9,dn))
        hc = (o+h+l+c)/4; ho = np.zeros(n); ho[0]=(o[0]+c[0])/2
        for q in range(1,n): ho[q]=(ho[q-1]+hc[q-1])/2
        hadown = hc < ho
        W = x.resample("W-FRI").agg({"Open":"first","High":"max","Low":"min","Close":"last"}).dropna(); wn=len(W)
        whc=(W.Open+W.High+W.Low+W.Close).values/4; who=np.zeros(wn); who[0]=(W.Open.values[0]+W.Close.values[0])/2
        for q in range(1,wn): who[q]=(who[q-1]+whc[q-1])/2
        wdown_w = whc < who
        wi = pd.Series(np.arange(wn), index=W.index).reindex(x.index, method="bfill").fillna(wn-1).astype(int).values
        wdown = wdown_w[wi]
        ext = (c/m20-1)*100
        r30 = pd.Series(rsi).rolling(30).max().shift(1).values; h20 = pd.Series(c).rolling(20).max().values
        div = (c >= h20*0.99) & (rsi < r30-5)
        for kind, mask in (("눌림", (sl >= 1) & (np.r_[np.nan, sl[:-1]] < 1) & (c > m200) & rise & newf), ("7SMMA×200일선", dc & (chop <= 50))):
            j = 255
            while j < n-2:
                if mask[j]:
                    ex_ = exits(j, o, c, sl, m50, lo55, n)
                    fl = {"RSI>=70": rsi[j]>=70, "RSI>=75": rsi[j]>=75, "RSI>=80": rsi[j]>=80, "일봉HA음봉": hadown[j], "주봉HA음봉": wdown[j], "하락다이버전스": bool(div[j]), "20선이격>=10%": ext[j]>=10, "20선이격>=15%": ext[j]>=15}
                    fl["과열아무거나(RSI75/HA음봉/다이버전스)"] = fl["RSI>=75"] or fl["일봉HA음봉"] or fl["하락다이버전스"]
                    for k, v in fl.items():
                        for g in ("걸러짐" if v else "통과",):
                            rows.append({"kind": kind, "grp": k+" "+g, **{ex: ex_[ex] for ex in EXS[::2]}})
                    rows.append({"kind": kind, "grp": "전체", **{ex: ex_[ex] for ex in EXS[::2]}})
                    j += 8
                else: j += 1
D = pd.DataFrame(rows)
for (kind, grp), v in D.groupby(["kind", "grp"]):
    for ex in EXS[::2]:
        r = np.array([a[0] for a in v[ex] if not np.isnan(a[0])]); hd = np.array([a[1] for a in v[ex] if not np.isnan(a[0])])
        if len(r) < 15: continue
        print(json.dumps({"종류": kind, "조건": grp, "청산": ex, "n": len(r), "승률": round(float((r>0).mean()*100),1), "평균": round(float(r.mean()),1), "합계": round(float(r.sum())), "큰손실": round(float((r<=-10).mean()*100),1), "보유": round(float(hd.mean()))}, ensure_ascii=False))

