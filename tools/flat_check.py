import yfinance as yf, numpy as np
def fl(t):
    d = yf.download(t, period="1y", interval="1d", auto_adjust=True, progress=False); d.columns=[x[0] if isinstance(x,tuple) else x for x in d.columns]
    w = yf.download(t, period="5y", interval="1wk", auto_adjust=True, progress=False); w.columns=[x[0] if isinstance(x,tuple) else x for x in w.columns]
    c=d.Close.values; h=d.High.values; n=len(c); wc=w.Close.values; m=len(wc)
    mw=lambda e: wc[e-39:e+1].mean()
    slope=mw(m-1)/mw(m-27)-1; yr=wc[m-1]/wc[m-53]-1; ma200=c[n-200:].mean(); hi=h[max(0,n-250):].max(); px=c[n-1]
    flat = slope<.03 and yr<.15 and not (px>=hi*.98 or px>=ma200*1.1)
    d52 = round((1-px/hi)*100)
    print(f"{t:5s} n={n} wk={m} slope {slope*100:6.1f}% yr {yr*100:6.1f}% px {px:.1f} d52 {d52}% -> {'제외' if flat else '통과'}")
for t in ["BABA","SE","KWEB","RGTI","MDB","NVDA","AAPL","GOOGL","MU"]:
    try: fl(t)
    except Exception as e: print(t, "err", e)
