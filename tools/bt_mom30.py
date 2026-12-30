# 한 달(21거래일)에 30% 넘게 오른 종목을 지금 사도 되나. 구글 호출 없음
from bt_c_lib import *
HZ = (20, 60, 120); BK = [("30%↑", .30, 99), ("15~30%", .15, .30), ("0~15%", 0, .15), ("0 미만", -9, 0)]
def rows(S, REG):
    R = []
    for t, s0 in S.items():
        a = s0["Adj Close"].values.astype(float); n = len(a); s = pd.Series(a); m = s.rolling(200).mean().values; h = s.rolling(250).max().values; mk = REG.reindex(s0.index, method="ffill").values.astype(float); px = s0["Close"].values; day = REG.index.get_indexer(s0.index)
        for i in range(252, n - 1):
            if day[i] % 5: continue                                  # 모든 종목을 같은 날에 재야 같은 날끼리 비교됨
            if np.isnan(m[i-20]) or np.isnan(mk[i]): continue
            base = a[i] > m[i] and m[i] > m[i-20] and mk[i] == 1; near = a[i] / h[i] - 1 >= -.10
            R.append((s0.index[i], t, a[i] / a[i-21] - 1, base and near, base and not near, px[i] >= 5, *[a[i+1+H] / a[i+1] - 1 if i + 1 + H < n else np.nan for H in HZ]))
    return pd.DataFrame(R, columns=["d", "t", "m1", "z4", "z4x", "p5", "r20", "r60", "r120"])
def line(nm, v, base):
    o = []
    for H in HZ:
        x = v.dropna(subset=["r%d" % H]); r = x["r%d" % H].values * 100
        if len(r) < 100: o.append("%d일 표본 부족 (%d건)" % (H, len(r))); continue
        e = r - x.d.map(base[H]).values * 100
        o.append("%d일 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% -20%%↓ %4.1f%% 하위10%% %+5.0f%% · 같은 날 평균보다 %+4.1f%%p %s" % (H, np.median(r), r.mean(), (r > 0).mean() * 100, (r <= -20).mean() * 100, np.percentile(r, 10), e.mean(), ci(x.d, e)))
    print("  %-24s %6d건 %3d종목 | " % (nm, len(v), v.t.nunique()) + " | ".join(o))
def ci(d, e):                                                   # 같은 해 신호는 한 덩어리로 다시 뽑아 우연인지 봄
    y = d.dt.year.values; u = np.unique(y)
    if len(u) < 6: return "(연도 부족)"
    s = np.array([e[y == k].sum() for k in u]); m = np.array([(y == k).sum() for k in u]); r = np.random.default_rng(7).integers(0, len(u), (3000, len(u))); a, b = np.percentile(s[r].sum(1) / m[r].sum(1), [2.5, 97.5]); return "(%s)" % ("뚜렷" if a * b > 0 else "우연일 수 있음")
def main():
    sys.stdout.reconfigure(encoding="utf-8"); D = load()
    print("# 최근 21거래일 수익률 묶음별. 5거래일마다 재고, 다음 날 종가에 사서 20·60·120거래일 보유 (배당 포함, 비용 안 뺌)")
    print("⚠ 상장폐지 종목이 없음 → 크게 오른 뒤 망한 종목이 빠져 있어서 실제보다 좋게 나와요. 5일마다 재서 같은 급등이 여러 번 세어져요")
    print("4/4 = 종가>200일선, 200일선이 20일 전보다 높음, 1년 고점 -10%% 안쪽(앱 기준), SPY 200일선 위. '고점서 멀 때' = 세 번째만 반대(-10%% 안쪽이 아님)" .replace("%%", "%"))
    for nm in ("미국 대형주", "미국 아무 종목(추첨)"):
        A = rows(D["G"][nm][1], D["REG"]["US"]); print("\n===== %s · %d종목 · %s ~ %s =====" % (nm, A.t.nunique(), str(A.d.min())[:10], str(A.d.max())[:10])); base = {H: A.groupby("d")["r%d" % H].mean() for H in HZ}; mid = A.d[A.m1 >= .30].median()
        for l, f in (("전체", A.d >= A.d.min()), ("앞(~%s)" % str(mid)[:7], A.d < mid), ("뒤(%s~)" % str(mid)[:7], A.d >= mid), ("전체 중 주가 5달러↑만", A.p5)):
            V = A[f]; print("\n[%s]" % l); line("아무 날", V, base)
            for b, lo, hi in BK:
                v = V[(V.m1 >= lo) & (V.m1 < hi)]; line(b, v, base); line("  └ 4/4", v[v.z4], base); line("  └ 4/4 아님", v[~v.z4], base); line("  └ 고점서 멀 때 4/4", v[v.z4x], base)
        print("\n[연도별 60일 뒤 중앙값] 30%↑ (건수) / 아무 날")
        for y, g in A.dropna(subset=["r60"]).groupby(A.d.dt.year):
            v = g[g.m1 >= .30]; print("  %d  %s / %+5.1f%%" % (y, "%+6.1f%% (%d)" % (v.r60.median() * 100, len(v)) if len(v) >= 20 else "표본 부족 (%d)" % len(v), g.r60.median() * 100))
if __name__ == "__main__": main()
