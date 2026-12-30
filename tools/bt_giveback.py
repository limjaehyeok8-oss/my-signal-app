# 빨간 띠 다음 주에 산 뒤 +20·30·50·100%를 찍은 것이, 그 뒤 도로 산 값 밑으로 떨어질 확률. 6개월 기준. 미국 상장 보통주 전체, 구글 호출 없음. 앱 변경 없음
from bt_wide import *
from bt_bandno import number
UP = (20, 30, 50, 100)
def one13(t, x):
    w = weekly(x); n = len(w["c"]); R = []
    if n < 100: return R
    r = rs(w["ac"], 14); G = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; O, Hi, L, C = [x[k].values for k in ("Open", "High", "Low", "Close")]; f = x["Adj Close"].values / C; o, h, l, c = O * f, Hi * f, L * f, C * f; N = len(c); m = pd.Series(c).rolling(20).mean().values; dv = (x.Close * x.Volume).rolling(60, min_periods=20).median().values; no = {i: k for a, b, k in number(G) for i in range(a, b + 1)}
    j = np.r_[1, c[1:] / c[:-1]]; j2 = np.r_[1, o[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1/6) | (j2 > 6) | (j2 < 1/6) | (Hi > 6 * np.maximum(O, C)) | (L * 6 < np.minimum(O, C)))]
    for z in humps(r, w["ah"]):
        q = [i for i in range(z["a"], z["e"] + 1) if r[i] >= 73 and G[i] >= 1.5]
        if not q: continue
        q = q[0]; b = w["e"][q] + 1; E = b + 125
        if E + 2 > N or bad[E+1] - bad[max(0, b - 200)] > 0: continue
        R.append(dict(t=t, d=w["d"][q], k=no[q], dv=dv[b-1], gap=(m[b-1] / o[b] - 1) * 100, **path(o[b], h[b:E+1], l[b:E+1], c[b:E+1])))
    return R
def path(p, h, l, c):                                          # 찍은 날 뒤(다음 날부터)만 봄
    v = {}
    for g in UP:
        i = next((i for i in range(len(h)) if h[i] >= p * (1 + g / 100)), None); v["h%d" % g] = i is not None
        if i is None: continue
        a = l[i+1:]; T = np.maximum.accumulate(h)[i:-1] if i + 1 < len(h) else np.array([]); v.update({"b%d" % g: bool((a < p).any()), "m%d" % g: bool((a < p * .8).any()), "f%d" % g: bool((a <= T * .5).any()), "e%d" % g: c[-1] < p, "w%d" % g: i / 5, "top%d" % g: h.max() / p * 100, "end%d" % g: c[-1] / p * 100, "pre%d" % g: bool((l[:i] < p * .8).any())})
    return v
def main():
    sys.stdout.reconfigure(encoding="utf-8"); R = []; n = 0; pc = lambda v: v.astype(float).mean() * 100
    for t, x in fetch(names()):
        n += 1
        try: R += one13(t, x)
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80]))
    R = pd.DataFrame(R); mid = R.d.median(); near = (R.k == 1) & (R.gap > -25); print("6개월 기준. 종목 %d개 · 산 값 = 100원 · ⚠ 상장폐지 종목 없음" % n)
    for nm, q in (("모두", R), ("앞 절반", R[R.d < mid]), ("뒤 절반", R[R.d >= mid]), ("거래대금 100만 달러↑", R[R.dv >= DV]), ("1번째 + 20일선 25% 안쪽 (넷스코프와 닮음)", R[near]), ("20일선 25% 안쪽", R[R.gap > -25]), ("20일선 40% 넘게", R[R.gap <= -40])):
        if len(q) < 20: continue
        print("\n■ %s %d건 종목 %d" % (nm, len(q), q.t.nunique()))
        for g in UP:
            u = q[q["h%d" % g]]
            if len(u) < 15: continue
            s = lambda k: u["%s%d" % (k, g)]; print("   +%d%% 찍음 %.0f%% (중앙 %.1f주, 그 전에 -20%% 겪음 %.0f%%) → 그 뒤 산 값 밑으로 %.0f%% · 산 값 -20%% 밑으로 %.0f%% · 최고가에서 반토막 %.0f%% · 6개월 끝에 산 값 밑 %.0f%% (전체 100번 중 올랐다가 산 값 밑으로 간 것 %.0f번) | 최고 중앙 %.0f원 · 6개월 끝 중앙 %.0f원" % (g, pc(q["h%d" % g]), s("w").median(), pc(s("pre")), pc(s("b")), pc(s("m")), pc(s("f")), pc(s("e")), len(u) / len(q) * pc(s("b")), s("top").median(), s("end").median()))
if __name__ == "__main__": main()
