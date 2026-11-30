import yfinance as yf, numpy as np
for t in ["BABA","MDB"]:
    d = yf.download(t, period="3y", auto_adjust=True, progress=False); d.columns=[x[0] if isinstance(x,tuple) else x for x in d.columns]
    c=d.Close.values; h=d.High.values; n=len(c)
    ma=lambda e: c[e-199:e+1].mean()
    slope=ma(n-1)/ma(n-121)-1; yr=c[n-1]/c[n-251]-1; hi=h[n-250:].max()
    print(t, n, f"slope {slope*100:.1f}% yr {yr*100:.1f}% price {c[n-1]:.1f} hi250 {hi:.1f} ma200 {ma(n-1):.1f}", "FLAT" if (slope<.03 and yr<.15 and not(c[n-1]>=hi*.98 or c[n-1]>=ma(n-1)*1.1)) else "pass")
