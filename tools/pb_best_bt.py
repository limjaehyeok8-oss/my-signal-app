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
import itertools
spy = yf.download("SPY", period="max", interval="1d", auto_adjust=True, progress=False)
if isinstance(spy.columns, pd.MultiIndex): spy.columns = spy.columns.get_level_values(0)
sc = spy["Close"]; s200 = sc.rolling(200).mean()
rows = []
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open","High","Low","Close"]); x = x[x.index.year >= 2015]
            if len(x) < 800: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open","High","Low","Close")]; n = len(c); s = pd.Series(c); idx = x.index
        m20 = s.rolling(20).mean().values; m50 = s.rolling(50).mean().values; m200 = s.rolling(200).mean().values
        sl = np.full(n, np.nan); sl[24:] = m20[24:]/s.shift(5).rolling(20).mean().values[24:]*100-100
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))
        st = pd.Series(tr).rolling(30).sum().values; hh = pd.Series(h).rolling(30).max().values; ll = pd.Series(l).rolling(30).min().values
        chop = 100*np.log10(st/(hh-ll))/np.log10(30); lo55 = pd.Series(l).rolling(55).min().shift(1).values
        ly = np.log(c)
        def slope(wn):
            w = np.arange(wn)-(wn-1)/2; o_ = np.full(n, np.nan); o_[wn-1:] = np.convolve(ly, w[::-1], "valid")/np.sum(w**2)*252*100; return o_
        t130 = slope(130); t60 = slope(60)
        bx = np.full(n, np.nan); bx[249:] = (pd.Series(h).rolling(250).max().values[249:]/pd.Series(l).rolling(250).min().values[249:]-1)*100
        hi500 = pd.Series(h).rolling(500).max().values
        spc = sc.reindex(idx, method="ffill").values; sp200 = s200.reindex(idx, method="ffill").values
        j = 500
        while j < n-2:
            if not (sl[j] >= 1 and sl[j-1] < 1 and c[j] > m200[j] and m200[j] > m200[j-20]): j += 1; continue
            e0 = j+1; r_ = {}
            for ex in ("slope", "m50", "lo55"):
                k = e0; done = False
                while k < n-1:
                    stp = (sl[k] < 0) if ex == "slope" else ((c[k] < m50[k]) if ex == "m50" else (c[k] < lo55[k]))
                    if stp: done = True; break
                    k += 1
                xi = min(k+1, n-1); r_[ex] = float((o[xi]/o[e0]*(1-FEE)**2-1)*100) if done else np.nan
            rows.append({"t": t, "d": idx[j], "chop": chop[j], "t130": t130[j], "t60": t60[j], "bx": bx[j], "d2y": (c[j]/hi500[j]-1)*100, "rs": ((c[j]/c[j-126])/(spc[j]/spc[j-126])-1)*100,
                         "ab": (c[j]/m20[j]-1)*100, "mkt": bool(spc[j] > sp200[j]), **r_})
            j += 8
D = pd.DataFrame(rows); D["tr"] = D.d.dt.year <= 2020
print("전체 후보 신호", len(D))
G = {"chop": [35, 40, 45, 50, 999], "t130": [-999, 10, 20, 30, 40], "t60": [-999, 10, 20, 30], "bx": [-999, 60, 80, 100], "d2y": [-999, -25, -10], "rs": [-999, 0, 10, 20], "ab": [999, 12, 8], "mkt": [False, True]}
def mask(cfg):
    m = (D.chop <= cfg[0]) & (D.t130 >= cfg[1]) & (D.t60 >= cfg[2]) & (D.bx >= cfg[3]) & (D.d2y >= cfg[4]) & (D.rs >= cfg[5]) & (D.ab <= cfg[6])
    return m & D.mkt if cfg[7] else m
names = ["횡보지수<=", "6개월추세>=", "60일추세>=", "박스폭>=", "2년고점대비>=", "시장대비강도>=", "20선위<=", "SPY200선위"]
for ex, lab in (("lo55", "55일 저가"), ("m50", "50선 이탈"), ("slope", "기울기<0")):
    z = D[D[ex].notna()]
    def st(m):
        v = z[m.reindex(z.index)]; a = v[v.tr][ex]; b = v[~v.tr][ex]
        return len(a), len(b), a.mean() if len(a) else np.nan, b.mean() if len(b) else np.nan, v[ex].mean(), v[ex].sum(), (v[ex] <= -10).mean()*100, (v[ex] > 0).mean()*100
    base = st(pd.Series(True, index=D.index)); print("## 청산:", lab, "기준(조건 없음): n전반/후반 %d/%d 평균전반 %.1f 후반 %.1f 전체 %.1f 합계 %d 큰손실 %.1f 승률 %.1f" % base)
    out = []
    for cfg in itertools.product(*G.values()):
        m = mask(cfg); r = st(m)
        if r[0] < 25 or r[1] < 40: continue
        out.append((min(r[2], r[3]), cfg, r))
    out.sort(key=lambda q: -q[0])
    for sc_, cfg, r in out[:10]:
        txt = " & ".join("%s%s" % (nm, v) for nm, v in zip(names, cfg) if (v not in (-999, 999, False) ))
        print("  %s | n %d/%d | 평균 전반 %.1f 후반 %.1f 전체 %.1f | 합계 %d | 큰손실 %.1f%% | 승률 %.1f%%" % (txt or "(없음)", r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7]))
