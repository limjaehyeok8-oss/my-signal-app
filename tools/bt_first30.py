# 빨간 띠에서 산 뒤 목표 수익에 먼저 닿나, 20일선이 먼저 깨지나 (최대 6개월). 이탈은 종가로 보고 다음 날 시가에 팖. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
FE = .0025; TG = (.1, .2, .3, .5)
def race(o, h, c, m, b, p, end, g):                            # b일부터 봄. (결과 1 목표 먼저 / 0 이탈 먼저 / 2 6개월까지 둘 다 없음, 판 값, 판 날)
    for i in range(b, end):
        if h[i] >= p * (1 + g): return 1, max(o[i], p * (1 + g)) if i > b or o[i] == p else p * (1 + g), i
        if c[i] < m[i]: return 0, o[i+1], i + 1
    return 2, c[end], end
def dip(o, h, l, c, m, b, end, x):                             # 20일선 위에 있는 동안 최고가(전날까지)에서 x만큼 내려온 첫 날 그 값에 삼. 먼저 깨지면 안 삼
    T = o[b]
    for i in range(b, end):
        if l[i] <= T * (1 - x): return i, min(o[i], T * (1 - x))
        if c[i] < m[i]: return None
        T = max(T, h[i])
def one8(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        for nm, y in (("띠 켜진 다음 주", (b, o[b])), ("최고가에서 -10% (20일선 위)", dip(o, h, l, c, m, b, E, .1)), ("최고가에서 -20% (20일선 위)", dip(o, h, l, c, m, b, E, .2))):
            if y is None: continue
            s, p = y; v = dict(t=t, d=w["d"][q], dv=dv[b-1], e=nm, hi26=(h[s+(nm[0] != "띠"):E+1].max() / p - 1) * 100 if s + 1 <= E else np.nan)
            for g in TG:
                if nm[0] == "띠": k, u, i = race(o, h, c, m, s, p, E, g)
                elif c[s] < m[s]: k, u, i = 0, o[s+1], s + 1       # 산 날 바로 깨짐 (그날 고가는 사기 전일 수 있어 안 봄)
                else: k, u, i = race(o, h, c, m, s + 1, p, E, g)
                v.update({"k%g" % g: k, "r%g" % g: (u * (1 - FE) / p - 1) * 100, "w%g" % g: (i - s) / 5})
            R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one8(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); print("종목 %d개 · 최대 6개월 · 비용 0.25%% · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 하루 100만 달러 이상", R[R.dv >= DV])):
        print("\n===== %s =====" % nm)
        for e, a in q.groupby("e", sort=False):
            if len(a) < 20: continue
            print("■ %s %d건 종목 %d | 규칙 없이 6개월 안 한 번은 +30%%↑ %.0f%% · +20%%↑ %.0f%%" % (e, len(a), a.t.nunique(), pc(a.hi26 >= 30), pc(a.hi26 >= 20)))
            for g in TG:
                k, r = a["k%g" % g], a["r%g" % g]; z = r[k == 0]; print("   목표 +%d%%: 목표 먼저 %.0f%% · 20일선 이탈 먼저 %.0f%% · 둘 다 없음 %.0f%% | 목표까지 중앙 %.1f주 · 이탈로 판 것 중앙 %+.0f%% | 전체 이익 %.0f%% 중앙 %+.1f%% 평균 %+.1f%% (위아래 1%% 누른 평균 %+.1f%%) 나쁜 10%% %+.0f%%" % (g * 100, pc(k == 1), pc(k == 0), pc(k == 2), a["w%g" % g][k == 1].median(), z.median(), pc(r > 0), r.median(), r.mean(), r.clip(r.quantile(.01), r.quantile(.99)).mean(), r.quantile(.1)))
if __name__ == "__main__": main()
