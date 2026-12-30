# 🤖 1234봇이 장기 하락 종목을 안 사면 나아지나. 매매 규칙은 앱 코드 그대로(bt_1234_down.js), 구글 호출 없음. 앱 변경 없음. 정보 제공용
import tempfile
from bt_c_lib import *
DEF = (("A", "장기 하락·횡보 (봇 화면의 📉 기준)"), ("B", "장기 하락만 (200일선 아래 + 선도 내려감)"), ("C", "200일선 아래 전부"), ("D", "장기 상승 아님 (앱 추천 기준)"))
def node(j):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(j, f); f.close(); r = subprocess.run(["node", "--max-old-space-size=6000", os.path.join(HERE, "bt_1234_down.js"), f.name], capture_output=True, text=True, encoding="utf8"); os.unlink(f.name)
    if r.returncode: raise RuntimeError(r.stderr[:800])
    return r.stdout
def pack(S):
    d = {}
    for t, x in S.items(): f = (x["Adj Close"] / x.Close).values; d[t] = dict(dates=[str(i)[:10] for i in x.index], **{k: (x[c].values * f).tolist() for k, c in zip("ohlc", COLS[:4])})
    return d
def cg(s): return (s.iloc[-1] - s.iloc[0]) / ((s.index[-1] - s.index[0]).days / 365.25) * 100
def dd(s): return (s / s.cummax() - 1).min() * 100
def boot(r, bad, t):                                             # 제외할 거래 평균 - 남길 거래 평균, 해(연도)로 다시 뽑은 95% 범위
    y = pd.DatetimeIndex(t).year; Y = np.unique(y); a = np.array([[r[(y == k) & bad].sum(), ((y == k) & bad).sum(), r[(y == k) & ~bad].sum(), ((y == k) & ~bad).sum()] for k in Y], float); q = a[np.random.default_rng(7).integers(0, len(Y), (3000, len(Y)))].sum(1); v = q[:, 0] / np.maximum(q[:, 1], 1) - q[:, 2] / np.maximum(q[:, 3], 1); lo, hi = np.percentile(v, [2.5, 97.5]); return "제외할 거래가 %+.1f%%p (%+.1f~%+.1f) %s" % (r[bad].mean() - r[~bad].mean(), lo, hi, "뚜렷" if lo * hi > 0 else "우연일 수 있음")
