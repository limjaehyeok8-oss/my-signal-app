# ⭐(추천 신호 + AI 점수 30위 안)이 정말 더 오르나. 5거래일마다 앱 서버 코드로 목록을 다시 만들어 봄. 구글 호출 없음
from bt_c_lib import *
from concurrent.futures import ThreadPoolExecutor
import bt_rec
HZ = (20, 60, 250); START = "2008-01-01"
def feat(S, ev):
    def ln(t):
        s = S[t]; ts = ((pd.DatetimeIndex(s.index).tz_localize(None).tz_localize("America/New_York") + pd.Timedelta(hours=9.5)).tz_convert("UTC").tz_localize(None) - pd.Timestamp(0)) // pd.Timedelta(seconds=1)
        return json.dumps(dict(t=t, ts=[int(v) for v in ts], o=s.Open.tolist(), h=s.High.tolist(), l=s.Low.tolist(), c=s.Close.tolist(), v=s.Volume.tolist(), a=s["Adj Close"].tolist(), e=ev[t]))
    def run(ch):
        r = subprocess.run(["node", os.path.join(HERE, "bt_star_feat.js")], input="\n".join(map(ln, ch)) + "\n", capture_output=True, text=True, encoding="utf8")
        if r.returncode: raise RuntimeError(r.stderr[:500])
        if r.stderr.strip(): print(r.stderr.strip()[:300])
        return {q["t"]: q["f"] for q in map(json.loads, r.stdout.splitlines())}
    ts = [t for t in S if ev[t]]; out = {}
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        for o in ex.map(run, [ts[i:i+10] for i in range(0, len(ts), 10)]): out.update(o)
    return out
def rows(S, REG, cal):
    grid = cal[(cal >= START)][::5]; ev, pos = {}, {}
    for t, s in S.items():
        ix = s.index.get_indexer(grid); ev[t] = [int(i) for i in ix if i >= 400]
    F = feat(S, ev); R = []
    for t, s in S.items():
        if not ev[t]: continue
        o, l, c, a = [s[k].values.astype(float) for k in ("Open", "Low", "Close", "Adj Close")]; f = a / c; ao, al = o * f, l * f; n = len(c); bd = safe4(a, REG["US"].reindex(s.index, method="ffill").values.astype(float))
        for i, q in zip(ev[t], F[t]):
            if q is None: continue
            r = [(a[i+H] / ao[i+1] - 1) * 100 - FEE if i + H < n else np.nan for H in HZ]; lo = (al[i+1:i+61].min() / ao[i+1] - 1) * 100 if i + 60 < n else np.nan
            R.append((s.index[i], t, *q, bool(bd[i]), *r, lo))
    D = pd.DataFrame(R, columns=["d", "t", "ai", "wk", "ch", "ok", "sig", "ps", "tr", "g", "z4", "r20", "r60", "r250", "lo"])
    # 화면과 같은 순서로 자르기: AI 는 전체에서 상위 30개를 먼저 자른 뒤 공통 제외, 추천 신호는 업종마다 15개
    A = D[D.ai >= 3].sort_values(["d", "ai", "wk", "ch"], ascending=[True, False, False, False], kind="stable"); D["top"] = False; D.loc[A.index[A.groupby("d").cumcount() < 30], "top"] = True; D["top"] &= D.ok == 1
    P = D[D.sig == 1].sort_values(["d", "tr", "ps", "ch"], ascending=[True, False, False, False], kind="stable"); D["rec"] = False; D.loc[P.index[(P.g == "") | (P.groupby(["d", "g"]).cumcount() < 15)], "rec"] = True
    D["star"] = D.rec & D.top; return D
def safe4(c, mk):                                               # 매수 점수 4/4 (앱 기준: 종가>200일선, 200일선 상승, 1년 고점 -10% 안쪽, SPY 200일선 위)
    s = pd.Series(c); m = s.rolling(200).mean().values; h = s.rolling(250, min_periods=60).max().values; p = np.r_[np.full(20, np.nan), m[:-20]]
    with np.errstate(invalid="ignore"): return (c > m) & (m > p) & (c / h - 1 >= -0.10) & (mk == 1)
def show(D, G):
    B = D[D.ok == 1]
    for H in HZ:
        k = "r%d" % H; b = B.dropna(subset=[k]).groupby("d")[k].mean(); print("  [%d거래일 뒤]" % H)
        for nm, m in G:
            v = D[m].dropna(subset=[k])
            if len(v) < 100: print("    %-26s 표본 부족 (%d건)" % (nm, len(v))); continue
            x = v[k].values; e = x - v.d.map(b).values
            print("    %-26s %6d건 | 중앙 %+5.1f%% 평균 %+5.1f%% 오름 %2.0f%% | -20%%↓ %4.1f%%%s | 같은 날 추세 좋은 종목 평균보다 %+4.1f%%p (%s)" % (nm, len(x), np.median(x), x.mean(), (x > 0).mean() * 100, (x <= -20).mean() * 100, " · 도중 -20%% 닿음 %4.1f%%" % ((v.lo <= -20).mean() * 100) if H == 60 else "", e.mean(), bt_rec.ci(v.d.dt.year.values, e)))
