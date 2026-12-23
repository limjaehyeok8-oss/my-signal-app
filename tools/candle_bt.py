# 캔들 패턴 백테스트: 패턴이 뜬 뒤(다음 봉 시가 진입) 평소와 얼마나 다른가 — 일봉·주봉 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
def pats(o, h, l, c):
    n = len(c); body = np.abs(c-o); rng = np.maximum(h-l, 1e-9); bull = c > o; bear = c < o
    pb = np.r_[False, bull[:-1]]; pr = np.r_[False, bear[:-1]]; po = np.r_[o[0], o[:-1]]; pc = np.r_[c[0], c[:-1]]; pbody = np.r_[body[0], body[:-1]]
    atr = pd.Series(np.maximum(h-l, 1e-9)).rolling(14).mean().values
    tr10 = c < np.r_[[c[0]]*10, c[:-10]]; up10 = c > np.r_[[c[0]]*10, c[:-10]]
    P = {}
    P["하락 장악형"] = bear & pb & (o >= pc) & (c <= po) & (body > pbody)
    P["상승 장악형"] = bull & pr & (o <= pc) & (c >= po) & (body > pbody)
    b2 = np.r_[[0, 0], body[:-2]]; o2 = np.r_[[o[0], o[0]], o[:-2]]; c2 = np.r_[[c[0], c[0]], c[:-2]]; bull2 = c2 > o2; bear2 = c2 < o2
    small1 = pbody < 0.3 * b2
    P["석별형(하락 반전)"] = bear & bull2 & small1 & (c < (o2 + c2) / 2) & (b2 > atr * 0.8)
    P["샛별형(상승 반전)"] = bull & bear2 & small1 & (c > (o2 + c2) / 2) & (b2 > atr * 0.8)
    low_sh = np.minimum(o, c) - l; up_sh = h - np.maximum(o, c)
    P["망치형(하락 뒤)"] = tr10 & (low_sh >= 2 * body) & (up_sh <= 0.3 * body + 1e-9) & (body > 0)
    P["유성형(상승 뒤)"] = up10 & (up_sh >= 2 * body) & (low_sh <= 0.3 * body + 1e-9) & (body > 0)
    P["도지"] = (body <= 0.1 * rng)
    bear1 = np.r_[False, bear[:-1]]; bear2_ = np.r_[[False, False], bear[:-2]]
    P["음봉 3연속(종가 하락)"] = bear & bear1 & bear2_ & (c < pc) & (pc < np.r_[c[0], pc[:-1]])
    bull1 = np.r_[False, bull[:-1]]; bull2_ = np.r_[[False, False], bull[:-2]]
    P["양봉 3연속(종가 상승)"] = bull & bull1 & bull2_ & (c > pc) & (pc > np.r_[c[0], pc[:-1]])
    P["장대음봉(ATR 2배↑)"] = bear & (body >= 2 * atr)
    P["장대양봉(ATR 2배↑)"] = bull & (body >= 2 * atr)
    return P
def run(tf, hs, thr):
    out = {}; base = {k: [] for k in hs}
    for i in range(0, len(T), 30):
        part = T[i:i+30]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
        except Exception: continue
        for t in part:
            try:
                x = df[t].dropna(subset=["Open", "High", "Low", "Close"])
                if tf == "w": x = x.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
                if len(x) < 300: continue
            except Exception: continue
            o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; n = len(c); yr = x.index.year.values
            hi52 = pd.Series(h).rolling(252 if tf == "d" else 52, min_periods=40).max().values
            fw = {}
            for k in hs:
                ret = np.full(n, np.nan); dip = np.full(n, np.nan)
                for j in range(0, n-k-1):
                    e = o[j+1]; ret[j] = c[j+k]/e-1; dip[j] = float(l[j+1:j+k+1].min()/e-1 <= -thr[k])
                fw[k] = (ret, dip)
                m = ~np.isnan(ret); base[k].append(np.c_[ret[m], dip[m], yr[m]])
            P = pats(o, h, l, c)
            for nm, mask in P.items():
                for ctx, cm in (("전체", np.ones(n, bool)), ("고점근처(-10%이내)", c >= hi52 * 0.9)):
                    idx = np.where(mask & cm)[0]; last = -999
                    for j in idx:
                        if j < 60 or j - last < hs[0]: continue
                        last = j
                        for k in hs:
                            if not np.isnan(fw[k][0][j]): out.setdefault((nm, ctx, k), []).append((fw[k][0][j], fw[k][1][j], yr[j]))
    return out, {k: np.vstack(v) for k, v in base.items()}
for tf, hs, thr, nm in (("d", (5, 20), {5: .05, 20: .10}, "일봉"), ("w", (4, 13), {4: .07, 13: .12}, "주봉")):
    out, base = run(tf, hs, thr)
    print(f"\n==================== {nm} · 종목 {len(T)}개 ====================")
    for k in hs:
        b = base[k]; print(f"[기준 {k}봉 뒤] 평균 {b[:,0].mean()*100:.2f}% 중앙 {np.median(b[:,0])*100:.2f}% 오른 {np.mean(b[:,0]>0)*100:.1f}% | 중간 -{thr[k]*100:.0f}%↓ {b[:,1].mean()*100:.1f}% | 2015년 이후만: 중앙 {np.median(b[b[:,2]>=2015,0])*100:.2f}% 중간하락 {b[b[:,2]>=2015,1].mean()*100:.1f}%")
    rows = []
    for (p, ctx, k), v in out.items():
        a = np.array(v)
        if len(a) < 100: continue
        b = base[k]; new = a[a[:, 2] >= 2015]; bn = b[b[:, 2] >= 2015]
        rows.append((p, ctx, k, len(a), np.median(a[:, 0]) - np.median(b[:, 0]), a[:, 1].mean() - b[:, 1].mean(), (np.mean(a[:, 0] > 0) - np.mean(b[:, 0] > 0)),
                     (np.median(new[:, 0]) - np.median(bn[:, 0])) if len(new) > 30 else np.nan, (new[:, 1].mean() - bn[:, 1].mean()) if len(new) > 30 else np.nan))
    print(f"{'패턴':22s}{'조건':16s}{'봉':>3s}{'n':>7s} | 중앙수익 차이 | 오른비율 차이 | 중간하락 차이 | (2015년 이후: 중앙 차이 / 하락 차이)")
    for r in sorted(rows, key=lambda r: (r[2], -abs(r[5]))):
        print(f"{r[0]:22s}{r[1]:16s}{r[2]:3d}{r[3]:7d} | {r[4]*100:+6.2f}%p | {r[6]*100:+6.1f}%p | {r[5]*100:+6.1f}%p | {r[7]*100:+6.2f}%p / {r[8]*100:+6.1f}%p")