def group(nm, S, port):
    d = pack(S); cal = sorted(set().union(*[set(x["dates"]) for x in d.values()])); sig = json.loads(node(dict(mode="sig", d=d))); F = features(S, {t: [q[0] for q in v] for t, v in sig.items() if v}, lg=1); L = {}
    for t, v in sig.items():
        for q, z in zip(v, F.get(t, [])): L[t, q[0]] = dict(A=q[1], B=q[2], C=q[3], D=None if q[3] is None or z.get("lt") is None else 1 - z["lt"])
    skip = {k: {t: [q[0] for q in v if L.get((t, q[0]), {}).get(k)] for t, v in sig.items()} for k, _ in DEF}; ST = "2012-01-01"
    runs = [dict(name="free", max=9999, free=1, start=ST)]
    if port:
        for k in ("",) + tuple(k for k, _ in DEF): runs += [dict(name="%s|%d" % (k, y), skip=k, max=5, start="%d-01-01" % y) for y in range(2012, 2023)]
    Q = {q["name"]: q for q in map(json.loads, node(dict(mode="run", cal=cal, d=d, skip=skip, runs=runs)).splitlines())}
    T = pd.DataFrame([dict(t=s, d=d[s]["dates"][i], r=p * 100, h=j - i, **L.get((s, i), {})) for s, i, j, p in Q["free"]["tr"]]); T["d"] = pd.to_datetime(T.d); mid = T.d.sort_values().iloc[len(T) // 2]
    print("\n" + "=" * 10, nm, "· 종목 %d개 · 끝난 거래 %d건 · %s~%s" % (len(S), len(T), str(T.d.min())[:7], str(T.d.max())[:7]), "=" * 10); print("[거래 하나하나] 자리 제한 없이 신호마다 다 샀을 때")
    def ln(lab, x): print("    %-10s %5d건 이익 %3.0f%% 평균 %+5.2f%% 중앙 %+5.2f%% 하위10%% %+5.1f%% 최악 %+4.0f%% 보유 %3.0f일" % (lab, len(x), (x.r > 0).mean() * 100, x.r.mean(), x.r.median(), x.r.quantile(.1), x.r.min(), x.h.median())) if len(x) else print("    %s 0건" % lab)
    ln("전체", T)
    for k, lab in DEF:
        x = T.dropna(subset=[k]); b = x[k] == 1; print("  ■ " + lab); ln("제외할 것", x[b]); ln("남길 것", x[~b])
        if b.sum() >= 30: print("    " + boot(x.r.values, b.values, x.d.values) + " | 앞 절반 %+.1f · 뒤 절반 %+.1f" % tuple(z[z[k] == 1].r.mean() - z[z[k] == 0].r.mean() for z in (x[x.d < mid], x[x.d >= mid])))
    if not port: return
    print("\n[봇 그대로] 최대 5종목, 한 종목에 처음 돈의 5분의 1씩, 번 돈은 다시 안 넣음"); s0 = {}
    for k, lab in (("", "지금 (안 거름)"),) + DEF:
        S_ = {}
        for y in range(2012, 2023): e = Q["%s|%d" % (k, y)]["eq"]; S_[y] = pd.Series([v for _, v in e], index=pd.to_datetime([a for a, _ in e]))
        q = Q["%s|2012" % k]; s = S_[2012]; r = np.array([z[3] for z in q["tr"]]) * 100; m = s.index[len(s) // 2]; s0 = s0 or S_
        print("  %-34s 처음 돈의 연 %+5.1f%% 최대낙폭 %4.0f%% | 앞 %+5.1f%% 뒤 %+5.1f%% | 거래 %d 이익 %.0f%% 한 번 %+.2f%% 평균 %.1f종목 보유%s" % (("" if not k else "빼면: ") + lab, cg(s), dd(s), cg(s[:m]), cg(s[m:]), len(r), (r > 0).mean() * 100, r.mean(), q["used"], "" if not k else " | 시작한 해를 바꿔도 지금보다 나음 %d/11, 낙폭 작음 %d/11" % (sum(cg(S_[y]) > cg(s0[y]) for y in S_), sum(dd(S_[y]) > dd(s0[y]) for y in S_))))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); import yfinance as yf; B = open(os.path.join(HERE, "..", "gs", "Bot.gs"), encoding="utf8").read(); L = re.findall(r'"([A-Z.\-]+)"', re.search(r"BOT_D_LIST = \[(.*?)\];", B, re.S).group(1)); S = {}
    for i in range(0, len(L), 30):
        d = yf.download(L[i:i+30], start="2010-01-01", auto_adjust=False, progress=False, group_by="ticker", threads=True)
        for t in L[i:i+30]:
            if t in d.columns.get_level_values(0):
                x = d[t].dropna(subset=COLS); x = x[(x[COLS[:5]] > 0).all(axis=1)][COLS]
                if len(x) >= 400: S[t] = x
    print("🤖 1234봇에서 장기 하락 종목을 안 사면? 규칙은 앱과 같음: W자 4번 양봉 다음 날 시가 매수, 첫 바닥 이탈 손절, 2R에서 절반, 나머지는 20일선 이탈. 비용 한 번에 0.25%, 배당 포함"); print("⚠ 상장폐지 종목이 없음. 봇 목록은 지금 잘된 회사 위주라 떨어졌다가 살아난 종목이 많아, 하락 종목 성적이 실제보다 좋게 나옴")
    group("봇이 보는 종목", S, True); G = load()["G"]["미국 아무 종목(추첨)"][1]; group("미국 아무 종목(추첨)", {t: x[x.index >= "2010-01-01"] for t, x in G.items() if (x.index >= "2010-01-01").sum() >= 400}, False)
if __name__ == "__main__": main()
