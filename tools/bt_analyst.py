# 애널리스트 "합의 매수"가 실제로 더 올랐나. 구글 호출 없음. 야후의 등급 변경 기록(종목당 최근 수년치)으로 매달 말 합의를 만들고 3개월·12개월 뒤 수익률 비교. 상장폐지 종목 없음
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random, time, traceback
warnings.filterwarnings("ignore")
T0 = time.time(); LIMIT = 28 * 60
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", repr(ex))
    return out
BUY = ("buy", "outperform", "overweight", "accumulate", "positive", "add", "strong", "top pick", "conviction")
SELL = ("sell", "underperform", "underweight", "reduce", "negative")
def sc(g):
    g = str(g).lower()
    if any(k in g for k in SELL): return -1
    if any(k in g for k in BUY): return 1
    return 0
def fwd(a, i, n):
    return a[i + n] / a[i] - 1 if i + n < len(a) else None
def main():
    spy = yf.download("SPY", period="max", auto_adjust=True, progress=False)
    if isinstance(spy.columns, pd.MultiIndex): spy.columns = spy.columns.get_level_values(0)
    sp = spy["Close"].dropna(); sp.index = sp.index.tz_localize(None) if getattr(sp.index, "tz", None) else sp.index
    U = univ(); random.seed(33); T = random.sample(U, min(700, len(U)))
    R = []; used = 0
    for s in T:
        if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
        try:
            ud = yf.Ticker(s).upgrades_downgrades
            if ud is None or len(ud) < 8: continue
            df = yf.download(s, period="max", auto_adjust=True, progress=False)
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            c = df["Close"].dropna()
            if len(c) < 400: continue
        except Exception: continue
        ix = c.index.tz_localize(None) if getattr(c.index, "tz", None) else c.index; c.index = ix
        ud = ud.copy(); ud.index = pd.to_datetime(ud.index).tz_localize(None) if getattr(pd.to_datetime(ud.index), "tz", None) else pd.to_datetime(ud.index)
        ud = ud.sort_index(); ud["sc"] = ud["ToGrade"].map(sc)
        if ud.index[0] > ix[-1]: continue
        used += 1; a = c.values.astype(float)
        # 매달 마지막 거래일
        me = pd.Series(ix, index=ix).groupby([ix.year, ix.month]).last().values
        for d in me:
            d = pd.Timestamp(d)
            if d < ud.index[0] + pd.Timedelta(days=200): continue
            def cons(dt):
                w = ud[(ud.index <= dt) & (ud.index > dt - pd.Timedelta(days=180))]
                if w.empty: return None
                last = w.groupby("Firm")["sc"].last()
                return (len(last), (last == 1).mean(), (last == -1).mean())
            now = cons(d); bef = cons(d - pd.Timedelta(days=90))
            if now is None or now[0] < 3: continue
            i = ix.get_loc(d)
            r3, r12 = fwd(a, i, 63), fwd(a, i, 252)
            j = sp.index.searchsorted(d); sp3 = sp.values[j + 63] / sp.values[j] - 1 if j + 63 < len(sp) else None; sp12 = sp.values[j + 252] / sp.values[j] - 1 if j + 252 < len(sp) else None
            R.append((s, d, now[0], now[1], now[2], (now[1] - bef[1]) if bef and bef[0] >= 3 else None, r3, r12, sp3, sp12))
    X = pd.DataFrame(R, columns=["s", "d", "n", "buy", "sell", "dbuy", "r3", "r12", "m3", "m12"])
    print("종목 %d개, 표본 %d개 (종목-월)" % (used, len(X)))
    if X.empty: return
    print("기간 %s ~ %s" % (X.d.min().date(), X.d.max().date()))
    def rep(name, m, col, mk):
        Y = X[m & X[col].notna()]
        if len(Y) < 30: print("  %-26s 표본 부족 (%d)" % (name, len(Y))); return
        ex = (Y[col] - Y[mk]) * 100
        print("  %-26s n=%6d  중앙 %+6.1f%%  평균 %+6.1f%%  오른 비율 %4.0f%%  시장보다 더 오른 비율 %4.0f%%  시장 대비 중앙 %+5.1f%%" % (name, len(Y), Y[col].median() * 100, Y[col].mean() * 100, (Y[col] > 0).mean() * 100, (ex > 0).mean() * 100, ex.median()))
    for col, mk, nm in (("r3", "m3", "3개월 뒤"), ("r12", "m12", "12개월 뒤")):
        print("\n[%s]" % nm)
        rep("전체(기준선)", X.buy.notna(), col, mk)
        rep("매수 비율 0~40%", X.buy < 0.4, col, mk)
        rep("매수 비율 40~70%", (X.buy >= 0.4) & (X.buy < 0.7), col, mk)
        rep("매수 비율 70%↑", X.buy >= 0.7, col, mk)
        rep("매수 비율 90%↑", X.buy >= 0.9, col, mk)
        rep("매도 의견 있음(20%↑)", X.sell >= 0.2, col, mk)
        rep("3개월 새 매수 비율 +20%p↑", X.dbuy >= 0.2, col, mk)
        rep("3개월 새 매수 비율 -20%p↓", X.dbuy <= -0.2, col, mk)
        rep("매수 70%↑ + 방금 올라감", (X.buy >= 0.7) & (X.dbuy >= 0.2), col, mk)
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
