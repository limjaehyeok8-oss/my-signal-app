# 빨간 띠가 켜진 그 주 종가에서, 그때까지의 고점에서 20% 빠지기 전에 얼마나 더 올랐나 = 올랐다가 빠졌나, 켜진 자리가 고점이고 바로 빠졌나. 6개월(125거래일). 띠 정의·종목·빼는 기준은 bt_first8 그대로. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
def drop(p, h, l, g=20):                                       # 고점은 전날까지의 최고(처음은 p). (빠졌나, 고점이 p보다 몇 % 위, 며칠째 빠짐)
    top = p
    for i in range(len(h)):
        if l[i] <= top * (1 - g / 100) + p * 1e-9: return True, (top / p - 1) * 100, i + 1
        top = max(top, h[i])
    return False, (top / p - 1) * 100, 999
def one16(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        p = c[b-1]; v = dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / p - 1) * 100, gap2=(m[b-1] / o[b] - 1) * 100)
        v["x"], v["up"], v["n"] = drop(p, h[b:b+125], l[b:b+125]); v["xc"], v["upc"], v["nc"] = drop(p, c[b:b+125], c[b:b+125])
        R.append(v)
    return R
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one16(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("띠가 켜진 그 주 종가에서 잼 · 고점에서 20%% 빠지기 전까지. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("닮은 묶음", R[near]), ("모두 앞 절반", R[R.d < mid]), ("모두 뒤 절반", R[R.d >= mid]), ("닮은 앞 절반", R[near & (R.d < mid)]), ("닮은 뒤 절반", R[near & (R.d >= mid)])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        print("■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for lab, x, u, k in (("장중", "x", "up", "n"), ("종가", "xc", "upc", "nc")):
            z = q[q[x]]; U = z[u]; print("   %s: 6개월 안 20%% 빠짐 %.1f%% (%d건) | 빠진 것 중 먼저 오른 폭: 5%%도 못 오름 %.1f%% · 5~10%% %.1f%% · 10~20%% %.1f%% · 20~25%% %.1f%% · 25~50%% %.1f%% · 50%%↑ %.1f%% | 10%%↑ %.1f%% | 고점 중앙 %+.1f%% · 빠지는 데 중앙 %.1f주 · 4주 안 %.1f%% | 10%%↑ 올랐다 빠진 것: 고점 중앙 %+.1f%% %.1f주 / 10%%도 못 오른 것: %.1f주" % (lab, pc(q[x]), len(z), pc(U < 5), pc((U >= 5) & (U < 10)), pc((U >= 10) & (U < 20)), pc((U >= 20) & (U < 25)), pc((U >= 25) & (U < 50)), pc(U >= 50), pc(U >= 10), U.median(), z[k].median() / 5, pc(q[k] <= 20), U[U >= 10].median(), z[k][U >= 10].median() / 5, z[k][U < 10].median() / 5))
if __name__ == "__main__": main()
