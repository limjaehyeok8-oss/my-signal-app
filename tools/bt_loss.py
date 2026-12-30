# 적자지만 크는 종목 vs 진짜 부실한 종목. 야후 연간 실적, 결산 75일 뒤부터 쓸 수 있다고 보고 그 다음 날 종가에 매수. 구글 호출 없음
from bt_c_lib import *
from concurrent.futures import ThreadPoolExecutor
import time
K = ["A 적자·성장20%↑·현금 +", "B 적자·성장20%↑·현금 -", "C 적자·성장20% 미만", "D 본업 흑자"]
def row(df, names):
    for n in names:
        if df is not None and n in df.index: return df.loc[n]
def fund(t):
    import yfinance as yf
    for z in range(3):
        try:
            k = yf.Ticker(t); f, c = k.financials, k.cashflow
            return t, row(f, ["Total Revenue", "Operating Revenue"]), row(f, ["Operating Income"]), row(c, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
        except Exception: time.sleep(2 + 3 * z)
    return t, None, None, None
def build(S):
    R, used = [], 0
    with ThreadPoolExecutor(4) as ex: F = list(ex.map(fund, S))
    for t, rv, op, cf in F:
        if rv is None or op is None: continue
        rv = rv.dropna().sort_index(); used += 1; a = S[t]["Adj Close"].values.astype(float); ix = pd.DatetimeIndex(S[t].index).tz_localize(None); m = pd.Series(a).rolling(200).mean().values
        for k in range(1, len(rv)):
            e, e0 = rv.index[k], rv.index[k-1]
            if not 350 <= (e - e0).days <= 380 or e not in op.index or pd.isna(op[e]) or rv.iloc[k-1] <= 0 or rv.iloc[k] <= 0: continue
            g = rv.iloc[k] / rv.iloc[k-1] - 1; c = cf[e] if cf is not None and e in cf.index else np.nan
            if op[e] >= 0: b = 3
            elif g < .20: b = 2
            elif pd.isna(c): continue
            else: b = 0 if c > 0 else 1
            j = int(ix.searchsorted(e + pd.Timedelta(days=75))); i = j + 1          # j = 실적을 알 수 있는 첫 거래일, i = 다음 날 종가에 매수
            if j < 200 or i >= len(a): continue
            R.append((t, b, a[j] > m[j], ix[i].year, *[a[i+H] / a[i] - 1 if i + H < len(a) else np.nan for H in (126, 252)], j))
    return pd.DataFrame(R, columns=["t", "b", "up", "y", "r126", "r252", "j"]), used
def show(D):
    for l, f in (("(1) 그냥 매수", D.up | ~D.up), ("(2) 200일선 위일 때만", D.up), ("(참고) 200일선 아래", ~D.up)):
        print("\n[%s]" % l)
        for b, nm in enumerate(K):
            for h, c in (("6개월", "r126"), ("1년", "r252")):
                v = D[f & (D.b == b)].dropna(subset=[c]); x = v[c].values * 100
                if len(x) < 100: print("  %-22s %-4s 표본 부족 (%d건 · %d종목)" % (nm, h, len(x), v.t.nunique())); continue
                w = np.sort(x)[:max(1, len(x) // 10)]
                print("  %-22s %-4s %5d건 %4d종목 | 중앙 %+6.1f%% 평균 %+6.1f%% 오름 %2.0f%% | -20%%↓ %4.1f%% | 하위 10%% 경계 %+5.0f%% · 그 안 평균 %+5.0f%%" % (nm, h, len(x), v.t.nunique(), np.median(x), x.mean(), (x > 0).mean() * 100, (x < -20).mean() * 100, np.percentile(x, 10), w.mean()))
    print("\n[연도별(산 해) 1년 뒤 중앙값 · 괄호는 건수, 20건 미만은 숫자 안 씀]")
    for y, g in D.dropna(subset=["r252"]).groupby("y"): print("  %d  " % y + " | ".join("%s %s" % (K[b][0], "%+6.1f%% (%d)" % (g[g.b == b].r252.median() * 100, (g.b == b).sum()) if (g.b == b).sum() >= 20 else "부족 (%d)" % (g.b == b).sum()) for b in range(4)))
def head1():
    sys.stdout.reconfigure(encoding="utf-8"); print("# 본업 적자 종목을 성장·현금흐름으로 나눠 6개월(126일)·1년(252일) 뒤 수익")
    print("⚠ 상장폐지 종목이 없음 → 적자 종목(A·B·C)은 망한 회사가 빠져서 실제보다 좋게 나와요 · 야후는 최근 4~5년 실적만 줌 · 공시일 대신 결산 75일 뒤로 가정 · 나중에 고친 실적이 섞였을 수 있음 · 본업이익 항목이 없는 은행 등은 빠짐")
def main():
    head1(); D = load(); P = []
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        d, u = build(D["G"][nm][1]); P.append(d); print("\n===== %s · 실적 받은 종목 %d개 · 표본 %d건 =====" % (nm, u, len(d))); show(d)
    d = pd.concat(P); print("\n===== 둘 합쳐서 · 표본 %d건 =====" % len(d)); show(d)
if __name__ == "__main__": main()
