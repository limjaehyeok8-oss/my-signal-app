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
def run(start):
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
                if len(pos) >= 5: break
                px = O[s].iloc[i]
                if np.isnan(px): continue
                amt = min(cash, tot/5)
                if amt <= 0: continue
                pos[s] = (amt*(1-FEE)/px, px, d); cash -= amt
            pend = None
        eq.append(cash + sum(q*(C[s].iloc[i] if not np.isnan(C[s].iloc[i]) else px0) for s, (q, px0, _) in pos.items()))
        rk = ok.iloc[i]; cand = mom.iloc[i][rk[rk].index].sort_values(ascending=False); rank = {s: n+1 for n, s in enumerate(cand.index)}
        sells = [s for s in pos if (s not in rank) or rank[s] > 15]
        free = 5 - len(pos) + len(sells)
        buys = [s for s in cand.index if s not in pos][:max(0, free)]
        pend = (sells, buys)
    for s, (q, px0, d0) in pos.items(): trades.append((s, d0, idx[-1], C[s].iloc[-1]/px0*(1-FEE)-1, (idx[-1]-d0).days))
    return pd.Series(eq, index=idx), pd.DataFrame(trades, columns=["s","d0","d1","r","days"])
def stat(e):
    yrs = (e.index[-1]-e.index[0]).days/365.25; cagr = (e.iloc[-1]/e.iloc[0])**(1/yrs)-1; mdd = (e/e.cummax()-1).min(); return cagr*100, mdd*100
for st in ("2012-01-01", "2018-01-01", "2023-01-01"):
    e, tr = run(st); sp = C["SPY"][C.index >= st]; sp = sp/sp.iloc[0]
    c1, m1 = stat(e); c2, m2 = stat(sp)
    w = tr[tr.r > 0]; l = tr[tr.r <= 0]
    print("== %s ~ 오늘 | 봇 연 %.1f%% 최대낙폭 %.0f%% | SPY 연 %.1f%% 최대낙폭 %.0f%%" % (st, c1, m1, c2, m2))
    print("   거래 %d건 승률 %.1f%% 평균 %+.1f%% 중앙 %+.1f%% | 이긴 평균 %+.1f%% 진 평균 %+.1f%% | 평균 보유 %d일 | 손익비 %.2f" % (len(tr), (tr.r>0).mean()*100, tr.r.mean()*100, tr.r.median()*100, w.r.mean()*100, l.r.mean()*100, tr.days.mean(), abs(w.r.mean()/l.r.mean())))
    if st == "2012-01-01":
        y = e.resample("YE").last().pct_change().dropna()*100; ys = sp.resample("YE").last().pct_change().dropna()*100
        print("   연도별(봇/SPY):", " ".join("%d %+.0f/%+.0f" % (a.year, v, ys.loc[a]) for a, v in y.items()))
        print("   상위 종목 기여:", tr.groupby("s").r.sum().sort_values(ascending=False).head(8).round(2).to_dict())
        print("   전체 대비 상위 5거래 제외 평균: %+.1f%%" % (tr.r.sort_values().iloc[:-5].mean()*100))
