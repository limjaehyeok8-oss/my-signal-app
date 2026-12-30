# 주봉 하락 다이버(일반·삼중) × 40주선 위치, 그리고 무엇과 겹쳤을 때 쓸모 있나. 앱 판정 코드 그대로, 앱 변경 없음. 정보 제공용
from bt_hot import *
from bt_hot_crash import rows
from concurrent.futures import ThreadPoolExecutor
GB = ((-9, 0, "40주선 아래"), (0, .3, "0~30% 위"), (.3, .6, "+30~60%"), (.6, 1, "+60~100%"), (1, 99, "+100% 이상")); NEAR = 13
def divs(W):
    out = {}; ts = list(W)
    for i in range(0, len(ts), 40):
        inp = "\n".join(json.dumps(dict(t=t, **{k: W[t][k].tolist() for k in "hlc"})) for t in ts[i:i+40]) + "\n"
        r = subprocess.run(["node", os.path.join(HERE, "bt_div.js")], input=inp, capture_output=True, text=True, encoding="utf8")
        if r.returncode: raise RuntimeError(r.stderr[:500])
        for s in r.stdout.splitlines(): q = json.loads(s); out[q["t"]] = q["d"]
    return out
def since(m):                                                   # 마지막으로 켜진 뒤 몇 주 지났나 (그 주 = 0)
    k = np.where(m, np.arange(len(m)), -10**6); return np.arange(len(m)) - np.maximum.accumulate(k)
def build(S):
    D = rows(S); W = {t: weekly(x) for t, x in S.items()}; V = divs(W); P = []
    for t, q in D.groupby("t", sort=False):
        w, v = W[t], V[t]; n = len(w["c"]); new = np.zeros(n, int); last = {}
        for i, x in enumerate(v):                               # 같은 피크 쌍은 처음 뜬 주만. 나중에 삼중이 되면 삼중으로 새로 셈
            if x and last.get(x[0], 0) < x[1]: new[i] = x[1]; last[x[0]] = x[1]
        c = pd.Series(w["c"]); m10 = c.rolling(10).mean().values; m40 = c.rolling(40).mean().values; cv = w["c"]
        with np.errstate(invalid="ignore"): b10, b40 = cv < m10, cv < m40
        f = lambda b: b & ~np.r_[True, b[:-1]]; i = q.i.values
        P.append(q.assign(dv=new[i], sd=since(new > 0)[i], s3=since(new == 3)[i], x10=f(b10)[i], x40=f(b40)[i]))
    return pd.concat(P, ignore_index=True)
def boot(ev, ba, fn):                                           # 신호 − 같은 해 비교 대상, 해 단위로 다시 뽑은 95% 범위
    b = fn(ba).groupby(ba.d.dt.year).mean(); y = ev.d.dt.year; v = (fn(ev).astype(float) - y.map(b)).dropna(); g = v.groupby(y).agg(["sum", "count"]).values; g = g[g[:, 1] > 0]
    if len(v) < 30 or len(g) < 6: return "표본 부족"
    r = np.random.default_rng(7).integers(0, len(g), (3000, len(g))); a, z = np.percentile(g[r, 0].sum(1) / g[r, 1].sum(1), [2.5, 97.5]); return "%+.1f%%p (%+.1f~%+.1f) %s" % (v.mean(), a, z, "뚜렷" if a * z > 0 else "우연일 수 있음")
def ln(nm, q, ba=None):
    q = q.dropna(subset=["mn"])
    if not len(q): print("    %-26s 0건" % nm); return
    s = "    %-26s %6d건 | 13주 안 -20%%↓ %3.0f%% -30%%↓ %3.0f%% +20%%↑ %3.0f%% | 13주 뒤 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %2.0f%%%s" % (nm, len(q), (q.mn <= -20).mean() * 100, (q.mn <= -30).mean() * 100, (q.mx >= 20).mean() * 100, q.f13.mean(), q.f13.median(), (q.f13 > 0).mean() * 100, warn(len(q)))
    if ba is not None: ba = ba.dropna(subset=["mn"]); s += " | 비교와 차이: -20%%↓ %s, 13주 뒤 %s" % (boot(q, ba, lambda z: (z.mn <= -20) * 100.0), boot(q, ba, lambda z: z.f13))
    print(s)
def show(D):
    N = D[(D.sd > NEAR)]                                        # 비교 대상: 최근 13주에 다이버가 없던 주
    print("  (1) 다이버가 처음 뜬 주 · 비교 = 같은 위치, 최근 13주에 다이버 없던 모든 주")
    for a, b, nm in (("-", "-", "위치 상관없이"),) + GB:
        f = (lambda q: q) if a == "-" else (lambda q: q[(q.g >= a) & (q.g < b)]); q, ba = f(D), f(N); print("   · " + nm); ln("다이버 없음", ba); ln("일반 하락 다이버", q[q.dv == 2], ba); ln("삼중 하락 다이버", q[q.dv == 3], ba)
    print("  (2) 다이버 뒤 13주 안에 다른 신호가 겹침 · 비교 = 다이버 없이 그 신호만 뜬 주")
    for nm, m in (("주봉 종가가 40주선 아래로", "x40"), ("주봉 종가가 10주선 아래로", "x10"), ("초고점이 처음 뜸", "st")):
        q = D[D[m]]; ba = N[N[m]]; print("   · " + nm); ln("그 신호만", ba); ln("+ 다이버(일반·삼중)", q[q.sd <= NEAR], ba); ln("+ 삼중만", q[q.s3 <= NEAR], ba)
        if m == "x10":
            for a, nn in ((.3, "+30%"), (.6, "+60%")): z = lambda k: k[k.g >= a]; ln("그 신호만, 40주선 %s 위" % nn, z(ba)); ln("+ 다이버, 40주선 %s 위" % nn, z(q[q.sd <= NEAR]), z(ba))
def report(nm, D):
    e = D[D.dv > 0]; print("\n" + "=" * 12, nm, "· 종목 %d개 · 일반 %d건 삼중 %d건" % (D.t.nunique(), (e.dv == 2).sum(), (e.dv == 3).sum()), "=" * 12); mid = e.d.sort_values().iloc[len(e) // 2]
    for lab, q in (("전체 기간", D), ("앞 절반(~%s)" % str(mid)[:7], D[D.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], D[D.d >= mid])): print("\n[%s]" % lab); show(q)
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("주봉 하락 다이버(일반·삼중)는 위험 신호인가, 무엇과 겹치면 쓸모 있나"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)")
    print("판정 = 앱 weeklyDiv 코드 그대로(주봉 고점은 높아졌는데 RSI14 고점은 3 넘게 낮아짐, 첫 고점 RSI 60↑). 매주 그 주까지의 봉만 넣어 판정, 처음 뜬 주만 셈. 수익률 = 그 주 종가 기준, 배당 포함"); print("차이의 괄호 = 95% 범위(같은 해끼리 비교), 0이 걸치면 우연일 수 있음"); A = load()["G"]
    K = ("미국 대형주", "미국 아무 종목(추첨)")
    with ThreadPoolExecutor(2) as p: Q = list(p.map(build, [A[k][1] for k in K]))
    for nm, q in (("미국 주식 전체", pd.concat(Q, ignore_index=True)), (K[0], Q[0]), (K[1], Q[1])): report(nm, q)
if __name__ == "__main__": main()
