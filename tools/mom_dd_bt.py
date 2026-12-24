# 모멘텀봇 규칙 재현 백테스트 (정보 제공용): 200·50일선 위 + 6개월 수익률 양수 중 상위 5개, 50일선 이탈/15위 밖이면 매도
import yfinance as yf, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
U = ['AAPL', 'ABBV', 'ADBE', 'AMAT', 'AMD', 'AMZN', 'ANET', 'APP', 'ARM', 'ASML', 'AVGO', 'AXP', 'BA', 'BABA', 'BAC', 'BRK-B', 'CAT', 'CEG', 'COIN', 'COST', 'CRM', 'CRWD', 'CSCO', 'CVX', 'DDOG', 'DELL', 'DIA', 'DIS', 'FCX', 'GE', 'GLD', 'GOOGL', 'GS', 'HD', 'HOOD', 'IBM', 'INTC', 'ISRG', 'IWM', 'JNJ', 'JPM', 'KO', 'LLY', 'LMT', 'LRCX', 'MA', 'MCD', 'META', 'MRK', 'MRVL', 'MS', 'MSFT', 'MSTR', 'MU', 'NEE', 'NET', 'NFLX', 'NKE', 'NOW', 'NVDA', 'ORCL', 'PANW', 'PG', 'PLTR', 'QCOM', 'QQQ', 'SBUX', 'SHOP', 'SMH', 'SNOW', 'SOFI', 'SPY', 'TLT', 'TSLA', 'TSM', 'UBER', 'UNH', 'V', 'VST', 'WMT', 'XLE', 'XLF', 'XLI', 'XLK', 'XLV', 'XOM']
FEE = 0.0025
df = yf.download(U+["SPY"], period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
O, C = {}, {}
for t in set(U+["SPY"]):
    try:
        x = df[t].dropna(subset=["Open","Close"]); 
        if len(x) > 260: O[t] = x["Open"]; C[t] = x["Close"]
    except Exception: pass
C = pd.DataFrame(C).sort_index(); O = pd.DataFrame(O).reindex(C.index)
s50 = C.rolling(50).mean(); s200 = C.rolling(200).mean(); mom = C/C.shift(126)-1
ok = (C > s50) & (C > s200) & (mom > 0) & C.notna()
def run(start, N=5, mkt=False, hard=None, vt=False):
    idx = C.index[C.index >= start]; cash = 1.0; pos = {}; eq = []; trades = []; pend = None
    for k, d in enumerate(idx):
        i = C.index.get_loc(d)
        if pend:   # 어제 정한 주문 → 오늘 시가 체결
            sells, buys = pend
            for s in sells:
                if s in pos:
                    q, px0, d0 = pos.pop(s); px = O[s].iloc[i]
                    if np.isnan(px): px = C[s].iloc[i]
                    cash += q*px*(1-FEE); trades.append((s, d0, d, px/px0*(1-FEE)*(1-FEE)-1, (d-d0).days))
            tot = cash + sum(q*C[s].iloc[i-1] for s, (q, _, _) in pos.items())
            for s in buys:
                if len(pos) >= N: break
                px = O[s].iloc[i]
                if np.isnan(px): continue
                amt = min(cash, tot/N)
                if amt <= 0: continue
                pos[s] = (amt*(1-FEE)/px, px, d); cash -= amt
            pend = None
        eq.append(cash + sum(q*(C[s].iloc[i] if not np.isnan(C[s].iloc[i]) else px0) for s, (q, px0, _) in pos.items()))
        rk = ok.iloc[i]; cand = mom.iloc[i][rk[rk].index].sort_values(ascending=False); rank = {s: n+1 for n, s in enumerate(cand.index)}
        sells = [s for s in pos if (s not in rank) or rank[s] > 3*N]
        if mkt and not (C["SPY"].iloc[i] > s200["SPY"].iloc[i]): sells = list(pos)
        if hard:
            for s in pos:
                if C[s].iloc[i] < pos[s][1]*(1-hard) and s not in sells: sells.append(s)
        free = N - len(pos) + len(sells)
        buys = [s for s in cand.index if s not in pos][:max(0, free)]
        if mkt and not (C["SPY"].iloc[i] > s200["SPY"].iloc[i]): buys = []
        pend = (sells, buys)
    for s, (q, px0, d0) in pos.items(): trades.append((s, d0, idx[-1], C[s].iloc[-1]/px0*(1-FEE)-1, (idx[-1]-d0).days))
    return pd.Series(eq, index=idx), pd.DataFrame(trades, columns=["s","d0","d1","r","days"])
def stat(e):
    yrs = (e.index[-1]-e.index[0]).days/365.25; cagr = (e.iloc[-1]/e.iloc[0])**(1/yrs)-1; mdd = (e/e.cummax()-1).min(); return cagr*100, mdd*100
print("모멘텀봇 낙폭 줄이기 비교 (2012~, 수수료 반영, 같은 규칙에서 한 가지씩만 바꿈)")
V = [("기본 (5종목)", {}), ("종목 수 10개", {"N": 10}), ("종목 수 15개", {"N": 15}), ("시장(SPY) 200일선 아래면 전량 현금", {"mkt": True}), ("산 값 -15% 손절 추가", {"hard": .15}), ("10개 + 시장필터", {"N": 10, "mkt": True}), ("10개 + 시장필터 + -15%손절", {"N": 10, "mkt": True, "hard": .15})]
for nm, kw in V:
    e, tr = run("2012-01-01", **kw); c1, m1 = stat(e); w = tr[tr.r > 0]
    ei, _ = run("2012-01-01", **kw) if False else (None, None)
    yr = e.resample("YE").last().pct_change().dropna()*100
    print("%-30s 연 %5.1f%% 최대낙폭 %4.0f%% | 승률 %.0f%% 거래 %d | 최악의 해 %+.0f%% | 낙폭/수익 %.2f" % (nm, c1, m1, (tr.r>0).mean()*100, len(tr), yr.min(), abs(m1)/c1))
