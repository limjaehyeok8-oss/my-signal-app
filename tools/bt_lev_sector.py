# 🤖 레버리지봇(TQQQ·SOXL)에 다른 섹터 ETF를 넣으면 나아지나. 앱 규칙 그대로(bt_lev_sector.js), 구글 호출 없음. 앱 변경 없음. 정보 제공용
import json, os, subprocess, sys, tempfile, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); HERE = os.path.dirname(os.path.abspath(__file__)); CORE = ["TQQQ", "SOXL"]; OLD = ["QLD", "USD"]
S3 = {"TECL": "기술", "FAS": "금융", "ERX": "에너지(20년부터 2배)", "CURE": "헬스케어", "LABU": "바이오", "DRN": "부동산", "UTSL": "유틸리티", "NAIL": "주택건설", "DFEN": "방산", "DUSL": "산업재", "RETL": "소매", "WANT": "경기소비", "TPOR": "운송", "NUGT": "금광(20년부터 2배)", "DPST": "지역은행"}
S2 = {"ROM": "기술", "UYG": "금융", "DIG": "에너지", "UCC": "경기소비", "UGE": "필수소비", "UXI": "산업재", "RXL": "헬스케어", "UYM": "소재", "UPW": "유틸리티", "URE": "부동산"}
S1 = {"XLK": "기술", "XLF": "금융", "XLE": "에너지", "XLV": "헬스케어", "XLI": "산업재", "XLY": "경기소비", "XLP": "필수소비", "XLB": "소재", "XLU": "유틸리티", "XLRE": "부동산", "XLC": "통신"}
def load(ts):
    import yfinance as yf; out = {}
    for t in ts:
        for _ in range(3):
            try:
                x = yf.Ticker(t).history(start="2005-01-01", auto_adjust=True)[["Open", "High", "Low", "Close"]].dropna(); x = x[(x > 0).all(axis=1)]
                if len(x) > 300: x.index = x.index.tz_localize(None).normalize(); out[t] = x[~x.index.duplicated()]; break
            except Exception as e: print("받기 실패", t, str(e)[:80])
    return out
def simulate(P, runs, cal):
    d = {t: dict(dates=[str(i.date()) for i in x.index], o=x.Open.tolist(), h=x.High.tolist(), l=x.Low.tolist(), c=x.Close.tolist()) for t, x in P.items()}
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False); json.dump(dict(cal=cal, d=d, runs=runs), f); f.close()
    r = subprocess.run(["node", "--max-old-space-size=6000", os.path.join(HERE, "bt_lev_sector.js"), f.name], capture_output=True, text=True, encoding="utf8"); os.unlink(f.name)
    if r.returncode: raise RuntimeError(r.stderr[:800])
    out = {}
    for s in r.stdout.splitlines(): q = json.loads(s); q["s"] = pd.Series([v for _, v in q["eq"]], index=pd.to_datetime([a for a, _ in q["eq"]])); out[q["name"]] = q
    return out
