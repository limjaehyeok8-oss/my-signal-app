# 미니 차트 매매 표시 규칙 개선 실험 (신호 다음 날 시가 체결, 수수료·세금 제외). 수익뿐 아니라 최대낙폭·시장 노출도 같이 비교
import yfinance as yf, numpy as np, warnings
warnings.filterwarnings("ignore")
T = "AAPL MSFT NVDA GOOGL AMZN META TSLA AVGO NFLX COST AMD PLTR JPM V MA LLY UNH XOM CVX HD MCD NKE SBUX ABNB CMG TGT PG KO PEP WMT DIS BA CAT GE NEE UBER SHOP CRM ADBE ORCL INTC QCOM".split()
def sma(c, n):
    o = np.full(len(c), np.nan)
    for i in range(n-1, len(c)): o[i] = c[i-n+1:i+1].mean()
    return o
def sim(o, h, l, c, v):
    n = len(c); m20 = sma(c, 20); m50 = sma(c, 50); m200 = sma(c, 200)
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1]))); atr = np.full(n, np.nan)
    for i in range(14, n): atr[i] = tr[i-14:i].mean()
    pos = None; hi = 0; eq = np.ones(n); cash = 1.0; sh = 0; trades = []; inm = 0
    for i in range(200, n - 1):
        h10 = h[i-9:i+1].max(); l3 = l[i-2:i+1].min(); h20 = h[i-20:i].max()
        pull = c[i] / h10 - 1; green = c[i] > o[i] and c[i] > c[i-1]
        buy = (green and -0.15 <= pull <= -0.04 and c[i] >= m20[i] and l3 <= m20[i] * 1.02) or (c[i] > h20 and c[i] > c[i-1])
        sell = c[i] < m20[i] * 0.97 and c[i-1] >= m20[i-1] * 0.97          # 현재(D)
        if v in ("C", "E", "F", "G", "H"): buy = buy and m20[i] > m20[i-5] and c[i] > m50[i] and m50[i] > m50[i-10]
        if v == "E": sell = c[i] < m50[i] * 0.97                          # 50일선 -3% 이탈
        if v == "F": sell = c[i] < hi - 3 * atr[i]                        # 고점 대비 ATR×3 추적손절
        if v == "G": sell = c[i] < max(m20[i] * 0.97, hi - 4 * atr[i]) if False else (c[i] < m50[i] * 0.97 or c[i] < hi - 4 * atr[i])
        if v == "H": buy = buy and c[i] > m200[i]; sell = c[i] < m50[i] * 0.97 or c[i] < hi - 4 * atr[i]   # 200일선 위에서만 + G식 매도
        if pos is not None: hi = max(hi, c[i])
        if pos is None and buy and not np.isnan(atr[i]): pos = o[i+1]; hi = c[i]; sh = cash / pos; cash = 0
        elif pos is not None and sell: trades.append(o[i+1] / pos - 1); cash = sh * o[i+1]; sh = 0; pos = None
        eq[i+1] = cash + sh * c[i+1]; inm += pos is not None
    if pos is not None: trades.append(c[-1] / pos - 1)
    e = eq[200:]; mdd = (e / np.maximum.accumulate(e) - 1).min()
    return trades, e[-1] - 1, mdd, inm / (n - 201)
V = {"D": "지금 규칙(20일선 -3% 매도)", "C": "(참고) D와 동일 매수필터", "E": "매도: 50일선 -3% 이탈", "F": "매도: 고점 대비 ATR×3 추적", "G": "매도: 50일선-3% 또는 ATR×4", "H": "G + 200일선 위에서만 매수"}
V.pop("C"); res = {v: [] for v in V}; bh = []
for t in T:
    try:
        d = yf.download(t, period="6y", auto_adjust=True, progress=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
        d = d.dropna(); o, h, l, c = [d[k].values for k in ("Open", "High", "Low", "Close")]
        if len(c) < 600: continue
        e = c[200:]; bh.append((c[-1] / c[200] - 1, (e / np.maximum.accumulate(e) - 1).min()))
        for v in V: res[v].append(sim(o, h, l, c, v))
    except Exception as ex: pass
b = np.array(bh); print("종목", len(b), "· 그냥 보유: 누적 평균", f"{b[:,0].mean()*100:+.0f}% 중앙 {np.median(b[:,0])*100:+.0f}% · 최대낙폭 평균 {b[:,1].mean()*100:.0f}%")
for v, nm in V.items():
    r = res[v]; a = np.array([x for t in r for x in t[0]]); tot = np.array([t[1] for t in r]); md = np.array([t[2] for t in r]); ex = np.array([t[3] for t in r])
    print(f"{nm:28s} 매매 {len(a)/len(r):4.1f}번/종목 승률 {np.mean(a>0)*100:3.0f}% 매매평균 {a.mean()*100:+5.1f}% | 누적 평균 {tot.mean()*100:+4.0f}% 중앙 {np.median(tot)*100:+4.0f}% 손해종목 {np.mean(tot<0)*100:2.0f}% | 최대낙폭 {md.mean()*100:4.0f}% | 시장노출 {ex.mean()*100:3.0f}%")
