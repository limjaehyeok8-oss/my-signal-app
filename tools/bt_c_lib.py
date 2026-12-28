# bt_c*.py 공통: 자료 받기, 앱과 같은 매수 신호, 성적 계산, 표. 구글 호출 없음. 정보 제공용
import os, re, sys, json, pickle, random, subprocess, urllib.request, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
FEE = 0.25; HS = (15, 30, 60); COLS = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]; HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.environ.get("BT_CACHE", "/tmp/bt_c_cache.pkl")
US = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()

USB = "TLT IEF IEI SHY BND AGG LQD HYG TIP SGOV BIL SHV VGSH VGIT VGLT".split()

def rsi14(c):                                                   # 서버와 같은 와일더 방식
    up = dn = 0.0; out = np.empty(len(c)); p = c[0]
    for i, x in enumerate(c):
        d = x - p; up = up * 13 / 14 + max(d, 0) / 14; dn = dn * 13 / 14 + max(-d, 0) / 14; out[i] = 100 - 100 / (1 + up / (dn + 1e-12)); p = x
    return out
def score(c, mk):                                               # "지금 사도 되나요" 점수 (gs/BbAlert.gs _safeZone). mk = 시장이 200일선 위(1/0), 모르면 nan → -1
    s = pd.Series(c); m200 = s.rolling(200).mean().values; m20 = s.rolling(20).mean().values; hi = s.rolling(250, min_periods=60).max().values
    p20 = np.r_[np.full(20, np.nan), m200[:-20]]; ok = ~np.isnan(m200) & ~np.isnan(p20) & ~np.isnan(mk)
    with np.errstate(invalid="ignore"): L = [c > m200, m200 > p20, c / hi - 1 >= -0.10, (c / m20 - 1 <= 0.08) & (rsi14(c) < 70), mk == 1]
    return np.where(ok, sum(x.astype(int) for x in L), -1)
def flags(o, h, l, c):                                          # 하이킨아시 색 전환 + 20일선 (앱 haSignalFlags 의 buyEv·sellEv)
    n = len(c); hc = (o + h + l + c) / 4; ho = np.empty(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i-1] + hc[i-1]) / 2
    g = hc > ho; pg = np.r_[False, g[:-1]]; m20 = pd.Series(c).rolling(20).mean().values
    with np.errstate(invalid="ignore"): be = g & ~pg & (c > m20); se = ~g & pg & (c < m20)
    be[0] = se[0] = False; return be, se
def signals(o, h, l, c):                                        # (매수일, 매도일 또는 None). 이미 산 상태에서 또 뜬 신호는 안 셈 = 첫날만
    be, se = flags(o, h, l, c); out = []; b = None
    for i in range(len(c)):
        if b is None and be[i]: b = i
        elif b is not None and se[i]: out.append((b, i)); b = None
    if b is not None: out.append((b, None))
    return out

