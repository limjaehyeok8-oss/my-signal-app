# 🔥 주봉 초고점이 뜬 뒤 성적. 앱 판정 코드 그대로(bt_hot.js), 구글 호출 없음. 정보 제공용
from bt_c_lib import *
HW = (4, 13, 26); BK = (("전체", -9, 99), ("40주선 +30% 미만", -9, .3), ("+30~60%", .3, .6), ("+60% 이상", .6, 99)); APP = {"40주선 +30% 미만": (24, 4), "+30~60%": (62, 35), "+60% 이상": (73, 50)}
def weekly(x):
    f = (x["Adj Close"] / x.Close).values; ix = pd.DatetimeIndex(x.index).tz_localize(None); wk = np.array([(d.toordinal() - 1) // 7 for d in ix]); s = np.r_[0, np.where(np.diff(wk))[0] + 1]; e = np.r_[s[1:], len(x)] - 1
    O, H, L, C = [x[k].values.astype(float) for k in COLS[:4]]; w = dict(d=ix[e], e=e, o=O[s], h=np.maximum.reduceat(H, s), l=np.minimum.reduceat(L, s), c=C[e], ts=[int(z.timestamp()) for z in ix[s]])
    w.update(ao=(O * f)[s], ah=np.maximum.reduceat(H * f, s), al=np.minimum.reduceat(L * f, s), ac=(C * f)[e]); return w
def hots(W):
    out = {}; ts = list(W)
    for i in range(0, len(ts), 40):
        inp = "\n".join(json.dumps(dict(t=t, ts=W[t]["ts"], **{k: W[t][k].tolist() for k in "ohlc"})) for t in ts[i:i+40]) + "\n"; r = subprocess.run(["node", os.path.join(HERE, "bt_hot.js")], input=inp, capture_output=True, text=True, encoding="utf8")
        if r.returncode: raise RuntimeError(r.stderr[:500])
        for s in r.stdout.splitlines(): q = json.loads(s); out[q["t"]] = np.array([np.nan if v is None else v for v in q["g"]], float)
    return out
def table(S):                                                   # 종목·주마다 한 줄. 앞으로 값(f·mx·mn·h)은 성적 계산에만 씀
    W = {t: weekly(x) for t, x in S.items()}; G = hots(W); R = []; days = {}
    for t, w in W.items():
        n = len(w["c"]); hot = ~np.isnan(G[t]); st = hot & ~np.r_[False, hot[:-1]]
        if not st.any(): continue                               # 기준은 '초고점이 뜬 적 있는 같은 종목'의 모든 주
        c = w["ac"]; r = dict(t=[t] * n, i=np.arange(n), d=w["d"], st=st, g=G[t])
        for H in HW: k = max(n - H, 0); r["f%d" % H] = np.r_[c[H:] / c[:k] - 1, np.full(n - k, np.nan)] * 100; r["h%d" % H] = np.r_[c[H:] / w["ao"][1:k+1] - 1, np.full(n - k, np.nan)] * 100
        nx = lambda a, fn: np.array([fn(a[i+1:i+14]) if i + 13 < n else np.nan for i in range(n)]); r["mx"] = (nx(w["ah"], np.max) / c - 1) * 100; r["mn"] = (nx(w["al"], np.min) / c - 1) * 100
        q = pd.DataFrame(r); R.append(q[q.i >= 39]); days[t] = [int(v) for v in w["e"][39:]]
    if not R: return pd.DataFrame()
    F = features({t: S[t] for t in days}, days, lg=1); D = pd.concat(R, ignore_index=True); D["lg"] = np.concatenate([[z["lg"] for z in F[q.t.iloc[0]]] for q in R]); return D
def wq(v, w, q): i = np.argsort(v); k = np.cumsum(w[i]); return v[i][min(np.searchsorted(k, k[-1] * q), len(v) - 1)]
def pair(ev, D, col):                                           # 신호 값, 기준 값과 무게 (종목마다 신호 수만큼 무게)
    e = ev.dropna(subset=[col]); n = e.t.value_counts(); b = D[D.t.isin(n.index)].dropna(subset=[col]); return e, b, (b.t.map(n) / b.t.map(b.t.value_counts())).values.astype(float)
def boot(e, b, col, fn):                                        # 신호 - 같은 종목 기준, 해(연도) 단위로 다시 뽑은 95% 범위
    v = fn(e[col]).astype(float) - e.t.map(fn(b[col]).astype(float).groupby(b.t).mean()); y = e.d.dt.year; g = v.groupby(y).agg(["sum", "count"]).values
    if len(e) < 30 or len(g) < 6: return "표본 부족"
    r = np.random.default_rng(7).integers(0, len(g), (3000, len(g))); a, z = np.percentile(g[r, 0].sum(1) / g[r, 1].sum(1), [2.5, 97.5]); return "차이 %+.1f%%p (%+.1f ~ %+.1f) %s" % (v.mean(), a, z, "뚜렷" if a * z > 0 else "우연일 수 있음")
def show(ev, D, short=False):
    for nm, lo, hi in BK:
        E = ev[(ev.g >= lo) & (ev.g < hi)]; n = E.f13.notna().sum(); print("\n  ■ %s · %d건%s" % (nm, len(E), warn(n)))
        if n < 5: continue
        for H in HW:
            e, b, w = pair(E, D, "f%d" % H); v, z = e["f%d" % H].values, b["f%d" % H].values
            print("    %2d주 뒤  신호: 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% 최악 %+4.0f%% (%d건) | 기준: 평균 %+5.1f%% 중앙 %+5.1f%% 오름 %3.0f%% | %s" % (H, v.mean(), np.median(v), (v > 0).mean() * 100, v.min(), len(v), np.average(z, weights=w), wq(z, w, .5), np.average(z > 0, weights=w) * 100, boot(e, b, "f%d" % H, lambda s: s)))
        e, b, w = pair(E, D, "mn"); v, z = e.mn.values, b.mn.values; print("    13주 안 -20%%↓ 신호 %3.0f%% / 기준 %3.0f%% | %s | -10%%↓ 신호 %3.0f%% / 기준 %3.0f%%%s" % ((v <= -20).mean() * 100, np.average(z <= -20, weights=w) * 100, boot(e, b, "mn", lambda s: (s <= -20) * 100), (v <= -10).mean() * 100, np.average(z <= -10, weights=w) * 100, " | 앱에 적힌 값: -20%%↓ %d%%, -10%%↓ %d%%" % APP[nm][::-1] if nm in APP else ""))
        e, b, w = pair(E, D, "mx"); v, z = e.mx.values, b.mx.values; print("    13주 안 최고 추가 상승  신호: 중앙 %+.1f%% (하위25%% %+.1f, 상위25%% %+.1f, 상위10%% %+.1f) | 기준 중앙 %+.1f%%" % (np.median(v), *np.percentile(v, [25, 75, 90]), wq(z, w, .5)))
        print("      그만큼 더 오른 비율  " + " · ".join("+%d%%↑ %.0f%%(기준 %.0f%%)" % (k, (v >= k).mean() * 100, np.average(z >= k, weights=w) * 100) for k in (5, 10, 20, 30, 50)))
        for H in (13, 26):
            e, b, w = pair(E, D, "h%d" % H); v, z = e["h%d" % H].values, b["h%d" % H].values
            print("    신호 다음 주 시가에 팔고 %d주 현금 0%% | 계속 보유 평균 %+5.1f%% 중앙 %+5.1f%% (기준 %+.1f%%) | 판 게 이득이었던 비율 %2.0f%% (기준 %2.0f%%) | 판 쪽이 평균 %+.1f%%p" % (H, v.mean(), np.median(v), np.average(z, weights=w), (v < 0).mean() * 100, np.average(z < 0, weights=w) * 100, -v.mean()))
def report(nm, S, D, bond=False):
    print("\n" + "=" * 12, nm, "· 종목 %d개" % len(S), "=" * 12)
    if not len(D): print("표본 부족 (한 번도 안 뜸)"); return
    ev = D[D.st]; k = ev.f13.notna().sum(); print("초고점 %d건, 뜬 적 있는 종목 %d개, 가장 많은 해: %s" % (len(ev), ev.t.nunique(), ", ".join("%d년 %d건" % z for z in ev.d.dt.year.value_counts().head(3).items())))
    if bond and k < 30: print("표본 부족"); return
    print("\n[전체 기간]"); show(ev, D); mid = ev.d.sort_values().iloc[len(ev) // 2]
    for lab, f in (("앞 절반(~%s)" % str(mid)[:7], lambda q: q[q.d < mid]), ("뒤 절반(%s~)" % str(mid)[:7], lambda q: q[q.d >= mid])): print("\n[%s]" % lab); show(f(ev), f(D))
    print("\n[장기 하락·횡보 종목을 앱 추천 기준대로 뺀 뒤] 남은 신호 %d건 / 빠진 신호 %d건 (기준도 똑같이 거름)" % ((ev.lg == 1).sum(), (ev.lg != 1).sum())); show(ev[ev.lg == 1], D[D.lg == 1])
    l = -99; pt = None; keep = []
    for t, i in zip(ev.t, ev.i): keep.append(t != pt or i - l > 13); l = i if keep[-1] else l; pt = t
    e = ev[keep]; print("\n[참고] 13주 안에 다시 뜬 것까지 빼면 %d건 · 13주 뒤 평균 %+.1f%% 오름 %.0f%% · 13주 안 -20%%↓ %.0f%%" % (len(e), e.f13.mean(), (e.f13.dropna() > 0).mean() * 100, (e.mn.dropna() <= -20).mean() * 100))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음)"); print("🔥 주봉 초고점이 뜬 뒤 성적"); D = load(); A = D["G"]
    print("판정 = 앱 index.html superHot·weeklyCd 코드를 그대로 돌림: 주봉 RSI(14) 80↑ + 주봉 고가가 볼린저 상단(20주, 2배) 이상인 주가 최근 3주 안에 있음. 과열이 이어지면(5주 안) 고가가 가장 높은 주 하나만 표시")
    print("신호일 = 조건이 처음 켜진 주의 마지막 거래일. 매주 그 주까지의 봉만 넣어 다시 판정. 계속 켜져 있으면 첫 주만 셈. 수익률 = 신호 주 종가 기준, 배당 포함"); print("기준 = 초고점이 뜬 적 있는 같은 종목의 같은 기간 모든 주 (종목마다 신호 수만큼 무게). 차이의 괄호 = 95% 범위, 0이 걸치면 우연일 수 있음")
    from concurrent.futures import ThreadPoolExecutor
    K = ("미국 대형주", "미국 아무 종목(추첨)", "한국 ETF", "한국 채권·금리 ETF", "미국 채권·금리 ETF"); L = [A[k][1] for k in K]
    with ThreadPoolExecutor(4) as p: T = list(p.map(table, L))
    cat = lambda *v: pd.concat([x for x in v if len(x)] or [pd.DataFrame()], ignore_index=True)
    report("미국 주식 (대형주+추첨)", {**L[0], **L[1]}, cat(T[0], T[1])); report("  그중 미국 대형주", L[0], T[0]); report("  그중 미국 아무 종목(추첨)", L[1], T[1]); report("한국 ETF", L[2], T[2]); report("채권·금리 ETF (한국+미국)", {**L[3], **L[4]}, cat(T[3], T[4]), True)
if __name__ == "__main__": main()
