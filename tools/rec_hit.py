# 추천 종목(매수 신호) 성공률: 신호 뜬 날 다음 날 시가에 사서 5·20거래일 뒤 종가까지. 같은 기간 아무 날이나 샀을 때·SPY와 비교.
import yfinance as yf, numpy as np, warnings
warnings.filterwarnings("ignore")
T = "AAPL MSFT NVDA GOOGL AMZN META TSLA AVGO NFLX COST AMD PLTR JPM V MA LLY UNH XOM CVX HD MCD NKE SBUX ABNB CMG TGT PG KO PEP WMT DIS BA CAT GE NEE UBER SHOP CRM ORCL ADBE QCOM TXN INTC MU".split()
def sma(c, n):
    o = np.full(len(c), np.nan)
    for i in range(n-1, len(c)): o[i] = c[i-n+1:i+1].mean()
    return o
def get(t):
    d = yf.download(t, period="6y", auto_adjust=True, progress=False); d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]
    d = d.dropna(); return d
spy = get("SPY"); sc = spy["Close"]; sidx = {k: i for i, k in enumerate(spy.index)}
H = (5, 20); ev = {h: [] for h in H}; base = {h: [] for h in H}; mk = {h: [] for h in H}; n_ev = 0; n_stk = 0
for t in T:
    try:
        d = get(t); o, h_, l, c = [d[k].values for k in ("Open", "High", "Low", "Close")]
        if len(c) < 600: continue
        n = len(c); n_stk += 1; m20, m50, m200 = sma(c, 20), sma(c, 50), sma(c, 200); last = -99
        for i in range(200, n - 21):
            for h in H:
                r = c[i+h] / o[i+1] - 1; base[h].append(r)
            h10 = h_[i-9:i+1].max(); l3 = l[i-2:i+1].min(); h20 = h_[i-20:i].max(); pull = c[i] / h10 - 1
            green = c[i] > o[i] and c[i] > c[i-1]
            buy = ((green and -0.15 <= pull <= -0.04 and c[i] >= m20[i] and l3 <= m20[i] * 1.02) or (c[i] > h20 and c[i] > c[i-1])) and m20[i] > m20[i-5] and c[i] > m50[i] and m50[i] > m50[i-10] and c[i] > m200[i]
            if buy and i - last >= 10:                                  # 같은 종목 연속 신호는 10일 간격으로 한 번만
                last = i; n_ev += 1; dt = d.index[i]
                for h in H:
                    r = c[i+h] / o[i+1] - 1; ev[h].append(r)
                    if dt in sidx and sidx[dt] + h + 1 < len(sc): mk[h].append(r - (sc.values[sidx[dt]+h] / spy["Open"].values[sidx[dt]+1] - 1))
    except Exception as ex: pass
print(f"종목 {n_stk}개 · 매수 신호 {n_ev}번 (같은 종목 10일 안 중복 제외) · 약 5년")
for h in H:
    a = np.array(ev[h]); b = np.array(base[h]); m = np.array(mk[h])
    print(f"{h}거래일 뒤 | 신호: 오른 비율 {np.mean(a>0)*100:.0f}% 평균 {a.mean()*100:+.1f}% 중앙 {np.median(a)*100:+.1f}% 손실 -5%이하 {np.mean(a<=-0.05)*100:.0f}% | 아무 날이나 산 경우: 오른 비율 {np.mean(b>0)*100:.0f}% 평균 {b.mean()*100:+.1f}% | SPY보다 나은 비율 {np.mean(m>0)*100:.0f}%")
