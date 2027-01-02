# [방식별] 메타 라벨링: 방식이 섞인 착시를 없애려고 방식마다 따로 학습·평가.
# (원본) 메타 라벨링 종합: 일봉봇(1234) + 주봉봇 + 장기 봇(주봉 7SMMA) 신호를 합쳐서 "어떤 경우를 거르면 수익이 나아지나"를 배움. 수익(거래별 실제 수익률)을 직접 맞춤.
# 과적합 방지: 특징·모델을 보기 전에 고정하고 한 번만 실행 / 과거→미래 순서 평가 / 2025~26은 마지막에 한 번 / 라벨 섞은 무작위 대조로 우연 확률 / 표본 적으면 결론 안 냄
import warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
def grab(path, marker, patch=None):
    s = open(path, encoding="utf-8").read().split(marker)[0]
    if patch: s = s.replace(*patch)
    ns = {}; exec(s, ns); return ns["rows"]
parts = []
r1 = pd.DataFrame(grab("tools/bot1234_bt.py", "df = pd.DataFrame(rows)")).dropna(subset=["ret"]); r1["m"] = "일봉1234"; parts.append(r1[["t", "date", "ret", "m"]])
r2 = pd.DataFrame(grab("tools/botw_filter_bt.py", "df = pd.DataFrame(rows)")).dropna(subset=["ret"]); r2["m"] = "주봉봇"; parts.append(r2[["t", "date", "ret", "m"]])
r3 = pd.DataFrame(grab("tools/gc_slope.py", 'df = pd.DataFrame(rows); print("N"', ('f = {"t": t, "r": r,', 'f = {"date": x.index[j], "t": t, "r": r,'))).dropna(subset=["r"]); r3["ret"] = r3.r / 100; r3["m"] = "장기봇"; parts.append(r3[["t", "date", "ret", "m"]])
T = pd.concat(parts, ignore_index=True); T["date"] = pd.to_datetime(T.date)
print("신호 수:", T.groupby("m").size().to_dict(), "· 평균 수익:", (T.groupby("m").ret.mean() * 100).round(2).to_dict())
tk = sorted(set(T.t) | {"SPY"}); C = {}
for i in range(0, len(tk), 40):
    try: d = yf.download(tk[i:i+40], period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in tk[i:i+40]:
        try: C[t] = d[t].Close.dropna()
        except Exception: pass
spy = C["SPY"]; spy_up = (spy > spy.rolling(200).mean()).astype(float)
def feats(t, dt):
    c = C.get(t)
    if c is None: return None
    i = c.index.searchsorted(dt, side="right") - 1
    if i < 260: return None
    x = c.values; r = np.diff(np.log(x[i-20:i+1]))
    return dict(vol=r.std() * np.sqrt(252), g200=x[i] / x[i-199:i+1].mean() - 1, dd=x[i] / x[i-251:i+1].max() - 1, m63=x[i] / x[i-63] - 1, m126=x[i] / x[i-126] - 1, spy=float(spy_up.asof(c.index[i])) if not np.isnan(spy_up.asof(c.index[i])) else 0.0)
rows = []
for r in T.itertuples():
    f = feats(r.t, r.date)
    if f: f.update(date=r.date, ret=r.ret, m=r.m, t=r.t); rows.append(f)
D = pd.DataFrame(rows).sort_values("date").reset_index(drop=True)
for m in ["일봉1234", "주봉봇", "장기봇"]: D["m_" + m] = (D.m == m).astype(float)
F = ["vol", "g200", "dd", "m63", "m126", "spy", "m_일봉1234", "m_주봉봇", "m_장기봇"]; D = D.dropna(subset=F); D["y"] = D.ret.clip(-0.3, 0.8)
D["exit"] = D.date + pd.Timedelta(days=200)                       # 청산 시점을 몰라서 넉넉히 200일 뒤로 보고, 그 전에 끝난 거래만 학습에 씀 (미래 정보 새는 것 방지)
print(f"\n합친 거래 {len(D)}건 · 종목 {D.t.nunique()} · {D.date.min().date()} ~ {D.date.max().date()} · 전체 평균 {D.ret.mean()*100:.2f}% 승률 {(D.ret>0).mean()*100:.1f}%")
def mk(kind):
    if kind == "tree": return DecisionTreeRegressor(max_depth=2, min_samples_leaf=150, random_state=0)
    return None
def predict(kind, tr, te, y):
    X, Xt = tr[F].values, te[F].values
    if kind == "tree": return DecisionTreeRegressor(max_depth=2, min_samples_leaf=150, random_state=0).fit(X, y).predict(Xt)
    g = GradientBoostingRegressor(n_estimators=80, max_depth=2, learning_rate=0.05, subsample=0.7, min_samples_leaf=150, random_state=0).fit(X, y)
    f = RandomForestRegressor(n_estimators=80, max_depth=4, min_samples_leaf=150, max_features=0.6, n_jobs=-1, random_state=0).fit(X, y)
    return (g.predict(Xt) + f.predict(Xt)) / 2                   # 앙상블: 부스팅 + 랜덤포레스트 평균
def run(kind, years, rng=None):
    K, A = [], []
    for Y in years:
        tr = D[D.exit < pd.Timestamp(Y, 1, 1)]; te = D[(D.date >= pd.Timestamp(Y, 1, 1)) & (D.date < pd.Timestamp(Y + 1, 1, 1))]
        if len(tr) < 600 or len(te) < 30: continue
        y = tr.y.values if rng is None else rng.permutation(tr.y.values); p = predict(kind, tr, te, y)
        K.append(te[p > y.mean()]); A.append(te)
    if not K: return None
    return pd.concat(K), pd.concat(A)
def rep(name, kind, years, nperm):
    r = run(kind, years)
    if r is None: print(name, "표본 부족"); return
    k, a = r; lift = k.ret.mean() - a.ret.mean(); rng = np.random.default_rng(1); null = []
    for _ in range(nperm):
        q = run(kind, years, rng)
        if q: null.append(q[0].ret.mean() - q[1].ret.mean())
    p = (np.array(null) >= lift).mean()
    print(f"\n[{name}] 평가 {len(a)}건 중 고른 {len(k)}건 ({len(k)/len(a)*100:.0f}%)")
    print(f"  고른 것 평균 {k.ret.mean()*100:5.2f}% 승률 {(k.ret>0).mean()*100:4.1f}% | 전체 평균 {a.ret.mean()*100:5.2f}% 승률 {(a.ret>0).mean()*100:4.1f}% | 차이 {lift*100:+.2f}%p · 우연 확률 p={p:.3f}")
    for m, g in a.groupby("m"):
        kk = k[k.m == m]
        if len(kk) >= 20: print(f"    {m}: 고른 {len(kk)}/{len(g)}건 평균 {kk.ret.mean()*100:5.2f}% (전체 {g.ret.mean()*100:5.2f}%)")
ALL = D.copy()
for m in ["일봉1234", "주봉봇"]:
    D = ALL[ALL.m == m].reset_index(drop=True)
    print("\n==========", m, len(D), "건 ==========")
    rep(m + " 앙상블 · 개발 2016~2024", "ens", range(2016, 2025), 60)
    rep(m + " 앙상블 · 마지막 2025~2026 (한 번)", "ens", range(2025, 2027), 60)