def _build():
    import yfinance as yf
    def get(ts):
        out = {}
        for i in range(0, len(ts), 30):
            p = ts[i:i+30]
            try: d = yf.download(p, start="1994-01-01", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
            except Exception as e: print("받기 실패", repr(e)[:80]); continue
            for t in p:
                if t not in d.columns.get_level_values(0): continue
                x = d[t].dropna(subset=COLS); x = x[(x.Close > 0) & (x.Open > 0) & (x.Low > 0) & (x["Adj Close"] > 0)][COLS]
                if len(x) >= 400: out[t] = x
        return out
    def regime(t):
        c = get([t])[t]["Adj Close"]; m = c.rolling(200).mean(); return (c > m).astype(float).where(m.notna())
    rows = re.findall(r'\["([0-9A-Z]{6})",\s*"([^"]+)",\s*"([^"]+)"\]', open(os.path.join(HERE, "..", "gs", "KrEtf.gs"), encoding="utf8").read())
    lev = r"레버리지|인버스|곱버스|2X"; bond = r"채권|머니마켓|CD|KOFR|SOFR|초단기|국고채|회사채|금융채|금리|통안채|국채"
    kr = [c + ".KS" for c, n, g in rows if not re.search(lev, n) and not re.search(bond, n)]; bd = [c + ".KS" for c, n, g in rows if not re.search(lev, n) and re.search(bond, n)]
    rnd = []
    try:
        for u, etf, tst in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6, 3), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4, 6)):
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) > 6 and p[etf] != "Y" and p[tst] != "Y" and p[0].isalpha() and len(p[0]) <= 4 and p[0] not in US and not re.search(r"Warrant|Unit|Right|Preferred|Notes|Acquisition", p[1]): rnd.append(p[0])
        random.seed(11); rnd = random.sample(sorted(set(rnd)), 250)
    except Exception as e: print("목록 실패", repr(e)); rnd = []
    D = {"REG": {"US": regime("SPY"), "KR": regime("069500.KS")}, "G": {}}
    for nm, L, m in (("미국 대형주", US, "US"), ("미국 아무 종목(추첨)", rnd, "US"), ("한국 ETF", kr, "KR"), ("한국 채권·금리 ETF", bd, "KR"), ("미국 채권·금리 ETF", USB, "US")): D["G"][nm] = (m, get(L))
    return D
def load():
    if os.path.exists(CACHE): return pickle.load(open(CACHE, "rb"))
    D = _build(); pickle.dump(D, open(CACHE, "wb")); return D

def features(stocks, evs, bot=0, lg=0, x=0):                                      # 앱 서버 코드로 신호일마다 점수·손익비·월봉·주봉·낙폭 (bt_c_feat.js)
    def ln(t):
        s = stocks[t]; kr = t.endswith((".KS", ".KQ")); tz, hr = ("Asia/Seoul", 9.0) if kr else ("America/New_York", 9.5)
        ts = ((pd.DatetimeIndex(s.index).tz_localize(None).tz_localize(tz) + pd.Timedelta(hours=hr)).tz_convert("UTC").tz_localize(None) - pd.Timestamp(0)) // pd.Timedelta(seconds=1)
        return json.dumps(dict(t=t, ts=[int(v) for v in ts], o=s.Open.tolist(), h=s.High.tolist(), l=s.Low.tolist(), c=s.Close.tolist(), v=s.Volume.tolist(), a=s["Adj Close"].tolist(), e=evs[t], bot=bot, lg=lg, x=x))
    out = {}; ts = [t for t in stocks if evs.get(t)]
    for i in range(0, len(ts), 40):
        r = subprocess.run(["node", os.path.join(HERE, "bt_c_feat.js")], input="\n".join(map(ln, ts[i:i+40])) + "\n", capture_output=True, text=True, encoding="utf8")
        if r.returncode: raise RuntimeError(r.stderr[:500])
        if r.stderr.strip(): print(r.stderr.strip()[:400])
        for s in r.stdout.splitlines(): q = json.loads(s); out[q["t"]] = q["f"]
    return out

