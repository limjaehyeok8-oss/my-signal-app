# 미니 차트 매수(▲)·매도(▼) 표시 규칙을 실제로 따라 매매했을 때의 성적 (수수료·세금 제외, 신호 다음 날 시가 체결)
import yfinance as yf, numpy as np, warnings
warnings.filterwarnings("ignore")
T = "AAPL MSFT NVDA GOOGL AMZN META TSLA AVGO NFLX COST AMD PLTR JPM V MA LLY UNH XOM CVX HD MCD NKE SBUX ABNB CMG TGT PG KO PEP WMT DIS BA CAT GE NEE UBER SHOP CRM ADBE ORCL INTC QCOM".split()
def sim(o, h, l, c, variant):
    n = len(c); ma = np.full(n, np.nan)
    for i in range(19, n): ma[i] = c[i-19:i+1].mean()
    ma50 = np.full(n, np.nan)
    for i in range(49, n): ma50[i] = c[i-49:i+1].mean()
    pos = None; trades = []; 
    for i in range(60, n - 1):
        h10 = h[i-9:i+1].max(); l3 = l[i-2:i+1].min(); h20 = h[i-20:i].max()
        pull = c[i] / h10 - 1; green = c[i] > o[i] and c[i] > c[i-1]
        buy = (green and -0.15 <= pull <= -0.04 and c[i] >= ma[i] and l3 <= ma[i] * 1.02) or (c[i] > h20 and c[i] > c[i-1])
        sell = c[i] < ma[i] and c[i-1] >= ma[i-1]
        if variant == "B":     # 20일선이 오르는 중일 때만 매수
            buy = buy and ma[i] > ma[i-5]
        if variant == "C":     # 50일선도 위·20일선 위 + 20일선 오르는 중
            buy = buy and ma[i] > ma[i-5] and c[i] > ma50[i] and ma50[i] > ma50[i-10]
        if variant in ("D", "C"):   # 매도는 20일선 -3% 아래로 내려가야 (잔진동 무시)
            sell = c[i] < ma[i] * 0.97 and c[i-1] >= ma[i-1] * 0.97
        if pos is None and buy: pos = o[i+1]; pi = i + 1
        elif pos is not None and sell: trades.append(o[i+1] / pos - 1); pos = None
    if pos is not None: trades.append(c[-1] / pos - 1)
    return trades
res = {v: [] for v in "ABCD"}; bh = []
for t in T:
    try:
        d = yf.download(t, period="5y", auto_adjust=True, progress=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
        d = d.dropna(); o, h, l, c = [d[k].values for k in ("Open", "High", "Low", "Close")]
        if len(c) < 400: continue
        bh.append(c[-1] / c[60] - 1)
        for v in "ABCD": res[v].append(sim(o, h, l, c, v))
    except Exception as e: pass
print("종목", len(bh), "· 같은 기간 그냥 보유 평균", f"{np.mean(bh)*100:+.0f}%")
names = {"A": "지금 규칙(▲▼ 그대로)", "B": "매수는 20일선 상승 중일 때만", "C": "B + 50일선 위·상승 + 매도는 20일선 -3% 이탈", "D": "매도만 20일선 -3% 이탈로 완화"}
for v in "ABCD":
    allt = [x for tl in res[v] for x in tl]; tot = [np.prod([1 + x for x in tl]) - 1 for tl in res[v]]
    a = np.array(allt)
    print(f"{names[v]:42s} 매매 {len(a):4d}번(종목당 {len(a)/len(tot):.1f}) 승률 {np.mean(a>0)*100:3.0f}% 평균 {a.mean()*100:+5.1f}% 중앙 {np.median(a)*100:+5.1f}% | 종목별 누적 평균 {np.mean(tot)*100:+4.0f}% 중앙 {np.median(tot)*100:+4.0f}% 손해난 종목 {np.mean(np.array(tot)<0)*100:.0f}%")
