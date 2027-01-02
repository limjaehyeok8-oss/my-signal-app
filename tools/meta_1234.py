# 메타 라벨링 시험: 일봉봇(1234·W자) 신호 중 "어떤 경우를 걸러야 성적이 나아지나"를 작은 나무로 학습해서, 과거→미래 순서로만 평가한다.
# 과적합 방지: (1) 특징 8개·모델(깊이2, 잎 최소 80건)을 보기 전에 고정, 한 번만 돌림 (2) 학습은 청산이 끝난 거래만, 평가는 그 뒤 연도만 (3) 2025~26은 마지막에 따로 한 번 (4) 라벨을 섞은 무작위 실험으로 우연 확률 계산 (5) 신호 수 적으면 결론 안 냄
import re, sys, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from sklearn.tree import DecisionTreeRegressor
src = open("tools/bot1234_bt.py", encoding="utf-8").read()
ns = {}; exec(src.split("df = pd.DataFrame(rows)")[0], ns)          # 기존 일봉봇 규칙 그대로 거래 목록 재현
df = pd.DataFrame(ns["rows"]).dropna(subset=["ret"]).copy()
F = ["risk", "sec", "fall", "width", "rebound", "dd", "g200", "atr", "spy"]      # 고정한 특징 (spy는 0/1)
df["spy"] = df.spy.astype(float); df["date"] = pd.to_datetime(df.date); df["exit"] = df.date + pd.to_timedelta(df.hold * 1.5 + 3, unit="D")
df = df.dropna(subset=F).sort_values("date").reset_index(drop=True); df["y"] = df.ret.clip(-0.3, 0.5)
print(f"거래 {len(df)}건 · 종목 {df.t.nunique()} · {df.date.min().date()} ~ {df.date.max().date()} · 전체 평균 {df.ret.mean()*100:.2f}% 승률 {(df.ret>0).mean()*100:.1f}%")
def fit(tr, rng=None):
    y = tr.y.values.copy()
    if rng is not None: y = rng.permutation(y)
    m = DecisionTreeRegressor(max_depth=2, min_samples_leaf=80, random_state=0).fit(tr[F].values, y); return m, y.mean()
def run(years, rng=None):
    kept, alls = [], []
    for Y in years:
        tr = df[df.exit < pd.Timestamp(Y, 1, 1)]; te = df[(df.date >= pd.Timestamp(Y, 1, 1)) & (df.date < pd.Timestamp(Y + 1, 1, 1))]
        if len(tr) < 400 or len(te) < 20: continue
        m, mu = fit(tr, rng); p = m.predict(te[F].values); k = te[p > mu]
        kept.append(k.ret.values); alls.append(te.ret.values)
    if not kept: return None
    k = np.concatenate(kept); a = np.concatenate(alls); return len(k), len(a), k.mean() - a.mean(), k.mean(), a.mean(), (k > 0).mean(), (a > 0).mean()
def report(name, years):
    r = run(years)
    if r is None: print(name, "표본 부족"); return
    n_k, n_a, lift, mk, ma, wk, wa = r; rng = np.random.default_rng(1); null = []
    for _ in range(300):
        q = run(years, rng)
        if q: null.append(q[2])
    p = (np.array(null) >= lift).mean() if null else np.nan
    print(f"\n[{name}] 평가 거래 {n_a}건 중 모델이 고른 {n_k}건")
    print(f"  고른 것  평균 {mk*100:5.2f}%  승률 {wk*100:4.1f}%")
    print(f"  전체     평균 {ma*100:5.2f}%  승률 {wa*100:4.1f}%")
    print(f"  차이 {lift*100:+.2f}%p · 라벨을 섞었을 때 이 차이 이상이 나올 확률(p) {p:.3f} (작을수록 우연이 아님, 0.05↓면 의미 있음)")
report("개발 구간 2016~2024 (연도별로 앞 기간만 학습)", range(2016, 2025))
report("마지막 시험 2025~2026 (한 번만)", range(2025, 2027))
m, mu = fit(df); print("\n[참고] 전체로 학습한 나무 (현재 규칙에서 어떤 걸 거르는지 보는 용도)")
from sklearn.tree import export_text; print(export_text(m, feature_names=F, decimals=3))