def events(mkt, stocks, REG, feat=False, base=False, x=0):           # 신호 하나 = dict. 매수는 다음 거래일 시가, 비용 0.25% 뺌, 수익률은 배당 포함
    E, B, firsts, idx = [], [], [], {}
    for t, s0 in stocks.items():
        o, h, l, c, a = [s0[k].values.astype(float) for k in COLS[:5]]; n = len(c); f = a / c; ao, al, ac = o * f, l * f, a; ix = s0.index
        mk = REG[mkt].reindex(ix, method="ffill").values.astype(float); sc = score(a, mk); firsts.append(ix[min(252, n - 1)]); idx[t] = []
        def fwd(i):
            e = ao[i+1]; return {H: ((ac[i+H] / e - 1) * 100 - FEE, (al[i+1:i+H+1].min() / e - 1) * 100) for H in HS if i + H < n}
        if base: B += [dict(t=t, d=ix[i], badge=int(sc[i]), f=fwd(i)) for i in range(252, n - 60, 5)]
        for b, s in signals(o, h, l, c):
            if b < 252 or b + 1 >= n: continue
            q = dict(t=t, d=ix[b], badge=int(sc[b]), mk=mk[b], f=fwd(b), tr=None)
            if s is not None and s + 1 < n:
                q["tr"] = ((ao[s+1] / ao[b+1] - 1) * 100 - FEE, s - b); q["cv"] = (ix[b+1:s+2], np.r_[ac[b+1] / ao[b+1] - 1 - FEE / 100, ac[b+2:s+1] / ac[b+1:s] - 1, ao[s+1] / ac[s] - 1])
            E.append(q); idx[t].append(b)
    if feat:
        F = features(stocks, idx, x=x); pos = {}
        for q in E: k = pos.get(q["t"], 0); q.update(F[q["t"]][k]); pos[q["t"]] = k + 1
    return E, B, firsts

warn = lambda n: "  ⚠ 표본 부족" if n < 30 else ""
def cell(v, H):
    v = [q for q in v if H in q["f"]]
    if not v: return "     0건"
    r = np.array([q["f"][H][0] for q in v]); d = np.array([q["f"][H][1] for q in v])
    return "%6d건 %3d달 | 평균 %+5.1f%% | 중앙 %+5.1f%% | 오름 %3.0f%% | 끝에 -10%%↓ %4.1f%% | 도중 -10%%↓ %4.1f%% | 최악 %+4.0f%%%s" % (len(r), len({(q["d"].year, q["d"].month) for q in v}), r.mean(), np.median(r), (r > 0).mean() * 100, (r <= -10).mean() * 100, (d <= -10).mean() * 100, r.min(), warn(len(r)))
