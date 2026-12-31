# 성장률로 "앞으로 얼마나 오를지" 예상하는 방식이 맞았나. 구글 호출 없음. 상장폐지 종목 없음
# 연간 실적(야후) → 결산일 + 75일 뒤 매수 → 1년(252거래일) 뒤 수익률. 표본은 종목당 최대 3개(과거 3~4년치만 무료)
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random, time, sys, traceback
warnings.filterwarnings("ignore")
T0 = time.time(); LIMIT = 30 * 60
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
def row(df, names):
    for n in names:
        if n in df.index: return df.loc[n]
    return None
def main():
    U = univ(); random.seed(21); T = random.sample(U, min(900, len(U)))
    rows = []; used = 0
    for s in T:
        if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
        try:
            tk = yf.Ticker(s); fi = tk.financials
            if fi is None or fi.empty: continue
            rv = row(fi, ["Total Revenue", "Operating Revenue"]); ni = row(fi, ["Net Income Common Stockholders", "Net Income"]); sh = row(fi, ["Diluted Average Shares", "Basic Average Shares"])
            if rv is None: continue
            df = yf.download(s, period="max", auto_adjust=True, progress=False)
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            c = df["Close"].dropna()
            if len(c) < 600: continue
        except Exception: continue
        used += 1; rv = rv.dropna().sort_index(); a = c.values.astype(float); ix = c.index.tz_localize(None) if getattr(c.index, "tz", None) else c.index
        gprev = None
        for k in range(1, len(rv)):
            e, e0 = rv.index[k], rv.index[k - 1]
            if (e - e0).days > 380: gprev = None; continue
            r1, r0 = float(rv.iloc[k]), float(rv.iloc[k - 1])
            if r0 <= 0 or r1 <= 0: gprev = None; continue
            g = r1 / r0 - 1; acc = None if gprev is None else g - gprev; gprev = g
            i = int(ix.searchsorted(e + pd.Timedelta(days=75))) + 1
            if i + 252 >= len(a): continue
            ps = np.nan
            try:
                if sh is not None and e in sh.index and not pd.isna(sh[e]): ps = a[i] * float(sh[e]) / r1
            except Exception: pass
            ng = np.nan
            try:
                if ni is not None and e in ni.index and e0 in ni.index and float(ni[e0]) > 0 and float(ni[e]) > 0: ng = float(ni[e]) / float(ni[e0]) - 1
            except Exception: pass
            rows.append((g, np.nan if acc is None else acc, ps, ng, a[i + 252] / a[i] - 1, a[i + 126] / a[i] - 1))
    R = np.array(rows, dtype=float)
    print("처리한 종목 %d개 · 표본 %d건 · 상장폐지 없음 · 같은 해 종목끼리 겹치는 시기라 시장 전체 흐름이 섞여 있음" % (used, len(R)))
    if len(R) < 100: print("표본 부족"); return
    y = R[:, 4]; print("전체: 1년 뒤 중앙 %+.1f%% 평균 %+.1f%% 오름 %.0f%%" % (np.median(y) * 100, np.mean(y) * 100, (y > 0).mean() * 100))
    def show(lbl, mask, pred=None):
        v = y[mask]
        if len(v) < 30: print("  %-26s 표본 부족 (%d건)" % (lbl, len(v))); return
        extra = "" if pred is None else " | 예상(=성장률) 평균 %+5.1f%%, 실제가 예상 이상이었던 비율 %2.0f%%" % (np.mean(pred[mask]) * 100, (v >= pred[mask]).mean() * 100)
        print("  %-26s %4d건 | 1년 뒤 중앙 %+6.1f%% 평균 %+6.1f%% 오름 %2.0f%% -20%%↓ %2.0f%% +30%%↑ %2.0f%%%s" % (lbl, len(v), np.median(v) * 100, v.mean() * 100, (v > 0).mean() * 100, (v <= -.2).mean() * 100, (v >= .3).mean() * 100, extra))
    g = R[:, 0]
    print("\n[1] 증권사식: '예상 상승률 = 매출 성장률'로 봤을 때 (예상 vs 실제)")
    for lbl, lo, hi in (("매출 감소", -9, 0), ("0~10%", 0, .1), ("10~20%", .1, .2), ("20~30%", .2, .3), ("30~50%", .3, .5), ("50%↑", .5, 99)): show(lbl, (g >= lo) & (g < hi), g)
    print("\n[2] 성장이 빨라지는 중인가 (이번 성장률 - 작년 성장률)")
    ac = R[:, 1]; ok = ~np.isnan(ac)
    for lbl, lo, hi in (("느려짐 (-10%p↓)", -9, -.1), ("비슷 (±10%p)", -.1, .1), ("빨라짐 (+10%p↑)", .1, 99)): show(lbl, ok & (ac >= lo) & (ac < hi))
    print("\n[3] 성장 대비 비싼가 (주가매출비율 ÷ 성장률%, 성장 +5%↑ 종목만. 낮을수록 성장 대비 쌈)")
    ps = R[:, 2]; pg = np.where((g >= .05) & (ps > .05) & (ps < 200), ps / (g * 100), np.nan); ok = ~np.isnan(pg)
    if ok.sum() >= 100:
        qs = np.nanpercentile(pg, [20, 40, 60, 80])
        for lbl, lo, hi in (("가장 쌈 (하위20%)", -1, qs[0]), ("쌈", qs[0], qs[1]), ("보통", qs[1], qs[2]), ("비쌈", qs[2], qs[3]), ("가장 비쌈 (상위20%)", qs[3], 1e9)): show(lbl, ok & (pg >= lo) & (pg < hi))
    else: print("  주식 수 자료 부족으로 계산 못 함")
    print("\n[4] 이익이 늘어난 정도 (순이익 증가율, 둘 다 흑자인 경우만)")
    ng = R[:, 3]; ok = ~np.isnan(ng)
    for lbl, lo, hi in (("이익 줄어듦", -9, 0), ("0~30%", 0, .3), ("30~100%", .3, 1), ("100%↑", 1, 99)): show(lbl, ok & (ng >= lo) & (ng < hi))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try: main()
    except Exception: traceback.print_exc(file=sys.stdout)
