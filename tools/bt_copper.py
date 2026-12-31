# 구리 가격 흐름이 주식(S&P500·나스닥·반도체)의 이후 수익률을 가늠해 주나. 구글 호출 없음
import yfinance as yf, pandas as pd, numpy as np, warnings, traceback
warnings.filterwarnings("ignore")
def get(t):
    d = yf.download(t, period="max", auto_adjust=True, progress=False)
    if isinstance(d.columns, pd.MultiIndex): d.columns = d.columns.get_level_values(0)
    c = d["Close"].dropna(); c.index = c.index.tz_localize(None) if getattr(c.index, "tz", None) else c.index; return c
def main():
    cu, au = get("HG=F"), get("GC=F"); S = {"SPY": get("SPY"), "QQQ": get("QQQ"), "SOXX": get("SOXX")}
    ix = cu.index.intersection(au.index); cu, au = cu[ix], au[ix]
    ratio = cu / au
    m = pd.Series(ix, index=ix).groupby([ix.year, ix.month]).last().values            # 매달 마지막 거래일
    print("구리 자료 %s ~ %s, 월 %d개" % (ix[0].date(), ix[-1].date(), len(m)))
    def fw(c, d, n):
        j = c.index.searchsorted(d)
        return c.values[j + n] / c.values[j] - 1 if j + n < len(c) and j < len(c) else None
    def back(c, d, n):
        j = c.index.searchsorted(d); return c.values[j] / c.values[j - n] - 1 if j - n >= 0 else None
    R = []
    for d in m:
        d = pd.Timestamp(d); r = dict(d=d, cm=back(cu, d, 63), rm=back(ratio, d, 63))
        for k, c in S.items():
            if d < c.index[0] + pd.Timedelta(days=30): r[k + "3"] = None; r[k + "6"] = None; continue
            r[k + "3"] = fw(c, d, 63); r[k + "6"] = fw(c, d, 126)
        R.append(r)
    X = pd.DataFrame(R)
    def rep(name, mask, col):
        Y = X[mask & X[col].notna()][col]
        if len(Y) < 15: print("  %-30s 표본 부족 (%d)" % (name, len(Y))); return
        print("  %-30s n=%4d  중앙 %+5.1f%%  평균 %+5.1f%%  오른 비율 %3.0f%%" % (name, len(Y), Y.median() * 100, Y.mean() * 100, (Y > 0).mean() * 100))
    for k in S:
        for h, nm in (("3", "3개월 뒤"), ("6", "6개월 뒤")):
            col = k + h; print("\n[%s %s]  (구리 3개월 전 대비 변화로 나눔)" % (k, nm))
            rep("전체(기준선)", X.cm.notna(), col)
            rep("구리 +10%↑ 오름", X.cm >= 0.10, col)
            rep("구리 0~+10%", (X.cm >= 0) & (X.cm < 0.10), col)
            rep("구리 -10~0%", (X.cm < 0) & (X.cm >= -0.10), col)
            rep("구리 -10%↓ 내림", X.cm < -0.10, col)
            rep("구리/금 비율 3개월 상승", X.rm > 0, col)
            rep("구리/금 비율 3개월 하락", X.rm < 0, col)
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
