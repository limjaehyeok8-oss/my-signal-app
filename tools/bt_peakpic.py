# 그림용: MU·SNDK 주봉과 과열이 꺾인 자리(주봉 RSI(14)가 봉우리에서 10 내려온 다음 주 시가). 구글 호출 없음. 앱 변경 없음
from bt_rsi3big import *
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf
    for t in ("MU", "SNDK"):
        x = yf.download(t, start="2015-01-01", auto_adjust=False, progress=False); x.columns = [c[0] if isinstance(c, tuple) else c for c in x.columns]; x = x.dropna(subset=COLS); w = weekly(x[(x[COLS[:5]] > 0).all(axis=1)][COLS]); n = len(w["c"]); r = rs(w["c"], 14); m = pd.Series(w["c"]).rolling(40).mean().values; k = max(0, n - 75)
        print("JSON " + json.dumps(dict(t=t, d=[str(z)[:10] for z in w["d"][k:]], o=[round(float(v), 2) for v in w["o"][k:]], h=[round(float(v), 2) for v in w["h"][k:]], l=[round(float(v), 2) for v in w["l"][k:]], c=[round(float(v), 2) for v in w["c"][k:]], r=[None if np.isnan(v) else round(float(v), 1) for v in r[k:]], g=[None if np.isnan(v) else round(float(v), 3) for v in (w["c"] / m - 1)[k:]], hump=[[z["a"] - k, z["p"] - k, z["e"] - k, z["k"]] for z in humps(r, w["h"]) if z["p"] >= k])))
if __name__ == "__main__": main()
