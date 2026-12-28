# 🔥 초고점이 1번째 / 2번째 이상 / 급등 2번째 이상일 때, 40주선 위치별 성적. 앱 판정 코드 그대로(bt_fire.js). 구글 호출 없음. 정보 제공용
import bt_hot as B
from bt_hot import *
BK = (("40주선 +60% 미만", -9, .6), ("+60~150%", .6, 1.5), ("+150% 이상", 1.5, 99), ("전체", -9, 99))
def fires(W):
    out = {}; ts = list(W)
    for i in range(0, len(ts), 40):
        inp = "\n".join(json.dumps(dict(t=t, ts=W[t]["ts"], **{k: W[t][k].tolist() for k in "ohlc"})) for t in ts[i:i+40]) + "\n"
        r = subprocess.run(["node", os.path.join(HERE, "bt_fire.js")], input=inp, capture_output=True, text=True, encoding="utf8")
        if r.returncode: raise RuntimeError(r.stderr[:500])
        for s in r.stdout.splitlines(): q = json.loads(s); out[q["t"]] = (np.array([np.nan if v is None else v for v in q["n"]], float), np.array(q["s"], float))
    return out
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("🔥 초고점 횟수(52주 안 누적)·급등(8주 +25%)별 성적. 초고점이 떠 있는 주마다 한 건 (연속해서 뜨면 각각 셈). 다음 주 시가 매수 가정, 13주 (배당 포함)")
    print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음). 같은 종목·같은 시기 신호가 겹쳐서 건수만큼 독립은 아님")
    D = load(); S = {}
    for k in ("미국 대형주", "미국 아무 종목(추첨)"): S.update(D["G"][k][1])
    W = {t: weekly(x) for t, x in S.items()}; F = fires(W); R = []
    for t, w in W.items():
        c = w["ac"]; n = len(c)
        if n < 100: continue
        g = w["c"] / pd.Series(w["c"]).rolling(40).mean().values - 1; hn, hs = F[t]
        for i in range(41, n - 13):
            if np.isnan(g[i]): continue
            e = w["ao"][i + 1]; R.append(dict(t=t, d=w["d"][i], g=g[i], n=hn[i], s=hs[i], f13=(c[i + 13] / e - 1) * 100, mn=(w["al"][i + 1:i + 14].min() / e - 1) * 100, mx=(w["ah"][i + 1:i + 14].max() / e - 1) * 100))
    D = pd.DataFrame(R); hot = D[D.n.notna()]; print("종목 %d개 · 초고점이 뜬 주 %d건" % (D.t.nunique(), len(hot)))
    G = (("🔥 1번째", lambda q: q[q.n == 1]), ("🔥🔥 2번째 이상(완만)", lambda q: q[(q.n >= 2) & (q.s == 0)]), ("🔥🔥 2번째 이상 + 급등", lambda q: q[(q.n >= 2) & (q.s == 1)]), ("(비교) 같은 위치 아무 주", lambda q: q))
    def line(nm, q):
        if len(q) < 5: print("     %-24s %6d건 표본 부족" % (nm, len(q))); return
        print("     %-24s %6d건 종목%3d | 13주 뒤 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% | 13주 안 -20%%↓ %3.0f%% -30%%↓ %3.0f%% | +20%%↑ %3.0f%% +50%%↑ %3.0f%%" % (nm, len(q), q.t.nunique(), q.f13.mean(), q.f13.median(), (q.f13 > 0).mean() * 100, (q.mn <= -20).mean() * 100, (q.mn <= -30).mean() * 100, (q.mx >= 20).mean() * 100, (q.mx >= 50).mean() * 100))
    mid = hot.d.sort_values().iloc[len(hot) // 2]
    for lab, f in (("전체 기간", lambda q: q), ("앞 절반(~%s)" % str(mid)[:7], lambda q: q[q.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], lambda q: q[q.d >= mid])):
        print("\n[%s]" % lab); Q = f(D)
        for nm, lo, hi in BK:
            q = Q[(Q.g >= lo) & (Q.g < hi)]; print("  ■ %s" % nm)
            for gn, gf in G[:3]: line(gn, gf(q[q.n.notna()]))
            line(G[3][0], q)
if __name__ == "__main__": main()