def account(D, S, cal, m, key, hold=60, N=10, seed=None):       # 10칸 계좌: 다음 날 시가에 사서 60거래일 뒤 시가에 팖. key 높은 것부터
    cal = cal[cal >= D.d.min()]; C = pd.DataFrame({t: s["Adj Close"] for t, s in S.items()}).reindex(cal).ffill(); O = pd.DataFrame({t: s["Open"] * s["Adj Close"] / s["Close"] for t, s in S.items()}).reindex(cal); col = {t: j for j, t in enumerate(C)}; C, O = C.values, O.values
    v = D[m].copy(); v["k"] = np.random.default_rng(seed).random(len(v)) if seed is not None else v[key]; pos = {d: i for i, d in enumerate(cal)}; B = {pos[d]: [col[t] for t in g.sort_values("k", ascending=False, kind="stable").t] for d, g in v.groupby("d")}
    cash, H, E, nb = 1.0, {}, [1.0], 0; U = []; fee = FEE / 200
    for d in range(1, len(cal)):
        for c in [c for c, h in H.items() if d - h[1] >= hold and not np.isnan(O[d, c])]: cash += H.pop(c)[0] * O[d, c] * (1 - fee)
        for c in B.get(d - 1, []):
            if len(H) >= N: break
            if c in H or np.isnan(O[d, c]): continue
            z = min(E[-1] / N, cash)
            if z < E[-1] / N / 4: break
            cash -= z; H[c] = (z * (1 - fee) / O[d, c], d); nb += 1
        w = sum(h[0] * C[d, c] for c, h in H.items()); E.append(cash + w); U.append(w / E[-1])
    return bt_rec.perf(np.array(E), cal) + (np.mean(U) * 100, nb)
def main(which="app"):
    sys.stdout.reconfigure(encoding="utf-8"); D0 = load(); spy = D0["REG"]["US"].index
    print("# ⭐ = 추천 신호도 뜨고 AI 점수도 30위 안 (화면과 같은 공통 제외). 5거래일마다 앱 서버 코드로 목록을 다시 만들고, 다음 날 시가에 삼. 비용 %.2f%% 뺌" % FEE)
    print("⚠ 상장폐지 종목 없음 · 실적 50점 미만을 빼는 규칙은 과거 자료가 없어 못 넣음 · 5거래일마다만 봐서 붙어 있는 신호가 겹침")
    if which == "app": S = bt_rec.fetch(bt_rec.universe()); nm = "앱 추천 후보 목록 (⚠ 지금 고른 종목이라 평균은 부풀려짐, '차이'만 보세요)"
    else: S = {**D0["G"]["미국 대형주"][1], **D0["G"]["미국 아무 종목(추첨)"][1]}; nm = "대형주 + 추첨 종목 (무작위 확인용)"
    D = rows(S, D0["REG"], spy); print("\n===== %s · 종목 %d개 · %s ~ %s =====" % (nm, len(S), str(D.d.min())[:10], str(D.d.max())[:10]))
    print("하루 목록 평균: 추천 신호 %.1f개 · AI 30위 안 %.1f개 · ⭐ %.1f개" % tuple(D.groupby("d")[k].sum().mean() for k in ("rec", "top", "star")))
    ok = D.ok == 1; G = [("⭐ 둘 다", D.star), ("추천 신호만", D.rec & ~D.top), ("AI 30위만", D.top & ~D.rec), ("추세 좋은 종목 전부", ok), ("⭐ + 매수 4/4", D.star & D.z4), ("⭐ 인데 4/4 아님", D.star & ~D.z4), ("⭐ 없이 4/4", ok & ~D.star & D.z4)]
    mid = D.d[D.star].median() if D.star.any() else D.d.median()
    for l, f in (("전체", D.d >= D.d.min()), ("앞 절반(~%s)" % str(mid)[:7], D.d < mid), ("뒤 절반(%s~)" % str(mid)[:7], D.d >= mid)): print("\n[%s]" % l); show(D[f], [(n, m[f]) for n, m in G])
    print("\n[10칸 계좌] AI 점수 높은 것부터 최대 10개, 60거래일 뒤 팖 (연 수익 / 최대 낙폭 / 투자비중)")
    for n, m in G[:3] + G[4:5]: r = account(D, S, spy, m, "ai"); print("  %-26s 연 %+5.1f%% / %4.0f%% / %3.0f%% · %d번 삼" % (n, *r))
    r = [account(D, S, spy, ok, "ai", seed=q) for q in range(10)]; print("  %-26s 연 %+5.1f%% / %4.0f%% / %3.0f%% (제비뽑기 10번 평균)" % ("추세 좋은 종목 아무거나", *np.mean([x[:3] for x in r], 0)))
if __name__ == "__main__": main()
