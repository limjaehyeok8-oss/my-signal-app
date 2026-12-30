# 빨간 띠 뒤 오름→조정→오름→조정이 몇 번 반복되나. 조정 = 고점에서 20% 빠짐, 끝 = 주봉 종가가 40주선 아래로 내려간 주(기간 제한 없음). 회차마다 오른 폭·빠진 폭·걸린 주. 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
def legs(p, h, l, g=20):                                       # [{top 고점, i 고점 날, low 조정 저점, new 고점을 다시 넘었나, n 조정 시작~넘기까지 며칠}], 끝날 때까지 조정이 없던 마지막 고점
    L = []; top = p; it = -1; cur = None
    for i in range(len(h)):
        if cur is None:
            if l[i] <= top * (1 - g / 100): cur = dict(top=top, i=it, low=l[i], s=i, new=False, n=None); L.append(cur)
            elif h[i] > top: top = h[i]; it = i
        else:
            if h[i] > cur["top"]: cur["new"] = True; cur["n"] = i - it; top = h[i]; it = i; cur = None       # 같은 날 저가는 조정 저점에 안 넣음(순서를 모름)
            else: cur["low"] = min(cur["low"], l[i])
    return L, top
def one22(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = min(b + 125, N - 2)
        if b + 2 > N: continue
        p = c[b-1]; v = dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / p - 1) * 100, gap2=(m[b-1] / o[b] - 1) * 100)
        wk = [i for i in range(no_w(w, b), n) if G[i] < 0]
        if not wk: continue                                    # 아직 안 끝난 상승은 뺌
        Z = w["e"][wk[0]] + 1
        if bad[Z] - bad[max(0, b - 200)] > 0: continue
        L, top = legs(p, h[b:Z], l[b:Z]); v["L"] = [dict(z, top=z["top"] / p, low=z["low"] / z["top"]) for z in L]; v["last"] = top / p; v["wk"] = (Z - b) / 5
        R.append(v)
    return R
def no_w(w, b): return next((i for i, e in enumerate(w["e"]) if e >= b), len(w["e"]))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: float(np.mean(v)) * 100 if len(v) else float("nan"); md = lambda v: float(np.median(v)) if len(v) else float("nan")
    for t, x in fetch(names()):
        n += 1
        try: R += one22(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("띠가 켜진 주 종가부터 주봉이 40주선 아래로 끝날 때까지. 조정 = 고점에서 -20%%. 종목 %d개 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("1번째 띠", R[R.k == 1]), ("모든 띠", R), ("닮은 묶음", R[near]), ("1번째 앞 절반", R[(R.k == 1) & (R.d < mid)]), ("1번째 뒤 절반", R[(R.k == 1) & (R.d >= mid)])):
        if len(q) < 20: print("■ %s %d건 표본 부족" % (nm, len(q))); continue
        Ls = list(q.L); rec = np.array([sum(z["new"] for z in L) for L in Ls]); print("■ %s %d건 종목 %d | 끝날 때까지 중앙 %.0f주 | 조정 뒤 고점을 다시 넘은 횟수: 0번 %.1f%% 1번 %.1f%% 2번 %.1f%% 3번 %.1f%% 4번↑ %.1f%%" % (nm, len(q), q.t.nunique(), q.wk.median(), *[pc(rec == i) for i in range(4)], pc(rec >= 4)))
        for i in range(6):
            Z = [(L[i], L[i-1]["top"] if i else 1., last, L[i+1]["top"] if len(L) > i + 1 else None) for L, last in zip(Ls, q["last"]) if len(L) > i]
            if len(Z) < 30: break
            up = [z["top"] / a - 1 for z, a, _, _ in Z]; Y = [z for z, *_ in Z if z["new"]]; N_ = [z for z, *_ in Z if not z["new"]]
            print("   %d번째: 겪음 %d건 | 오름(앞 고점보다, 1번째는 띠 가격보다) 중앙 %+.0f%% (25%%째 %+.0f 75%%째 %+.0f) · 고점은 띠 가격의 %.2f배 | 그 뒤 고점 다시 넘음 %.1f%% | 넘은 것의 조정 깊이 중앙 %.0f%% (얕은 25%% %.0f 깊은 25%% %.0f) · -30%% 넘게 빠지고도 넘음 %.1f%% · 고점에서 다시 넘기까지 중앙 %.1f주 | 못 넘은 것 깊이 중앙 %.0f%%" % (i + 1, len(Z), md(up) * 100, np.quantile(up, .25) * 100, np.quantile(up, .75) * 100, md([z["top"] for z, *_ in Z]), pc([z["new"] for z, *_ in Z]), (md([z["low"] for z in Y]) - 1) * 100, (np.quantile([z["low"] for z in Y], .75) - 1) * 100 if Y else 0, (np.quantile([z["low"] for z in Y], .25) - 1) * 100 if Y else 0, pc([z["low"] <= .7 for z in Y]), md([z["n"] for z in Y]) / 5, (md([z["low"] for z in N_]) - 1) * 100))
        for g in (.8, .7, .6, .5): a = [z for L in Ls for z in L if z["low"] <= g]; print("   조정이 -%d%%까지 간 것 %d번 중 고점 다시 넘음 %.1f%%" % (round((1 - g) * 100), len(a), pc([z["new"] for z in a])))
if __name__ == "__main__": main()