def halves(E):
    if not E: return [("전체", lambda q: True)]
    ds = sorted(q["d"] for q in E); m = ds[len(ds) // 2]; s = str(m)[:7]
    return [("전체", lambda q: True), ("앞 절반(~%s)" % s, lambda q: q["d"] < m), ("뒤 절반(%s~)" % s, lambda q: q["d"] >= m)]
def groups(E, G, B=None):                                       # G: [(이름, 조건)]
    for pn, pf in halves(E):
        for H in HS:
            print("\n[%s · %d거래일 뒤]" % (pn, H))
            for nm, f in G:
                print("  %-14s" % nm, cell([q for q in E if pf(q) and f(q)], H))
                if B and pn == "전체": print("  %-12s" % "  └ 아무 날", cell([q for q in B if f(q)], H))
def diff(E, fa, fb, label):                                     # 두 묶음 평균 차이. 같은 달 신호는 한 덩어리로 다시 뽑아 95% 범위
    rng = np.random.default_rng(7); print("\n[차이가 우연인가] " + label)
    for pn, pf in halves(E):
        for H in HS:
            m = {}
            for q in E:
                if not pf(q) or H not in q["f"]: continue
                z = m.setdefault((q["d"].year, q["d"].month), np.zeros((2, 3))); r = q["f"][H][0]
                if fa(q): z[0] += (1, r, r <= -10)
                if fb(q): z[1] += (1, r, r <= -10)
            M = np.array(list(m.values())) if m else np.zeros((1, 2, 3)); T = M.sum(0)
            if len(M) < 24 or (T[:, 0] < 30).any(): print("  %-18s %2d일  표본 부족" % (pn, H)); continue
            S = np.array([M[rng.integers(0, len(M), len(M))].sum(0) for _ in range(2000)]); S = S[(S[:, :, 0] > 0).all(1)]; o = []
            for j, k in ((1, 1), (2, 100)):
                u = (S[:, 0, j] / S[:, 0, 0] - S[:, 1, j] / S[:, 1, 0]) * k; a, b = np.percentile(u, [2.5, 97.5]); o.append("%+5.1f%%p (%+.1f ~ %+.1f) %s" % ((T[0, j] / T[0, 0] - T[1, j] / T[1, 0]) * k, a, b, "뚜렷" if a * b > 0 else "우연일 수 있음"))
            print("  %-18s %2d일  평균 %s | -10%%↓ 비율 %s" % (pn, H, o[0], o[1]))
def port(items, firsts):                                        # 종목마다 같은 돈을 나눠 두고 신호 때만 투자, 나머지는 이자 없는 현금
    S = {}; N = {}
    for d, r in items:
        for a, b in zip(d, r): S[a] = S.get(a, 0) + b; N[a] = N.get(a, 0) + 1
    if not S: return None
    f = np.sort(np.array(firsts, dtype="datetime64[ns]")); days = pd.DatetimeIndex(sorted(S)); live = np.maximum(np.searchsorted(f, days.values.astype("datetime64[ns]"), side="right"), 1)
    r = np.array([S[d] for d in days]) / live; inv = np.array([N[d] for d in days]) / live; q = np.cumprod(1 + r); y = max((days[-1] - days[0]).days / 365.25, .5)
    return (q[-1] ** (1 / y) - 1) * 100, (q / np.maximum.accumulate(np.r_[1, q])[1:] - 1).min() * 100, inv.mean() * 100
def block(E, rules, firsts):                                    # rules: [(이름, 남길 조건)]. 막기 전/후: 30일 뒤 + 앱 매도 신호까지 들고 갔을 때 + 계좌
    print("\n[막기 전/후] 신호에 사서 앱 매도 신호에 팔 때 (비용 %.2f%% 뺌)" % FEE)
    for pn, pf in halves(E):
        for nm, f in rules:
            v = [q for q in E if pf(q) and f(q)]; w = [q for q in v if q["tr"]]
            if not w: print("  %-18s %-16s 0건" % (pn, nm)); continue
            r = np.array([q["tr"][0] for q in w]); hd = np.array([q["tr"][1] for q in w]); g = [q["f"][30][0] for q in v if 30 in q["f"]]; p = port([q["cv"] for q in w], firsts)
            print("  %-18s %-16s %6d번 | 30일 뒤 평균 %+.1f%% | 거래 평균 %+.2f%% 중앙 %+.2f%% 승률 %2.0f%% | -10%%↓ %4.1f%% | +20%%↑ %4.1f%% | 최악 %+.0f%% | %2.0f일 보유 | 계좌 연 %+.1f%% 최대낙폭 %.0f%% 투자비중 %.0f%%%s" % (pn, nm, len(r), np.mean(g) if g else 0, r.mean(), np.median(r), (r > 0).mean() * 100, (r <= -10).mean() * 100, (r >= 20).mean() * 100, r.min(), hd.mean(), *p, warn(len(r))))
def head(title):
    sys.stdout.reconfigure(encoding="utf-8"); print(title); print("⚠ 상장폐지 종목이 없으면 결과가 좋게 나온다 (이 자료에는 지금 살아 있는 종목만 있음. 많이 빠진 종목·약한 종목 쪽이 특히 좋게 보임)")
    print("신호 = 앱 일봉 매수 신호(하이킨아시 양봉 전환 + 20일선 위, 이미 산 상태면 안 셈). 다음 날 시가에 삼, 비용 %.2f%% 뺌, 배당 포함. 'N달' = 신호가 나온 달 수 (한꺼번에 몰린 신호는 서로 비슷해서 이 수가 작으면 덜 믿을 만함)" % FEE)
def title(nm, stocks, E): print("\n" + "=" * 10, nm, "· 종목 %d개 · 신호 %d건" % (len(stocks), len(E)), "=" * 10)
MAIN = ("미국 대형주", "미국 아무 종목(추첨)", "한국 ETF")