def cg(s): y = (s.index[-1] - s.index[0]).days / 365.25; return ((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1) * 100
def dd(s): return (s / s.cummax() - 1).min() * 100
def boot(a, b, L=6):                                             # 달 수익 차이를 6달씩 묶어 다시 뽑은 95% 범위 (한 해 %p 정도로 환산)
    m = lambda s: np.log(s.resample("ME").last()).diff().dropna(); d = (m(a) - m(b)).dropna().values; n = len(d); g = np.random.default_rng(7); k = int(np.ceil(n / L))
    v = d[(g.integers(0, n, (3000, k))[:, :, None] + np.arange(L)) % n].reshape(3000, -1)[:, :n].mean(1) * 1200; lo, hi = np.percentile(v, [2.5, 97.5]); return "차이 연 %+.0f (%+.0f~%+.0f) %s" % (d.mean() * 1200, lo, hi, "뚜렷" if lo * hi > 0 else "우연일 수 있음")
def row(nm, q, base=None, mid=None):
    s = q["s"] if isinstance(q, dict) else q; mid = s.index[len(s) // 2] if mid is None else mid; y = s.resample("YE").last(); yr = pd.concat([s.iloc[:1], y]).pct_change().dropna() * 100
    x = "" if not isinstance(q, dict) else " | 거래 %3d 이익 %2.0f%% 투자중 %2.0f%%" % (len(q["tr"]), np.mean([r > 0 for _, r in q["tr"]]) * 100 if q["tr"] else 0, q["inv"] * 100)
    print("  %-34s 연 %+6.1f%% 최대낙폭 %4.0f%% 낙폭대비 %.2f | 앞 %+6.1f%% 뒤 %+6.1f%% 최근5년 %+6.1f%% | 최악의 해 %d년 %+4.0f%%%s%s" % (nm, cg(s), dd(s), cg(s) / abs(dd(s)), cg(s[:mid]), cg(s[mid:]), cg(s[s.index[-1] - pd.Timedelta(days=1826):]), yr.idxmin().year, yr.min(), x, "" if base is None else " | " + boot(s, base["s"])))
def main():
    sys.stdout.reconfigure(encoding="utf-8"); P = load(["SPY"] + CORE + OLD + list(S3) + list(S2) + list(S1)); cal = [str(i.date()) for i in P["SPY"].index]
    print("🤖 레버리지봇에 섹터 ETF 넣기. 규칙은 앱과 같음: 200일선 +5% 위 매수, -5% 아래 매도, 월봉 하이킨아시 음봉이면 매도, 주봉 초저점 매수. 3개월 상승률 순. 다음 날 시가, 비용 한 번에 0.25%, 달러 기준, 배당 포함, 현금 이자 0")
    print("⚠ 지금 남아 있는 ETF만 있음 (문 닫은 레버리지 ETF는 빠져서 섹터 쪽이 좋게 나왔을 수 있음)"); print("자료 시작: " + ", ".join("%s %s" % (t, str(x.index[0])[:7]) for t, x in P.items()))
    has = lambda d: [t for t in d if t in P]; s3, s2, s1 = has(S3), has(S2), has(S1); ST = "2011-02-01"; pri = {t: 1 for t in CORE + OLD}; R = []
    def add(nm, l, m, st=ST, p=None): R.append(dict(name=nm, list=l, max=m, start=st, pri=p or {}))
    add("지금 (TQQQ·SOXL, 2개)", CORE, 2)
    for lab, S in (("3배 섹터", s3), ("2배 섹터", s2), ("일반 섹터", s1)):
        for m in (2, 3, 4, 5): add("지금+%s, 최대 %d개" % (lab, m), CORE + S, m)
        add("지금+%s, 빈자리에만 2개" % lab, CORE + S, 2, p=pri); add("%s만, 최대 3개" % lab, S, 3)
    for t in s3: add("+%s" % t, CORE + [t], 2); add("+%s·3" % t, CORE + [t], 3); add("혼자 %s" % t, [t], 1)
    for t in CORE: add("혼자 %s" % t, [t], 1)
    MAIN = ["지금 (TQQQ·SOXL, 2개)"] + ["지금+3배 섹터, 최대 %d개" % m for m in (2, 3, 4, 5)] + ["지금+3배 섹터, 빈자리에만 2개", "지금+일반 섹터, 빈자리에만 2개"]; by = {r["name"]: r for r in R}
    for y in range(2012, 2023):
        for nm in MAIN: R.append(dict(by[nm], name="%d|%s" % (y, nm), start="%d-01-01" % y))
    O = "2007-12-01"; add("옛 QLD·USD, 2개", OLD, 2, O)
    for m in (2, 3, 4, 5): add("옛 +2배 섹터, 최대 %d개" % m, OLD + s2, m, O)
    add("옛 +2배 섹터, 빈자리에만 2개", OLD + s2, 2, O, pri); add("옛 +일반 섹터, 빈자리에만 2개", OLD + s1, 2, O, pri)
    Q = simulate(P, R, cal); b = Q[MAIN[0]]; mid = b["s"].index[len(b["s"]) // 2]
    print("\n===== [1] 2011-02부터 · 앞/뒤 나눈 날 %s =====" % str(mid)[:7]); row(MAIN[0], b)
    for r in R:
        if r["name"].startswith("지금+") or "섹터만" in r["name"]: row(r["name"], Q[r["name"]], b)
    for t in CORE + ["SPY"]: row("그냥 보유 " + t, P[t].Close[ST:])
    q = Q["지금+3배 섹터, 최대 2개"]; T = pd.DataFrame(q["tr"], columns=["t", "r"]); print("\n  3배 섹터를 넣고 2개일 때 실제로 산 종목: " + ", ".join("%s %d번 평균 %+.0f%%" % (t, len(g), g.r.mean() * 100) for t, g in sorted(T.groupby("t"), key=lambda z: -len(z[1]))))
    print("\n===== [2] 섹터 하나씩만 추가 (여럿 중 좋은 걸 고르면 우연이 섞임) ====="); mb = b["s"]
    for t in s3:
        f = max(pd.Timestamp(ST), P[t].index[204]); a, c, z = Q["+" + t]["s"][f:], Q["+%s·3" % t]["s"][f:], Q["혼자 " + t]["s"][f:]; w = mb[f:]; h = P[t].Close[f:]
        print("  %-5s %-14s %s부터 | 지금 연 %+5.1f%% 낙폭 %3.0f%% → 넣고 2개 연 %+5.1f%% 낙폭 %3.0f%% · 3개 연 %+5.1f%% 낙폭 %3.0f%% | 이 종목만 규칙대로 연 %+5.1f%% 낙폭 %3.0f%% (그냥 보유 연 %+5.1f%% 낙폭 %3.0f%%)" % (t, S3[t], str(f)[:7], cg(w), dd(w), cg(a), dd(a), cg(c), dd(c), cg(z), dd(z), cg(h), dd(h)))
    for t in CORE: row("%s만 규칙대로" % t, Q["혼자 " + t])
    print("\n===== [3] 시작한 해를 바꿔도 같은가 (그해 1월부터 지금까지 연 수익 / 최대낙폭) =====")
    for nm in MAIN:
        v = [Q["%d|%s" % (y, nm)]["s"] for y in range(2012, 2023)]; w = [Q["%d|%s" % (y, MAIN[0])]["s"] for y in range(2012, 2023)]
        print("  %-28s %s%s" % (nm, " ".join("%d:%+.0f/%.0f" % (y % 100, cg(s), dd(s)) for y, s in zip(range(2012, 2023), v)), "" if nm == MAIN[0] else " | 지금보다 수익 나음 %d/11, 낙폭 작음 %d/11" % (sum(cg(a) > cg(c) for a, c in zip(v, w)), sum(dd(a) > dd(c) for a, c in zip(v, w)))))
    print("\n===== [4] 2008년 폭락까지 넣은 시험: 2배 ETF(QLD 나스닥 · USD 반도체), 2007-12부터 ====="); b2 = Q["옛 QLD·USD, 2개"]; row("옛 QLD·USD, 2개", b2)
    for r in R:
        if r["name"].startswith("옛 +"): row(r["name"], Q[r["name"]], b2)
    print("\n  2007-12~2010-12만"); [print("    %-30s %+.0f%% 낙폭 %.0f%%" % (r["name"], (Q[r["name"]]["s"][:"2010-12"].iloc[-1] - 1) * 100, dd(Q[r["name"]]["s"][:"2010-12"]))) for r in R if r["name"].startswith("옛")]
if __name__ == "__main__": main()
