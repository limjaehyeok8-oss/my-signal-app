# 로블록스(RBLX)가 '6개월·1년 추세선 모두 연 20%↑ 우상향' 조건에 걸리는지 확인. 정보 제공용
import yfinance as yf, numpy as np, pandas as pd, json, warnings
warnings.filterwarnings("ignore")
for t in ("RBLX",):
    x = yf.download(t, period="max", interval="1d", auto_adjust=True, progress=False)
    if isinstance(x.columns, pd.MultiIndex): x.columns = x.columns.get_level_values(0)
    c = x["Close"].dropna().values; d = [i.strftime("%Y-%m-%d") for i in x["Close"].dropna().index]; n = len(c)
    def lr(j, k):
        y = np.log(c[j-k+1:j+1]); xx = np.arange(k); b, a = np.polyfit(xx, y, 1); fit = a + b*xx
        return round(float(b*252*100), 1), round(float(max(1 - np.sum((y-fit)**2)/np.sum((y-y.mean())**2), 0)), 2)
    out = {"종목": t, "상장후 일수": n, "최근일": d[-1], "최근종가": round(float(c[-1]), 2)}
    rows = []
    for back in (0, 21, 63, 126, 189, 252, 378, 504):
        j = n - 1 - back
        if j < 252: continue
        s130, r130 = lr(j, 130); s250, r250 = lr(j, 250)
        rows.append({"날짜": d[j], "6M기울기": s130, "6M_R2": r130, "1Y기울기": s250, "1Y_R2": r250, "통과": bool(s130 >= 20 and s250 >= 20), "6M수익%": round(float((c[j]/c[j-126]-1)*100), 1), "1Y수익%": round(float((c[j]/c[j-252]-1)*100), 1)})
    out["rows"] = rows
    print(json.dumps(out, ensure_ascii=False))
